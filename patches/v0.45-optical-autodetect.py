"""v0.45 Optical Mercenary mode can start with no saved tap points.
Uses current screenshot color/shape targets (and trained templates only as backup),
with verified screen state, two-frame stability, and explicit failure status.
"""
from pathlib import Path
import sys
service=Path(sys.argv[1])
panel=Path(sys.argv[2])
s=service.read_text(encoding="utf-8");p=panel.read_text(encoding="utf-8")
def once(src,old,new,label):
 n=src.count(old)
 if n!=1: raise AssertionError(f"v0.45 {label}: expected one anchor, found {n}")
 return src.replace(old,new)

s=once(s,
"""  // Train five targets during a normal, screen-verified round first.
  visualBootstrapRound=useAdaptiveTapFinder && samples<5""",
"""  // Optical mode first tries live screenshot localization. Existing learned
  // button templates are OPTIONAL backups, not mandatory calibration.
  visualBootstrapRound=false""",
"optional training")
s=once(s,
"""  if(missing.isNotEmpty()){
   abortTaught("Missing saved tap: "+missing.joinToString{names[it]}+". Use TEACH first.")
   return
  }""",
"""  if(missing.isNotEmpty() && !useAdaptiveTapFinder){
   abortTaught("Missing saved tap: "+missing.joinToString{names[it]}+
    ". Enable Optical Mercenary Tracking to run without TEACH, or teach saved taps.")
   return
  }""","no calibration needed")
s=once(s,
"""  for(i in taughtKeys.indices){
   val k=taughtKeys[i]
   val x=prefs.getFloat(k+"_x",-1f)
   val y=prefs.getFloat(k+"_y",-1f)
   if(x<=0f||y<=0f||x>=1f||y>=1f){
    abortTaught("Invalid saved point for "+names[i]+". No taps sent.");return
   }
  }""",
"""  if(!useAdaptiveTapFinder){
   for(i in taughtKeys.indices){
    val k=taughtKeys[i]
    val x=prefs.getFloat(k+"_x",-1f)
    val y=prefs.getFloat(k+"_y",-1f)
    if(x<=0f||y<=0f||x>=1f||y>=1f){
     abortTaught("Invalid saved point for "+names[i]+". No taps sent.");return
    }
   }
  }""","saved points only in manual mode")
s=once(s,
"""  report("Round 1/"+requestedRounds+" | Preset "+desiredPreset+
   " | Speed "+speedNames[taughtSpeed]+
   " | "+(if(visualBootstrapRound)"Visual training ("+samples+"/5 images); "+
    "using proven screen checks for training round"
    else if(useAdaptiveTapFinder)"Image-located buttons (5/5 trained)"
    else "Screen-checked saved taps")+". STOP anytime.")""",
"""  report("Round 1/"+requestedRounds+" | Preset "+desiredPreset+
   " | Speed "+speedNames[taughtSpeed]+
   " | "+(if(useAdaptiveTapFinder)
      "Optical mode: live visual targets, "+samples+"/5 optional trained samples"
     else "Screen-checked saved taps")+". STOP anytime.")""","status recognizes real mode")

s=once(s,
"""   val hit=try{AdaptiveTapFinder.find(this,frame,expectedStep,desiredPreset)}
    catch(_:Exception){null}""",
"""   // First scan the live screenshot for a visually verified control.
   // A trained image template is only a second attempt, never a prerequisite.
   val live=try{AutoMercenaryTargets.locate(frame,expectedStep,desiredPreset)}
    catch(_:Exception){null}
   val hit=if(live!=null)
      AdaptiveTapFinder.Hit(live.x,live.y,live.confidence,.10)
     else try{AdaptiveTapFinder.find(this,frame,expectedStep,desiredPreset)}
      catch(_:Exception){null}""","optical scan")
s=once(s,
"""     if(visualMisses>=3){
      // The normal attack routine already verifies game screens and slots.
      // If an experimental image template can't be found, gracefully switch
      // this RUN back to that tested sequence instead of aborting.
      useAdaptiveTapFinder=false
      visualBootstrapRound=false
      visualMisses=0
      stageStartedAt=SystemClock.elapsedRealtime()
      report("Image matcher could not locate "+names[stage]+
       ". Switching THIS RUN to proven screen-verified attacks. "+
       "Image tracking remains experimental. No blind tap.")
      handler.postDelayed({taughtStep(current)},320L)
      return@post
     }
     report("Image tracking step "+(stage+1)+"/5: "+
      names[stage]+" not found ("+visualMisses+"/3). "+
      "Reading next screenshot, no tap.")""",
"""     if(visualMisses>=10){
      abortTaught("Optical mode could not locate "+names[stage]+
       " in ten screenshots. No saved-coordinate fallback. "+
       "Report this screen for detector tuning.")
      return@post
     }
     report("Optical mode step "+(stage+1)+"/5: "+
      names[stage]+" not recognized ("+visualMisses+"/10). "+
      "Scanning again; no blind tap.")""","do not silently switch modes")

