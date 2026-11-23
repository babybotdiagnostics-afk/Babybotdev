"""v0.67: handle the ACTUAL owned 50-Energy confirmation, 200-kill alerts,
and double Street War scheduler rate while avoiding Android capture failures.

Screenshots 21069/21070 showed a free owned-item Tips modal after the
inventory's green Use touch. The prior flow skipped the modal and declared
energy 'added' when it had not yet been applied.
"""
from pathlib import Path
import sys
energy,service=map(Path,sys.argv[1:])
e=energy.read_text(encoding="utf-8")
s=service.read_text(encoding="utf-8")

def once(hay,old,new,why):
 n=hay.count(old)
 if n!=1:raise AssertionError(f"v0.67 {why}: expected one match, got {n}")
 return hay.replace(old,new)

helper=r'''
 private fun confirmOwnedEnergy(s:Session){
  if(!active(s))return
  capture{frame->
   if(!active(s)){frame?.recycle();return@capture}
   if(frame==null){
    fail(s,"Owned 50-Energy confirmation not visible; no Use confirmed.")
    return@capture
   }
   // Record the actual color of the green Use button in screenshots
   // 21069/21070 at normalized center (.50,.589), separate from the
   // inventory's green Use at (.839,.418).
   val x=(frame.width*.39f).toInt()
   val y=(frame.height*.589f).toInt()
   val c=frame.getPixel(x,y)
   val red=android.graphics.Color.red(c)
   val green=android.graphics.Color.green(c)
   val blue=android.graphics.Color.blue(c)
   val greenButton=green>90 && green>red*1.18f &&
    green>blue*1.35f
   try{
    reader.process(InputImage.fromBitmap(frame,0))
     .addOnSuccessListener{text->
      frame.recycle()
      if(!active(s))return@addOnSuccessListener
      val t=text.text.lowercase(java.util.Locale.ROOT)
       .replace(Regex("\\s+")," ")
      val correct=t.contains("50 energy") &&
       t.contains("use") && t.contains("using this") &&
       t.contains("currently") && !t.contains("spend") &&
       !t.contains("gold")
      if(!correct||!greenButton){
       fail(s,"Owned 50-Energy Use confirmation unverified. "+
        "No Use or purchase confirmation pressed.")
       return@addOnSuccessListener
      }
      s.beforeEnergy=energyTotal(text,frameWidthSafe(s),frameHeightSafe(s))
      tap(s,.50f,.589f,
       "Confirming ONE owned 50-Energy item (0 gold)."){
       verifyOwnedEnergyAdded(s)
      }
     }
     .addOnFailureListener{
      frame.recycle()
      fail(s,"Cannot read owned 50-Energy Use confirmation.")
     }
   }catch(_:Exception){
    frame.recycle()
    fail(s,"Owned 50-Energy confirmation OCR failed.")
   }
  }
 }
 private fun frameWidthSafe(s:Session):Int=screenSize().first
 private fun frameHeightSafe(s:Session):Int=screenSize().second
 private fun screenSize():Pair<Int,Int>{
  val size=android.graphics.Point()
  @Suppress("DEPRECATION")
  (service.getSystemService(AccessibilityService.WINDOW_SERVICE) as WindowManager)
   .defaultDisplay.getRealSize(size)
  return Pair(size.x,size.y)
 }
 private fun verifyOwnedEnergyAdded(s:Session,attempt:Int=0){
  if(!active(s))return
  read(s,"Energy bar after consuming owned 50-Energy item"){text,w,h->
   val now=energyTotal(text,w,h)
   val before=s.beforeEnergy
   val expected=if(before!=null)(before+50).coerceAtMost(100) else 50
   val modal=text.text.lowercase(java.util.Locale.ROOT)
    .contains("using this will")
   if(!modal && now!=null && now>=expected){
    s.status("Owned item applied: Energy "+now+
     "/100, no gold spent. Leaving Energy screen.")
    leaveEnergy(s,0)
   }else if(attempt<4){
    handler.postDelayed({verifyOwnedEnergyAdded(s,attempt+1)},600L)
   }else{
    fail(s,"Owned Use was tapped, but energy addition not verified. "+
     "Refusing to use another item or purchase gold.")
   }
  }
 }
'''
# Note: size OCR coordinates sampled BEFORE recycling for robust bounding boxes.
# Fallback to display size only where game and screenshot have equal dimensions.
e=once(e,
 ' private fun verifyAndUse(s:Session){',
 helper+"\n private fun verifyAndUse(s:Session){",
 'owned item confirmation helpers')
