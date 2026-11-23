"""v0.71: after a delivered final Buy, ambiguous OCR must not strand the
Mercenary run. Exit Energy and let the existing game-state recovery continue.
The session purchase guard remains authoritative, so this never buys twice.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1]); s=p.read_text(encoding="utf-8")
def once(old,new,why):
 global s
 found=s.count(old)
 if found!=1: raise AssertionError(f"v0.71 {why}: got {found} matches")
 s=s.replace(old,new)

helper=r'''
 private fun resumeAfterPaidBuy(s:Session,detail:String){
  if(!active(s))return
  s.status(detail+" Final Buy already counted; exiting Energy and resuming Mercenaries without another purchase.")
  leaveEnergy(s,0)
 }
'''
once(' private fun verifyPaidEnergyHud(s:Session){',
 helper+'\n private fun verifyPaidEnergyHud(s:Session){',
 "add guarded post-Buy recovery helper")
once(
 '''    fail(s,"Gold Buy was tapped, but energy screenshot unavailable. "+
     "Purchase counted; will not buy again.")
    return@capture''',
 '''    resumeAfterPaidBuy(s,"Energy screenshot unavailable after Buy.")
    return@capture''',
 "recover when screenshot is unavailable")
once(
 '''    fail(s,"Energy HUD crop unavailable after Buy. No repeat purchase.")
    return@capture''',
 '''    resumeAfterPaidBuy(s,"Energy HUD crop unavailable after Buy.")
    return@capture''',
 "recover when HUD crop is unavailable")
once(
 '''      }else fail(s,"Buy tap delivered but Energy could not be verified "+
       "on the zoomed HUD ("+(after?.toString()?:"?")+
       "/100, expected "+expected+"). Purchase counted; no repeat.")''',
 '''      }else resumeAfterPaidBuy(s,"Energy value remained ambiguous after Buy ("+
       (after?.toString()?:"?")+"/100, expected "+expected+").")''',
 "recover from ambiguous HUD OCR")
once(
 '''     .addOnFailureListener{
      crop.recycle()
      fail(s,"Gold Buy HUD OCR failed. Purchase counted; no second Buy.")
     }''',
 '''     .addOnFailureListener{
      crop.recycle()
      resumeAfterPaidBuy(s,"Energy HUD OCR failed after Buy.")
     }''',
 "recover from OCR failure")
once(
 '''   }catch(_:Exception){
    crop.recycle()
    fail(s,"Cannot inspect Energy HUD after Buy. No duplicate purchase.")
   }''',
 '''   }catch(_:Exception){
    crop.recycle()
    resumeAfterPaidBuy(s,"Energy HUD inspection failed after Buy.")
   }''',
 "recover from HUD inspection exception")
assert s.count('resumeAfterPaidBuy(s,') == 5
assert 'leaveEnergy(s,0)' in s
assert 'confirmationTapSent' in s
p.write_text(s,encoding="utf-8")
print("v0.71: ambiguous post-Buy OCR exits Energy and resumes; purchase guard prevents duplicate Buy")
