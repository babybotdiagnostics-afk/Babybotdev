"""v0.54: Wanted Criminal, radar completion, faster pacing, cleaner labels.

Apply after v0.53 to the integrated STYXYBOT project.
Fail closed on unexpected upstream source, rather than silently patching it.
"""
from pathlib import Path
import sys

service,vision,panel=map(Path,sys.argv[1:4])
s=service.read_text(encoding="utf-8")
v=vision.read_text(encoding="utf-8")
p=panel.read_text(encoding="utf-8")

def once(src,old,new,label):
 n=src.count(old)
 if n!=1:
  raise AssertionError(f"v0.54 {label}: expected one anchor, found {n}: {old[:100]!r}")
 return src.replace(old,new)

# Wanted Criminal's legitimate Mafia City popup uses a wide RED Go button
# and lacks the words "Street War", so both game gate and Go detector missed it.
s=once(s,
 '    t.contains("street missions") ||',
 '    t.contains("street missions") ||\n    t.contains("wanted criminal") ||',
 'recognize Wanted Criminal as game UI')
v=once(v,
 '            all.contains("irs agent") ||\n            all.contains("mafia leader") ||',
 '            all.contains("irs agent") ||\n            all.contains("wanted criminal") ||\n            all.contains("mafia leader") ||',
 'route Wanted Criminal mission modal')
v=once(v,
 'boolean redStreetOps=all.contains("irs agent");',
 'boolean redStreetOps=all.contains("irs agent") || all.contains("wanted criminal");',
 'verify red Go on Wanted Criminal screen')
v=once(v,
 'Rect title=findContains(recognized,"irs agent");\n        if(title==null)return null;',
 'Rect title=findContains(recognized,"irs agent");\n'
 '        if(title==null)title=findContains(recognized,"wanted criminal");\n'
 '        if(title==null)return null;',
 'red button visual fallback on Wanted Criminal')

# One Go on one visible Wanted Criminal dialog. Wait for a transition,
# then back out instead of repeatedly sending Go if the view is stuck.
s=once(s,
 ' private var streetCardShown=false',
 ''' private var streetCardShown=false
 private var streetWantedGoAt=0L
 private var streetWantedPending=false''',
 'Wanted Go transaction tracking')
s=once(s,
 '''  streetActions=0
  // Old pins must stay excluded''',
 '''  streetActions=0
  streetWantedGoAt=0L
  streetWantedPending=false
  // Old pins must stay excluded''',
 'reset Wanted transaction on Start')
s=once(s,
 '''      streetCurrentMission=null
      streetCardGoAt=0L''',
 '''      streetCurrentMission=null
      streetWantedGoAt=0L
      streetWantedPending=false
      streetCardGoAt=0L''',
 'clear Go on fresh radar pin')
s=once(s,
 '''         val missionIdentity=streetMissionIdentity(ocr)''',
 '''         val wantedVisible=ocr.text.contains("wanted criminal",ignoreCase=true)
         streetWantedPending=wantedVisible
         if(wantedVisible && streetWantedGoAt>0L){
          val sinceGo=SystemClock.elapsedRealtime()-streetWantedGoAt
          if(sinceGo<1800L){
           streetStatus("Wanted Criminal Go already sent; waiting for next screen.")
           handler.postDelayed({streetWarTick(serial)},streetDelay(500L))
          }else{
           streetSkipActiveMission(serial,frame.width,frame.height,
            "Wanted Criminal Go did not advance. Skipping instead of repeating it.")
          }
          return@addOnSuccessListener
         }
         if(!wantedVisible)streetWantedGoAt=0L
         val missionIdentity=streetMissionIdentity(ocr)''',
 'do not repeat Wanted Go')
s=once(s,
 '''     if(kind==VisionEngine.Kind.TAP_ATTACK ||
        kind==VisionEngine.Kind.TAP_ASSIST){''',
 '''     if(kind==VisionEngine.Kind.TAP_GO && streetWantedPending)
      streetWantedGoAt=SystemClock.elapsedRealtime()
     if(kind==VisionEngine.Kind.TAP_ATTACK ||
        kind==VisionEngine.Kind.TAP_ASSIST){''',
 'mark verified Wanted Go on successful touch')