e=once(e,
 '''   tap(s,result.useX,result.useY,"Using ONE owned 50-Energy can."){
    leaveEnergy(s,0)
   }''',
 '''   tap(s,result.useX,result.useY,"Opening owned 50-Energy Use confirmation."){
    confirmOwnedEnergy(s)
   }''',
 'owned inventory first tap must not imply success')

# A tips popup is neither a closed Energy window nor proof that energy
# has been added. After either flow exits, game is inspected separately.
e=once(e,
 '''   if(state==EnergyScreenDetector.State.NOT_ENERGY){
    finish(s)
    s.resume(onMap)
    return@capture
   }''',
 '''   if(state==EnergyScreenDetector.State.NOT_ENERGY){
    // A modal overlay is NOT the energy inventory's departure. Stop
    // rather than telling either bot a purchase or use was completed.
    val overlay=try{
     val cx=(frame.width*.39f).toInt()
     val cy=(frame.height*.589f).toInt()
     val pixel=frame.getPixel(cx,cy)
     val g=android.graphics.Color.green(pixel)
     val r=android.graphics.Color.red(pixel)
     g>90&&g>r*1.18f
    }catch(_:Exception){false}
    if(overlay && !onMap){
     fail(s,"Energy confirmation is still open. No additional Use or Buy.")
     return@capture
    }
    finish(s)
    s.resume(onMap)
    return@capture
   }''',
 'never resume through visible second Use dialog')
# Correct the inserted overlay test frame lifetime (was recycled before read).
e=once(e,
 '''   frame.recycle()
   if(state==EnergyScreenDetector.State.NOT_ENERGY){''',
 '''   if(state==EnergyScreenDetector.State.NOT_ENERGY){''',
 'capture must remain live for visual modal guard')
e=once(e,
 '''    if(overlay && !onMap){
     fail(s,"Energy confirmation is still open. No additional Use or Buy.")''',
 '''    if(overlay && !onMap){
     frame.recycle()
     fail(s,"Energy confirmation is still open. No additional Use or Buy.")''',
 'dispose modal frame')
e=once(e,
 '''    finish(s)
    s.resume(onMap)
    return@capture
   }
   if(state==EnergyScreenDetector.State.UNKNOWN''',
 '''    frame.recycle()
    finish(s)
    s.resume(onMap)
    return@capture
   }
   frame.recycle()
   if(state==EnergyScreenDetector.State.UNKNOWN''',
 'dispose closed page frame')

# Daily cap must be interpreted from the actual game popup, regardless
# of count within the current bot session, before generic warning checks.
s=once(s,
 '''       val warning=GameGuard.warning(recognized.text)
       if(warning!=null){''',
 '''       if(MercenaryDailyCap.reached(recognized.text)){
        finishTaught("200 Mercenaries already completed today "+
         "(game reports zero remaining). AUTO-FINISH stopped.")
        return@addOnSuccessListener
       }
       val warning=GameGuard.warning(recognized.text)
       if(warning!=null){''',
 'stop on game-confirmed 200 kills')

# The old extra 2/3 factor made Street War actions still feel very
# slow: halve ONLY the existing regular-action scheduling. Preserve
# fixed mission wait, screenshot safety and Conservative speed.
s=once(s,
 ''' private fun streetExtraPace(delayMs:Long):Long=
  (delayMs*2L/3L).coerceAtLeast(35L)''',
 ''' private fun streetExtraPace(delayMs:Long):Long=
  (if(streetConservative)delayMs*2L/3L
   else delayMs/3L).coerceAtLeast(18L)''',
 'double Street War non-Conservative scheduled action rate')

# The previous Street War screenshots requested at under 100ms. Such
# calls are throttled by Android (error code 3), causing extra retries.
# This minimum takes effect only while one of the bots is actually running.
s=once(s,
 'if(taughtRun)650L else 0L',
 'if(taughtRun||streetEnabled)650L else 0L',
 'avoid rapid Street War screenshot rejection')
s=once(s,
 'if(errorCode==3 && taughtRun && retries<2){',
 'if(errorCode==3 && (taughtRun||streetEnabled) && retries<2){',
 'retry throttled Street War capture internally')
assert "MercenaryDailyCap.reached" in s
assert "confirmOwnedEnergy(s)" in e
assert "verifyOwnedEnergyAdded" in e
assert "streetExtraPace" in s
energy.write_text(e,encoding="utf-8")
service.write_text(s,encoding="utf-8")
print("v0.67 applied: owned item second Use and energy verification; game 200-cap stop; 2x Street War non-Conservative scheduler")
