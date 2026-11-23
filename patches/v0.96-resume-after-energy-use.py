#!/usr/bin/env python3
"""v0.96: Restore the interrupted Mercenary attack after a successful owned 50-Energy Use.

Real-phone recording 21419.mp4: the green Tips OK completes, Mafia City displays
'Boss, you got 50 Energy!' and returns directly to the Lv.4 Skeleton target.
The old verifier insists on an inventory HUD that is now gone, wrongly stops,
and the resynchronizer doesn't recognize a target-detail Attack popup.

Only this post-Use verification and the target-screen resync are changed.
Never tap the Use button again, never authorize a gold purchase, and leave
presets, troop counts, STOP, purchase limits, and screenshot pace unchanged.
"""
from pathlib import Path
import sys
service,energy=map(Path,sys.argv[1:])
s=service.read_text(encoding="utf-8")
e=energy.read_text(encoding="utf-8")

start=e.index(" private fun verifyOwnedEnergyAdded(s:Session,attempt:Int=0){")
end=e.index(" private fun verifyAndUse(s:Session){",start)
old=e[start:end]
assert old.count("leaveEnergy(s,0)")==1
assert old.count("Owned Use was tapped, but energy addition not verified")==1
replacement=r'''
 private fun verifyOwnedEnergyAdded(s:Session,attempt:Int=0){
  if(!active(s))return
  // Once Android has delivered the owned-item OK, Mafia City can close its
  // Energy page and go straight back to the Mercenary target. The /100 HUD
  // is absent there. Detect the actual return screen BEFORE recycling it.
  capture{frame->
   if(!active(s)){frame?.recycle();return@capture}
   if(frame==null){
    if(attempt<4)handler.postDelayed({
     verifyOwnedEnergyAdded(s,attempt+1)},600L)
    else fail(s,"Owned 50-Energy item Use sent; return screenshot unavailable. "+
     "No repeat Use or gold purchase.")
    return@capture
   }
   val state=try{EnergyScreenDetector.detect(frame).state}
    catch(_:Exception){EnergyScreenDetector.State.UNKNOWN}
   val map=try{StepScreenVerifier.mapReady(frame)}
    catch(_:Exception){false}
   val search=if(!map)try{StepScreenVerifier.check(frame,1,null).ready}
    catch(_:Exception){false} else false
   val target=if(!map&&!search)try{StepScreenVerifier.check(frame,2,null).ready}
    catch(_:Exception){false} else false
   val composer=if(!map&&!search&&!target)try{
    StepScreenVerifier.troopComposerReady(frame)
   }catch(_:Exception){false} else false
   val gameReturned=map||search||target||composer
   val noEnergyPage=state!=EnergyScreenDetector.State.USE_50 &&
    state!=EnergyScreenDetector.State.EMPTY_50
   val width=frame.width
   val height=frame.height
   fun resumeFromGame(){
    if(!active(s))return
    s.status("Owned 50-Energy Use sent; verified return to game. "+
     "Resuming the interrupted attack without reusing an item or buying gold.")
    finish(s)
    s.resume(map)
   }
   fun retryOrStop(){
    if(!active(s))return
    if(attempt<4)handler.postDelayed({
     verifyOwnedEnergyAdded(s,attempt+1)},600L)
    else fail(s,"Owned Use was tapped, but game return and energy addition "+
     "could not be verified. No second item or gold purchase.")
   }
   try{
    reader.process(InputImage.fromBitmap(frame,0))
     .addOnSuccessListener{text->
      frame.recycle()
      if(!active(s))return@addOnSuccessListener
      val words=text.text.lowercase(java.util.Locale.ROOT)
       .replace(Regex("""\s+""")," ")
      // The still-visible Tips modal must NEVER count as a completed Use.
      val tipsStillOpen=words.contains("want to use the 50 energy item") ||
       words.contains("do you want to use the 50 energy")
      val now=energyTotal(text,width,height)
      val before=s.beforeEnergy
      val expected=if(before!=null)before+50 else 50
      val hudConfirmed=now!=null && now>=expected
      // The game briefly announces receipt, then removes the energy UI.
      val receipt=Regex("""(?:boss\s*,?\s*)?(?:you\s+)?got\s+50\s+energy""")
       .containsMatchIn(words)
      when{
       tipsStillOpen->retryOrStop()
       gameReturned && noEnergyPage->resumeFromGame()
       hudConfirmed || receipt->{
        s.status("Owned 50-Energy receipt verified. Exiting inventory "+
         "without using another item.")
        leaveEnergy(s,0)
       }
       else->retryOrStop()
      }
     }.addOnFailureListener{
      frame.recycle()
      if(active(s)){
       // OCR of a fleeting toast is not required when the actual returned
       // game screen is positively recognized. No additional item is used.
       if(gameReturned && noEnergyPage)resumeFromGame()
       else retryOrStop()
      }
     }
   }catch(_:Exception){
    frame.recycle()
    if(active(s)){
     if(gameReturned && noEnergyPage)resumeFromGame()
     else retryOrStop()
    }
   }
  }
 }
'''
e=e[:start]+replacement+e[end:]

# The existing v0.66 resynchronizer only recognized Map, Search or Composer.
# The video returns straight to the target-detail red Attack button (step 2).
# Require the existing visual verifier before reentering that step.
anchor='''   val composer=if(!map&&!search)try{
    StepScreenVerifier.troopComposerReady(frame)
   }catch(_:Exception){false} else false
   frame.recycle()
   if(!map && !search && !composer &&'''
assert s.count(anchor)==1, f"Expected post-energy composer/guard anchor once: {s.count(anchor)}"
s=s.replace(anchor,'''   val target=if(!map&&!search)try{
    StepScreenVerifier.check(frame,2,null,desiredPreset).ready
   }catch(_:Exception){false} else false
   val composer=if(!map&&!search&&!target)try{
    StepScreenVerifier.troopComposerReady(frame)
   }catch(_:Exception){false} else false
   frame.recycle()
   if(!map && !search && !target && !composer &&''',1)
anchor2='''    search->{
     stage=1
     marchAttempts=0
     report("Energy purchased; Mercenary Search verified. Continuing.")
    }
    composer->{'''
assert s.count(anchor2)==1, "Expected one resync target insertion"
s=s.replace(anchor2,'''    search->{
     stage=1
     marchAttempts=0
     report("Energy purchased; Mercenary Search verified. Continuing.")
    }
    target->{
     stage=2
     marchAttempts=0
     report("Energy restored; Mercenary target Attack verified. "+
      "Continuing interrupted attack without reopening Energy.")
    }
    composer->{''',1)

assert 'val target=if(!map&&!search)' in s
assert 'if(!map && !search && !target && !composer &&' in s
assert 'stage=2' in s and 'Resuming the interrupted attack' in e
assert 'confirmOwnedEnergy(s)' in e and 'confirmationTapSent' in e
assert "mercGoldBudget" in s and "LicenseAccess.allowed" in s
assert 'tap(s,.50f,.589f,' in e or 'tap(s,.50f,.591f,' in e
service.write_text(s,encoding="utf-8")
energy.write_text(e,encoding="utf-8")
print("v0.96: owned 50-Energy use resumes on verified target/map/search/composer; no repeat Use, gold spending or troop changes")