# We already retain each visited radar pin for a full session since v0.52.
# When no new pin remains, verify the actual FREE "Collect All" action.
# The visible "Complete All" premium shortcut is expressly NOT allowed.
v=once(v,
 '''d.reason.startsWith("COLLECT_READY") &&
               radar.completedPinsSeen()>0)''',
 '''d.reason.startsWith("COLLECT_READY"))''',
 'Collect All may be ready without confidently OCR-detected red-dot markers')
v=once(v,
 '''"No uncompleted markers recognized. Retrying radar.")''',
 '''"COLLECT_READY: no remaining uncompleted markers recognized")''',
 'try checked collection when no fresh pins')
v=once(v,
 '''"ALL_VISITED: "+cooling+" marker(s) already attempted this run");''',
 '''"COLLECT_READY: "+cooling+" visited radar markers; no fresh mission");''',
 'collect after every available pin has been attempted')
s=once(s,
 ''' private var streetAllVisitedScans=0''',
 ''' private var streetAllVisitedScans=0
 private var streetCollectMissingScans=0''',
 'bounded Collect All retries')
s=once(s,
 '''  streetAllVisitedScans=0
  streetCollectionAttempted=false''',
 '''  streetAllVisitedScans=0
  streetCollectMissingScans=0
  streetCollectionAttempted=false''',
 'clear Collect All misses on Start')
s=once(s,
 '''   VisionEngine.Kind.HOLD->{
    if(d.reason.startsWith("ALL_VISITED")){''',
 '''   VisionEngine.Kind.HOLD->{
    if(d.reason.contains("Collect All label not verified")){
     streetCollectMissingScans++
     if(streetCollectMissingScans>=4){
      pauseStreetWars()
      streetStatus("No new missions. Could not verify safe Collect All; paused.")
      return
     }
    }else if(!d.reason.startsWith("COLLECT_READY"))streetCollectMissingScans=0
    if(d.reason.startsWith("ALL_VISITED")){''',
 'stop rather than loop when Collect All unreadable')

# A 50% RATE increase over today's Street War speeds means multiplying its
# currently scheduled idle delays by 2/3, not subtracting 50% (which doubles).
s=once(s,
 ''' private fun streetDelay(ms:Long):Long=when(streetSpeed){''',
 ''' private fun streetExtraPace(delayMs:Long):Long=
  (delayMs*2L/3L).coerceAtLeast(35L)
 private fun streetDelay(ms:Long):Long=streetExtraPace(when(streetSpeed){''',
 'Street War 1.5x speed')
s=once(s,
 '''  else->(ms/8L).coerceAtLeast(55L)
 }''',
 '''  else->(ms/8L).coerceAtLeast(55L)
 })''',
 'Street War new delay wrapper')
s=once(s,
 '''val baseScreenshotInterval=if(streetEnabled)when(streetSpeed){
    0->160L;1->145L;2->130L;else->115L
   } else mercPace(when(taughtSpeed){''',
 '''val baseScreenshotInterval=if(streetEnabled)streetExtraPace(when(streetSpeed){
    0->160L;1->145L;2->130L;else->115L
   }) else mercPace(when(taughtSpeed){''',
 'Street War screenshot scheduling 1.5x')

# v0.44 already gave Mercenary 30% more scheduled actions. Another 25%
# relative to CURRENT cadence changes the delay from 10/13 to 8/13.
s=once(s,
 '''(delayMs*10L/13L).coerceAtLeast(10L)''',
 '''(delayMs*8L/13L).coerceAtLeast(10L)''',
 'Mercenary 25% faster relative to current')
p=once(p,
 '''"Mercenary speed · action timing ~30% faster"''',
 '''"Mercenary speed"''',
 'remove speed marketing copy')
p=once(p,
 '''"Troop preset · 1–6 visible; 7–10 require scrolling"''',
 '''"Troop preset"''',
 'remove scrolling note')
# We do not pretend off-screen presets 7..10 are usable without a verified
# scroll/navigation flow. Their taps still fail closed in GamePresetRow.
assert 'wanted criminal' in v and 'streetExtraPace' in s
assert 'Collect All label not verified' in s
service.write_text(s,encoding="utf-8")
vision.write_text(v,encoding="utf-8")
panel.write_text(p,encoding="utf-8")
print("v0.54: Wanted Criminal red-Go; once per dialog; verify Collect All; +50% Street War and +25% Merc; clean labels")
