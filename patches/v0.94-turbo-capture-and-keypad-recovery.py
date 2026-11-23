"""v0.94: Reduce Turbo capture latency and fail safely on the recorded quantity keypad.

Scoped to Mercenary Turbo screenshots and the current visual screen checks.
Android rate-limit backoff, 2-frame preset/attack confirmation, troop preset
selection, troop quantities, energy spending, license gates, STOP, and marches
are not weakened or changed. Any unexpected keypad gets ONE Android Back
attempt, then a new checked screenshot; persistent keypad stops the run.
"""
from pathlib import Path
import sys

service,verifier=map(Path,sys.argv[1:3])
s=service.read_text(encoding="utf-8")
v=verifier.read_text(encoding="utf-8")

def once(content,old,new,label):
    n=content.count(old)
    assert n==1, f"v0.94 {label}: expected 1 anchor, found {n}"
    return content.replace(old,new,1)

# The v0.93 "4x speed" left this unconditional 650ms minimum untouched.
# Only TURBO Mercenary starts at a shorter interval. Android error code 3
# still raises learnedScreenshotMinMs to 770..1500ms and retries safely.
s=once(s,
"""  val screenshotInterval=maxOf(baseScreenshotInterval,learnedScreenshotMinMs,
   if(taughtRun||streetEnabled)650L else 0L)""",
"""  val screenshotInterval=maxOf(baseScreenshotInterval,learnedScreenshotMinMs,
   if(taughtRun && taughtSpeed==3 && !mercConservative)350L
   else if(taughtRun||streetEnabled)650L else 0L)""",
"Turbo capture floor")

# This state is per session/round, never changes preset or quantity.
s=once(s,
" private var screenshotFailures=0\n",
" private var screenshotFailures=0\n private var quantityKeypadRecoveryAttempts=0\n",
"keypad recovery state")
s=once(s,
"""   screenshotFailures=0
   val energy=try{EnergyScreenDetector.detect(frame)}""",
"""   screenshotFailures=0
   // The game's numeric troop-quantity keypad can sit OVER an otherwise
   // correctly visible green Attack button. Never tap through that modal.
   if(stage in 3..4 && StepScreenVerifier.troopQuantityKeypadOpen(frame)){
    frame.recycle()
    stableVisualHits=0
    if(quantityKeypadRecoveryAttempts>=1){
     abortTaught("Troop quantity keypad remained open after Back. "+
      "STOPPED without editing troop quantities or retrying March.")
     return@screenshotFrame
    }
    quantityKeypadRecoveryAttempts++
    report("Unexpected troop quantity keypad; dismissing with one Back, "+
     "then rechecking Attack screen. Troop quantities untouched.")
    if(!safeForegroundForTaught() ||
       !performGlobalAction(AccessibilityService.GLOBAL_ACTION_BACK)){
     abortTaught("Cannot safely dismiss troop quantity keypad; no attack sent.")
     return@screenshotFrame
    }
    handler.postDelayed({taughtStep(current)},450L)
    return@screenshotFrame
   }
   val energy=try{EnergyScreenDetector.detect(frame)}""",
"numeric keypad intercept before any new tap")

s=once(s,
""" private fun roundCompleted(current:Int){
  if(!enabled||!taughtRun||current!=token)return
  completedRounds++""",
""" private fun roundCompleted(current:Int){
  if(!enabled||!taughtRun||current!=token)return
  completedRounds++
  quantityKeypadRecoveryAttempts=0""",
"round reset")
s=once(s,
""" private fun finishTaught(message:String){
  lastRunStatus=message""",
""" private fun finishTaught(message:String){
  quantityKeypadRecoveryAttempts=0
  lastRunStatus=message""",
"session reset")

# The recorded keypad at approximately x=.34-.71, y=.78-.81 has two
# distinct orange buttons (delete and confirm) surrounding a dark 0 key.
# Requiring BOTH orange clusters avoids confusing troop icons or a lone
# orange game button with this modal. Normal troop screens contain neither.
helper=""" fun troopQuantityKeypadOpen(frame:Bitmap):Boolean {
  if(frame.width<400 || frame.height<750)return false
  fun orange(x:Float,y:Float):Boolean{
   val px=(frame.width*x).toInt().coerceIn(0,frame.width-1)
   val py=(frame.height*y).toInt().coerceIn(0,frame.height-1)
   val c=frame.getPixel(px,py)
   val r=Color.red(c); val g=Color.green(c); val b=Color.blue(c)
   return r>165 && g>65 && g<185 && b<115 &&
    r>g*1.45 && g>b*1.40
  }
  val ys=floatArrayOf(.779f,.803f,.812f)
  var left=0; var right=0
  for(y in ys){
   for(x in floatArrayOf(.34f,.375f,.41f))if(orange(x,y))left++
   for(x in floatArrayOf(.65f,.68f,.71f))if(orange(x,y))right++
  }
  return left>=5 && right>=5
 }

"""
v=once(v,
""" fun troopComposerReady(frame:Bitmap):Boolean{
  // The green final Attack button""",
""" fun troopComposerReady(frame:Bitmap):Boolean{
  if(troopQuantityKeypadOpen(frame))return false
  // The green final Attack button""",
"keypad disqualifies attack composer")
v=once(v,
""" fun troopComposerReady(frame:Bitmap):Boolean{""",
helper+""" fun troopComposerReady(frame:Bitmap):Boolean{""",
"add keypad detector")

# Guard against accidental regression of the existing safety logic.
assert "if(errorCode==3 && (taughtRun||streetEnabled) && retries<2)" in s
assert "if(taughtSpeed==3 && !mercConservative" in s
assert "val hitsNeeded=if(taughtSpeed==3 && !mercConservative &&" in s
assert "quantityKeypadRecoveryAttempts>=1" in s
assert "troopQuantityKeypadOpen(frame)" in v
assert "val presetEvidence=" in v and "GamePresetRow.target" in v
assert "mercGoldBudget" in s and "LicenseAccess.allowed" in s
service.write_text(s,encoding="utf-8")
verifier.write_text(v,encoding="utf-8")
print("v0.94: Turbo screenshot 350ms floor with Android backoff; one bounded keypad recovery; no troop/preset/gold/license changes")
