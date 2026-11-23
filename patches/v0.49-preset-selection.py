"""v0.49: correct troop preset 6 targeting and block wrong-preset marches.
Applies after v0.48. Tested against video 20912.mp4: visible game preset
icons are 1..6 at y≈28%, NOT ten icons at y≈36.2%.
"""
from pathlib import Path
import sys
service,detector,verifier=map(Path,sys.argv[1:4])
s=service.read_text(encoding="utf-8")
a=detector.read_text(encoding="utf-8")
v=verifier.read_text(encoding="utf-8")

def once(haystack,old,new,label):
    count=haystack.count(old)
    if count!=1:
        raise AssertionError(f"v0.49 {label}: expected one source anchor, got {count}")
    return haystack.replace(old,new)

# Optical locator: use the visible numbered icons. Do not ever match a
# portrait/slider below the row just because its colors resemble a preset.
begin=" private fun preset(frame:Bitmap,number:Int):Hit?{"
end="\n /** Never taps"
assert a.count(begin)==1 and a.count(end)==1
p=a.index(begin);q=a.index(end,p)
a=a[:p]+''' private fun preset(frame:Bitmap,number:Int):Hit? {
   val target=GamePresetRow.target(frame,number)?:return null
   return Hit(target.x,target.y,.97,
    "Actual visible troop preset "+number+" icon")
  }
''' + a[q:]

# March readiness MUST be gated by the selected preset's orange halo.
# Android gesture success / changed troop count alone cannot establish
# that the requested preset was picked (source video selected 2, not 6).
p=v.index(" fun presetSelected(frame:Bitmap,preset:Int):Boolean {")
q=v.index("\n fun check(",p)
v=v[:p]+''' fun presetSelected(frame:Bitmap,preset:Int):Boolean =
    GamePresetRow.selected(frame,preset)
''' + v[q:]
v=once(v,
 "val presetEvidence=selected||formationChanged||presetGestureDelivered",
 "val presetEvidence=selected",
 "require actual selected icon")
v=once(v,
 'else if(presetGestureDelivered&&!selected&&!formationChanged)\n       "preset touch delivered; validating green Attack screen"',
 'else if(presetGestureDelivered&&!selected)\n       "preset tap delivered but correct icon NOT highlighted; refusing to attack"',
 "clear mismatch status")

# Trained templates scan the WHOLE screen, so a wrong soldier/portrait
# can have 93% similarity to preset 6. Never use them for numbered presets.
s=once(s,
 """     else try{AdaptiveTapFinder.find(this,frame,expectedStep,desiredPreset)}
      catch(_:Exception){null}""",
 """     else if(expectedStep==3) null
     else try{AdaptiveTapFinder.find(this,frame,expectedStep,desiredPreset)}
      catch(_:Exception){null}""",
 "no unsafe preset template fallback")

# Manual/TEACH mode must also use the real visible preset, not a remembered
# 10-column index that can change between farm accounts.
s=once(s,
 """     if(confirmed){
      if(stage==3)prePresetSignature=StepScreenVerifier.troopSignature(frame)
      if(useAdaptiveTapFinder)learnTaughtTarget(frame,stage)
     }
     frame.recycle()""",
 """     if(confirmed){
      if(stage==3){
       prePresetSignature=StepScreenVerifier.troopSignature(frame)
        if(!useAdaptiveTapFinder){
         val actualPreset=GamePresetRow.target(frame,desiredPreset)
         if(actualPreset==null){
          frame.recycle()
          abortTaught("Preset "+desiredPreset+
           " is not visible on this troop screen. No attack sent.")
          return@screenshotFrame
         }
         visualTapStep=3
         visualTapX=actualPreset.x/frame.width
         visualTapY=actualPreset.y/frame.height
        }
       }
      if(useAdaptiveTapFinder)learnTaughtTarget(frame,stage)
     }
     frame.recycle()""",
 "manual preset center")
s=once(s,
 """      stableVisualHits=0
      visualTapStep=-1
      deliverTaughtTap(current)""",
 """      stableVisualHits=0
      if(stage!=3)visualTapStep=-1
      deliverTaughtTap(current)""",
 "preserve manual preset localization")
s=once(s,
 """  val x=(if(useAdaptiveTapFinder)visualTapX
   else prefs.getFloat(key+"_x",-1f)+presetShift)*size.x
  val y=(if(useAdaptiveTapFinder)visualTapY
   else prefs.getFloat(key+"_y",-1f))*size.y""",
 """  val x=(if(useAdaptiveTapFinder||(stage==3&&visualTapStep==3))visualTapX
   else prefs.getFloat(key+"_x",-1f)+presetShift)*size.x
  val y=(if(useAdaptiveTapFinder||(stage==3&&visualTapStep==3))visualTapY
   else prefs.getFloat(key+"_y",-1f))*size.y""",
 "same verified target both modes")

assert "GamePresetRow.target" in a
assert "GamePresetRow.selected" in v
assert "val presetEvidence=selected" in v
assert "else if(expectedStep==3) null" in s
for path,body in ((service,s),(detector,a),(verifier,v)):
    path.write_text(body,encoding="utf-8")
print("v0.49: live preset-row coordinates, no portrait-template fallback, visible halo required")