s=once(s,
"""     // A learned image takes precedence over the old position-based check.
     // No fallback to remembered coordinates when a learned target is missing.
     val requiredHits=if(taughtSpeed==3 && stage in 1..3)1 else 2
     if(useAdaptiveTapFinder && !visualBootstrapRound && AdaptiveTapFinder.hasSample(this,stage,desiredPreset)){
      if(stage==0 && !mapReady){
       frame.recycle()
       stableVisualHits=0
       report("Waiting for verified map before looking for search button.")
       handler.postDelayed({taughtStep(current)},175L)
      }else locateTaughtTarget(frame,current,stage,mapReady,requiredHits)
      return@screenshotFrame
     }""",
"""     // Optical mode is independent of TEACH. Both target position and
     // screen state must come from the CURRENT screenshot. Never quietly
     // revert to saved tap points if the visual detector fails.
     val requiredHits=2
     if(useAdaptiveTapFinder){
      val verdict=if(stage==0)StepScreenVerifier.Verdict(mapReady,
       "waiting for Mafia City map before optical search")
       else StepScreenVerifier.check(frame,stage,prePresetSignature,
        desiredPreset,presetGestureDeliveredAt>0L &&
        SystemClock.elapsedRealtime()-presetGestureDeliveredAt<45000L)
      if(!verdict.ready){
       frame.recycle()
       stableVisualHits=0
       report("Optical mode step "+(stage+1)+"/5: "+verdict.reason)
       handler.postDelayed({taughtStep(current)},mercPace(250L))
      }else{
       if(stage==3)prePresetSignature=StepScreenVerifier.troopSignature(frame)
       locateTaughtTarget(frame,current,stage,mapReady,requiredHits)
      }
      return@screenshotFrame
     }""","auto visual branch")

# Speed pace only when optical, but conserve gesture safety and popup flows.
# A learned or automatically observed center is always used when optical.
s=once(s,
"""  val x=(if(visualTapStep==stage)visualTapX
   else prefs.getFloat(key+"_x",-1f)+presetShift)*size.x
  val y=(if(visualTapStep==stage)visualTapY
   else prefs.getFloat(key+"_y",-1f))*size.y""",
"""  if(useAdaptiveTapFinder && visualTapStep!=stage){
   abortTaught("Optical target not verified for step "+(stage+1)+
    "; refusing saved-coordinate tap.")
   return
  }
  val x=(if(useAdaptiveTapFinder)visualTapX
   else prefs.getFloat(key+"_x",-1f)+presetShift)*size.x
  val y=(if(useAdaptiveTapFinder)visualTapY
   else prefs.getFloat(key+"_y",-1f))*size.y""","coordinate safeguard")

# Preserve newer, clearer manual/optical guidance from TeachPanel source.
# Legacy versions still receive the old optical-label and status upgrade.
if '   text="Optical mode (no TEACH required)"' in p:
 assert p.count('   text="Optical mode (no TEACH required)"')==1
else:
 p=once(p,
 """   text="Optical mercenary tracking (recognize saved button images)" """.rstrip(),
 """   text="OPTICAL mode · detect buttons without TEACH" """.rstrip(),
 "mode label")
if '     "Optical mode ON. Bot searches for buttons automatically."' in p:
 assert p.count('     "Optical mode ON. Bot searches for buttons automatically."')==1
 assert p.count('    else "Manual mode ON. Teach the five buttons below once."')==1
else:
 p=once(p,
 """     "Image tracking enabled for future runs; images may require training."
    else "Using saved tap positions with visual screen checks." """.rstrip(),
 """     "Optical mode selected. No saved tap positions required."
    else "Saved tap mode selected; requires TEACH." """.rstrip(),
 "mode explanation")

assert "AutoMercenaryTargets.locate" in s
assert "No saved-coordinate fallback" in s
assert "if(missing.isNotEmpty() && !useAdaptiveTapFinder)" in s
assert "requiredHits=2" in s
service.write_text(s,encoding="utf-8")
panel.write_text(p,encoding="utf-8")
print("v0.45 applied: Mercenary optical mode directly recognizes live buttons, no TEACH, never silently falls back")
