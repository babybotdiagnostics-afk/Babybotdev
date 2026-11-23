"""v0.89: enforce a true per-run gold budget and fail closed on uncertain Buy.

Previous code treated the gold ceiling as the mandatory one-shot can quantity
(e.g. an 8000-gold ceiling caused a 40-can purchase at 6/100 Energy).
This patch separates desired batch size from the maximum allowed spend, and
accounts for possibly delivered transactions BEFORE any next purchase.
"""
from pathlib import Path
import sys
service,energy=map(Path,sys.argv[1:])
s=service.read_text(encoding="utf-8")
e=energy.read_text(encoding="utf-8")

def one(src,old,new,reason):
 found=src.count(old)
 assert found==1, f"v0.89 {reason}: expected one anchor, found {found}"
 return src.replace(old,new,1)

s=one(s,
 ' private var mercBatches=0',
 ''' private var mercBatches=0
 private var mercGoldBudget=200
 private var mercGoldCommitted=0''',
 "Mercenary spend state")
s=one(s,
 ' private var streetBatches=0',
 ''' private var streetBatches=0
 private var streetGoldBudget=200
 private var streetGoldCommitted=0''',
 "Street Wars spend state")
s=one(s,
 '''  mercBatchQuantity=(mercBuyPrefs.getInt("max_gold_per_start",200)
   .coerceIn(200,8000)/200).coerceIn(1,40)''',
 '''  mercGoldBudget=mercBuyPrefs.getInt("max_gold_per_start",200)
   .coerceIn(200,8000)
  mercBatchQuantity=mercBuyPrefs.getInt("preferred_batch_quantity",1)
   .coerceIn(1,40)''',
 "Mercenary ceiling separate from batch size")
s=one(s,
 '''  streetBatchQuantity=(purchaseSettings.getInt("max_gold_per_start",200)
   .coerceIn(200,8000)/200).coerceIn(1,40)''',
 '''  streetGoldBudget=purchaseSettings.getInt("max_gold_per_start",200)
   .coerceIn(200,8000)
  streetBatchQuantity=purchaseSettings.getInt("preferred_batch_quantity",1)
   .coerceIn(1,40)''',
 "Street Wars ceiling separate from batch size")
s=one(s,'  mercBatches=0\n',
 '''  mercBatches=0
  mercGoldCommitted=0
''', "Mercenary per-run reset")
s=one(s,'  streetBatches=0\n',
 '''  streetBatches=0
  streetGoldCommitted=0
''', "Street Wars per-run reset")
s=one(s,'mercBatches>=mercBatchLimit',
 'mercGoldCommitted+200>mercGoldBudget',
 "Mercenary cap check")
s=one(s,'purchaseQuantity=mercBatchQuantity,',
 '''purchaseQuantity=minOf(mercBatchQuantity,
     ((mercGoldBudget-mercGoldCommitted)/200).coerceAtLeast(1)),''',
 "Mercenary quantity remaining budget")
s=one(s,'mercBatches++',
 '''mercBatches++
     mercGoldCommitted+=count*200''',
 "reserve Mercenary possible charges")
s=one(s,'streetBatches>=streetBatchLimit',
 'streetGoldCommitted+200>streetGoldBudget',
 "Street Wars cap check")
s=one(s,'purchaseQuantity=streetBatchQuantity,',
 '''purchaseQuantity=minOf(streetBatchQuantity,
       ((streetGoldBudget-streetGoldCommitted)/200).coerceAtLeast(1)),''',
 "Street Wars quantity remaining budget")
s=one(s,'streetBatches++',
 '''streetBatches++
       streetGoldCommitted+=count*200''',
 "Street Wars reserve possible spend")

e=one(e,
 ''' private fun resumeAfterPaidBuy(s:Session,detail:String){
  if(!active(s))return
  s.status(detail+" Final Buy already counted; exiting Energy and resuming Mercenaries without another purchase.")
  leaveEnergy(s,0)
 }''',
 ''' private fun resumeAfterPaidBuy(s:Session,detail:String){
  if(!active(s))return
  // A successful gesture only proves Android delivered the tap. It does
  // NOT prove the server granted the Energy. Fail closed on uncertain OCR,
  // preserving the committed spend so the app cannot buy twice.
  fail(s,detail+" Final Buy may have been delivered, but Energy "+
   "was NOT verified. Stop safely and inspect the game. "+
   "Possible charge counted; no automatic repeat.")
 }''',
 "fail closed on unverified delivered Buy")

assert "preferred_batch_quantity" in s
assert "streetGoldCommitted+=count*200" in s
assert "mercGoldCommitted+=count*200" in s
assert "was NOT verified" in e
service.write_text(s,encoding="utf-8")
energy.write_text(e,encoding="utf-8")
print("v0.89: independent gold ceiling/batch quantities, committed spend guard and verified-only post-Buy continuation")
