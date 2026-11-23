#!/usr/bin/env python3
"""v0.99: Resume interrupted mercenary attack after paid Buy returns to target.

Recording 21443: game returned to Lv.4 Haunter Attack screen, but post-Buy
zoom-HUD OCR stayed '?/100' and previous logic stopped. Require positive
target/map/search/composer recognition AND confirmationTapSent; never re-buy,
and preserve all purchase budget/consent/quantity/price safeguards.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8")
anchor=" private fun verifyPaidEnergyHud(s:Session){"
assert s.count(anchor)==1
helper=r''' private fun resumePaidBuyIfGameReturned(s:Session,detail:String,attempt:Int=0){
  if(!active(s) || !s.confirmationTapSent)return
  capture{frame->
   if(!active(s)){frame?.recycle();return@capture}
   if(frame==null){
    if(attempt<3)handler.postDelayed({
     resumePaidBuyIfGameReturned(s,detail,attempt+1)},400L)
    else fail(s,detail+" Buy already counted; return screenshot unavailable. No repeat purchase.")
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
   frame.recycle()
   if((map||search||target||composer) &&
      state!=EnergyScreenDetector.State.USE_50 &&
      state!=EnergyScreenDetector.State.EMPTY_50){
    s.status("Final gold Buy sent once; verified return to game ("+
     (if(target)"target Attack" else if(composer)"troop composer"
      else if(search)"search" else "map")+
     "). Resuming interrupted attack; no second purchase.")
    finish(s)
    s.resume(map)
   }else if(attempt<3){
    handler.postDelayed({
     resumePaidBuyIfGameReturned(s,detail,attempt+1)},450L)
   }else{
    fail(s,detail+" Purchase counted; game return unverified. No second Buy.")
   }
  }
 }
'''
start=s.index(" private fun resumeAfterPaidBuy(s:Session,detail:String){")
end=s.index(" private fun verifyPaidEnergyHud(s:Session){",start)
replacement=''' private fun resumeAfterPaidBuy(s:Session,detail:String){
  if(!active(s) || !s.confirmationTapSent)return
  s.status(detail+" Purchase counted; checking returned game screen before resuming.")
  resumePaidBuyIfGameReturned(s,detail)
 }'''
s=s[:start]+replacement+"\n"+helper+s[end:]
assert 'finalPurchaseAmountsMatch' in s
assert 'confirmationTapSent' in s
assert 's.autoBuy' in s
p.write_text(s,encoding="utf-8")
print("v0.99: verified returned game screen resumes post-Buy Mercenary without duplicate gold purchase")
