#!/usr/bin/env python3
"""v1.00: recover purchase verification when tiny quantity glyph is unreadable.

Only in the existing enlarged crop path, accept a missing quantity OCR when
the independently cropped total is unambiguous and is a valid multiple of
200 gold per 50-Energy can. The existing amber button, dialog recognition,
session opt-in, gold cap and final-confirmation verification remain required.
Never override a readable but contradictory quantity.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8")
old='''       if(chosen!=null && chosen in 1..s.quantity &&
          shown==chosen*200){
        selectVerifiedQuantity(s,chosen,shown,adjustments,lastRead)
       }else if(attempt<2){'''
new='''       // The small quantity glyph can be missed by MLKit on high-DPI
       // screens even when the separately enlarged total reads 200.
       // A verified total of N*200 uniquely identifies N cans.
       // Do not override an OCR quantity that contradicts the price.
       val priceDerived=if(chosen==null && shown!=null &&
          shown>=200 && shown%200==0) shown/200 else null
       val verified=chosen?:priceDerived
       if(verified!=null && verified in 1..s.quantity &&
          shown==verified*200){
        if(chosen==null)s.status("Quantity glyph unreadable; "+
         "independent gold price confirms "+verified+
         " 50-Energy can(s).")
        selectVerifiedQuantity(s,verified,shown!!,adjustments,lastRead)
       }else if(attempt<2){'''
assert s.count(old)==1, "Expected existing zoomed OCR quantity check exactly once"
assert 'purchaseAmberVisible(frame)' in s
assert 'finalPurchaseAmountsMatch' in s
assert 'confirmationTapSent' in s
s=s.replace(old,new)
p.write_text(s,encoding="utf-8")
print("v1.00: accept exact price-derived count only when crop quantity OCR is absent")
