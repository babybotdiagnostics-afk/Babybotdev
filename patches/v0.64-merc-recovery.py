"""v0.64: Fix shared Mercenary cooldown false positives and panel desync.

Applies AFTER v0.63. Both standard RUN and AUTO-FINISH use this logic.
Do not shorten visual checks, alter gold caps, or touch Street Wars.
"""
from pathlib import Path
import sys

service=Path(sys.argv[1])
s=service.read_text(encoding="utf-8")

def once(hay,old,new,why):
 n=hay.count(old)
 if n!=1:raise AssertionError(f"v0.64 {why}: expected one anchor, got {n}")
 return hay.replace(old,new)

# If the Search panel appeared but our state machine is still on Map Search,
# recover the correct stage without doing an extra blind map touch.
import re
# Match the state branch regardless of explanatory comment changes.
sectionStart=s.index(" private fun taughtStep(current:Int){")
sectionEnd=s.index(" private fun deliverTaughtTap(current:Int){",sectionStart)
section=s[sectionStart:sectionEnd]
branch=re.compile(r'(?m)^([ \t]*)StaminaPopupDetector\.State\.NONE->\{$')
found=list(branch.finditer(section))
if len(found)!=1:
 raise AssertionError(f"v0.64 Search stage recovery: expected one NONE branch within taughtStep, got {len(found)}")
at=found[0].end()
section=section[:at]+'''
      if(stage==0 && StepScreenVerifier.check(
          frame,1,null,desiredPreset).ready){
       frame.recycle()
       stage=1
       stableVisualHits=0
       stageStartedAt=SystemClock.elapsedRealtime()
       report("Mercenary Search panel visible; resuming at Search step.")
       handler.postDelayed({taughtStep(current)},mercPace(130L))
       return@screenshotFrame
      }'''+section[at:]
s=s[:sectionStart]+section+s[sectionEnd:]

begin=s.index(" private fun inspectMercCooldown(frame:Bitmap,current:Int){")
end=s.index(" private fun taughtStep(current:Int){",begin)
h=s[begin:end]
h=once(h,
''' private fun inspectMercCooldown(frame:Bitmap,current:Int){
  val now=SystemClock.elapsedRealtime()''',
''' private fun inspectMercCooldown(frame:Bitmap,current:Int){
  // The world map and the floating bot overlay contain unrelated clocks.
  // Cooldown evidence must come from the actual Mercenary Search dialog.
  if(stage!=1){
   frame.recycle()
   handler.postDelayed({taughtStep(current)},mercPace(300L))
   return
  }
  // Recover from a transient unready screenshot. A green Search button
  // must always win over any ambiguous OCR countdown.
  val searchReady=try{
   StepScreenVerifier.check(frame,1,null,desiredPreset).ready
  }catch(_:Exception){false}
  if(searchReady){
   frame.recycle()
   mercCooldownUntil=0L
   stableVisualHits=0
   report("Search button is available; continuing normal Mercenary checks.")
   handler.postDelayed({taughtStep(current)},mercPace(120L))
   return
  }
  val now=SystemClock.elapsedRealtime()''',
'live Search beats false cooldown')
h=once(h,
'''  mercCooldownScans=now
  try{
   streetReader.process(InputImage.fromBitmap(frame,0))''',
'''  mercCooldownScans=now
  // Crop the Mercenary dialog (x=8%-92%, y=65%-98%).
  // This excludes map timers, quest clocks and our floating status overlay.
  val panel=try{
   val left=(frame.width*.08f).toInt()
   val top=(frame.height*.65f).toInt()
   val right=(frame.width*.92f).toInt()
   val bottom=(frame.height*.98f).toInt()
   Bitmap.createBitmap(frame,left,top,right-left,bottom-top)
  }catch(_:Exception){
   frame.recycle()
   handler.postDelayed({taughtStep(current)},mercPace(600L))
   return
  }
  frame.recycle()
  try{
   streetReader.process(InputImage.fromBitmap(panel,0))''',
'localized timer OCR instead of entire screen')
ocridx=h.index("   streetReader.process(InputImage.fromBitmap(panel,0))")
head=h[:ocridx]
tail=h[ocridx:]
if tail.count("frame.recycle()")<2: raise AssertionError("v0.64 OCR cleanup count unexpected")
tail=tail.replace("frame.recycle()","panel.recycle()")
h=head+tail
assert 'MercenaryCooldown.inspect(' in h
assert 'InputImage.fromBitmap(frame,0)' not in h
assert 'InputImage.fromBitmap(panel,0)' in h
s=s[:begin]+h+s[end:]

# The optical and saved-tap paths still use visual verification, and the
# existing 50% speed change remains intact.
assert "mercPace(betweenSteps)" in s
assert "mercAutoFinish" in s
assert "mercCooldownUntil" in s
assert "Optical mode" in s
assert 'handler.postDelayed({taughtStep(current)},3000L)' in s
service.write_text(s,encoding="utf-8")
print("v0.64: panel-only timer reading, search-ready priority and shared Mercenary step recovery")
