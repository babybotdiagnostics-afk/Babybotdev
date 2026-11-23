"""Make 50-Energy-only purchasing explicit and enforce session opt-in at payment."""
from pathlib import Path
import sys
controls,energy=map(Path,sys.argv[1:])
u=controls.read_text()
e=energy.read_text()
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b,1)
u=once(u,'text="Allow automatic energy purchases"','text="Allow spending gold on 50-Energy cans"')
u=once(u,'batchLabel.text="Cans per purchase: up to "+','batchLabel.text="50-Energy cans per purchase: up to "+')
u=once(u,'  refresh()\n  parent.addView(TextView(context).apply{','''  // These are purchase controls, not a choice of energy per can.
  capSlider.isEnabled=allow.isChecked
  batchSlider.isEnabled=allow.isChecked
  allow.setOnCheckedChangeListener { _,checked ->
   prefs.edit().putBoolean("auto_buy",checked).apply()
   capSlider.isEnabled=checked
   batchSlider.isEnabled=checked
  }
  refresh()
  parent.addView(TextView(context).apply{''')
u=once(u,'text="Only buys after checking energy is insufficient. "+','''text="Purchases are 50-Energy cans only (200 gold per can). "+
    "The slider sets how many 50-Energy cans, not energy per can. "+
    "Using owned cans costs no gold and is allowed with buying OFF. "+
    "Only buys after checking energy is insufficient. "+''')
e=once(e,' private fun buy(s:Session,attempt:Int=0){\n  if(!active(s))return',''' private fun buy(s:Session,attempt:Int=0){
  if(!active(s))return
  if(!s.autoBuy){
   fail(s,"Automatic gold buying is OFF; purchase blocked.");return
  }''')
e=once(e,' private fun verifyFinalConfirmation(s:Session,validFrames:Int=0){',
''' private fun verifyFinalConfirmation(s:Session,validFrames:Int=0){
  if(!s.autoBuy){
   fail(s,"Automatic gold buying is OFF; purchase blocked.");return
  }''')
e=once(e,'      s.confirmationTapSent=true',
'''      if(!s.autoBuy){
       fail(s,"Automatic gold buying is OFF; Buy not pressed.")
       return@addOnSuccessListener
      }
      s.confirmationTapSent=true''')
controls.write_text(u)
energy.write_text(e)
print("v0.91: explicit 50-Energy cans, gated purchase controls, final payment opt-in")
