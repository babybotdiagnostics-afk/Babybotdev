#!/usr/bin/env python3
"""v0.98: Recover gold purchase entry when Energy inventory omits the HUD.

A verified empty 50-Energy row plus an explicit automatic-gold-purchase opt-in
and the existing mode/session gold cap permits proceeding to the purchase
selection. Never treats missing OCR as 0 Energy, never skips the confirmed
quantity/price and final purchase confirmation, and never retries a sent Buy.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8")
old='''   if(remaining==null || remaining>=s.minimumEnergyRequired){
    fail(s,if(remaining==null)
     "Energy balance unreadable; automatic purchase refused."
     else "Energy balance is "+remaining+
       ". Purchase unnecessary; next action requires "+
       s.minimumEnergyRequired+" energy.")
    return@read
   }
   s.beforeEnergy=remaining
   verifyEmptyForPurchase(s)'''
new='''   if(remaining==null){
    // The Energy INVENTORY often hides the world-map HUD completely.
    // No invented zero balance. Require explicitly opted-in purchasing
    // and the existing independently VERIFIED empty 50-Energy Buy & Use
    // state before entering the still-verified purchase dialog.
    if(!s.autoBuy){
     fail(s,"Energy unreadable and automatic gold buying OFF.");return@read
    }
    s.beforeEnergy=null
    s.status("Energy inventory hides balance; checking empty 50-Energy "+
     "Buy & Use before authorized purchase. Price and gold cap still checked.")
    verifyEmptyForPurchase(s)
    return@read
   }
   if(remaining>=s.minimumEnergyRequired){
    fail(s,"Energy balance is "+remaining+
     ". Purchase unnecessary; next action requires "+
     s.minimumEnergyRequired+" energy.")
    return@read
   }
   s.beforeEnergy=remaining
   verifyEmptyForPurchase(s)'''
assert s.count(old)==1, "v0.98: energy gate changed; inspect before patching"
s=s.replace(old,new)
assert 'verifyEmptyForPurchase(s)' in s
assert 'finalPurchaseAmountsMatch' in s
assert 'confirmationTapSent' in s
assert 's.autoBuy' in s and 'minimumEnergyRequired' in s
p.write_text(s,encoding="utf-8")
print("v0.98: restore purchase entry on HUD-less inventory with explicit opt-in and verified empty-row; retain price/quantity/cap and no duplicate Buy")
