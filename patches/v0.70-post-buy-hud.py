"""v0.70: when final Buy was tapped, verify applied energy on a magnified
game HUD before concluding that buying failed. No second gold-buy gesture.
The regular in-game 6/100-style HUD is in the top band (y ~0.08..0.16).
"""
from pathlib import Path
import sys
p=Path(sys.argv[1]); s=p.read_text(encoding="utf-8")
def once(old,new,why):
 global s
 found=s.count(old)
 if found!=1:raise AssertionError(f"v0.70 {why}: got {found} matches")
 s=s.replace(old,new)
method=r'''
 private fun verifyPaidEnergyHud(s:Session){
  if(!active(s) || !s.confirmationTapSent)return
  capture{frame->
   if(!active(s)){frame?.recycle();return@capture}
   if(frame==null){
    fail(s,"Gold Buy was tapped, but energy screenshot unavailable. "+
     "Purchase counted; will not buy again.")
    return@capture
   }
   val crop=try{zoomCrop(frame,.20f,.073f,.78f,.17f)}
    catch(_:Exception){null}
   frame.recycle()
   if(crop==null){
    fail(s,"Energy HUD crop unavailable after Buy. No repeat purchase.")
    return@capture
   }
   try{
    reader.process(InputImage.fromBitmap(crop,0))
     .addOnSuccessListener{text->
      crop.recycle()
      if(!active(s))return@addOnSuccessListener
      val compact=text.text.lowercase(java.util.Locale.ROOT)
       .replace(Regex("""\s+"""),"")
      // The cropped HUD (not inventory rows) must show /100.
      val values=Regex("""(?<!\d)(\d{1,3})/100(?!\d)""")
       .findAll(compact).mapNotNull{
        it.groupValues[1].toIntOrNull()
       }.filter{it in 0..100}.toList()
      val after=values.distinct().singleOrNull()
      val before=s.beforeEnergy
      val expected=(before?:0)+s.quantity*50
      if(before!=null && after!=null && after>=expected){
       s.status("Verified "+after+"/100 Energy after gold Buy "+
        "(zoomed HUD). Returning to game without repurchasing.")
       leaveEnergy(s,0)
      }else fail(s,"Buy tap delivered but Energy could not be verified "+
       "on the zoomed HUD ("+(after?.toString()?:"?")+
       "/100, expected "+expected+"). Purchase counted; no repeat.")
     }
     .addOnFailureListener{
      crop.recycle()
      fail(s,"Gold Buy HUD OCR failed. Purchase counted; no second Buy.")
     }
   }catch(_:Exception){
    crop.recycle()
    fail(s,"Cannot inspect Energy HUD after Buy. No duplicate purchase.")
   }
  }
 }
'''
once(' private fun checkPurchaseResult(s:Session,attempt:Int=0){',
 method+"\n private fun checkPurchaseResult(s:Session,attempt:Int=0){",
 "introduce safe post-Buy HUD verifier")
once(
 '''   }else{
    fail(s,"Buy tap delivered but energy increase cannot be confirmed. "+
     "Purchase counted against session limit; will not retry.")
   }''',
 '''   }else{
    // The Unity HUD text is small and often missing in full-frame OCR.
    // Zoom its actual position once before declaring the Buy unverified.
    // NEVER press Buy again after the first delivered confirmation.
    verifyPaidEnergyHud(s)
   }''',
 "post-purchase zoomed verification instead of premature abort")
assert 'confirmationTapSent' in s
assert 'verifyPaidEnergyHud(s)' in s
assert "No duplicate purchase" in s
p.write_text(s,encoding="utf-8")
print("v0.70: after final Buy, full-screen OCR then magnified HUD verification, never re-purchase")
