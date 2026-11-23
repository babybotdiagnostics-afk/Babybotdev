"""v0.82: wire Android device license UI and block automation without
a valid signed device-bound token when licensing is enabled.
Unconfigured debug builds remain testable. Release builds fail closed.
"""
from pathlib import Path
import sys
activity,service,manifest=map(Path,sys.argv[1:])
a=activity.read_text(encoding="utf-8")
s=service.read_text(encoding="utf-8")
m=manifest.read_text(encoding="utf-8")
def replace_one(src,old,new,why):
 assert src.count(old)==1,why+" found "+str(src.count(old))
 return src.replace(old,new,1)
ui=r'''
  if(LicenseAccess.enforced()){
   val licenseBox=LinearLayout(this).apply{
    orientation=LinearLayout.VERTICAL
    setPadding(12,8,12,8)
   }
   val licenseStatus=TextView(this).apply{
    text=LicenseAccess.status(this@MainActivity)
    textSize=13f
    setTextColor(Color.YELLOW)
   }
   val licenseInput=EditText(this).apply{
    hint="Your private activation code"
    setSingleLine(true)
    inputType=android.text.InputType.TYPE_CLASS_TEXT or
     android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD
   }
   val activateButton=Button(this).apply{
    text="ACTIVATE THIS DEVICE"
    setOnClickListener{
     isEnabled=false
     licenseStatus.text="Checking your personal activation code..."
     LicenseAccess.activate(this@MainActivity,licenseInput.text.toString()){
      response->
      licenseStatus.text=response
      isEnabled=true
      if(LicenseAccess.allowed(this@MainActivity))
       licenseInput.text.clear()
     }
    }
   }
   val refreshButton=Button(this).apply{
    text="CHECK LICENSE"
    setOnClickListener{
     isEnabled=false
     LicenseAccess.refresh(this@MainActivity){response->
      licenseStatus.text=response
      isEnabled=true
     }
    }
   }
   licenseBox.addView(licenseStatus)
   licenseBox.addView(licenseInput)
   licenseBox.addView(activateButton)
   licenseBox.addView(refreshButton)
   root.addView(licenseBox,0)
  }
'''
a=replace_one(a,'  setContentView(root)',ui+'  setContentView(root)',
 'MainActivity setContentView anchor')
helper=r'''
 private fun licensePermitsRun():Boolean{
  if(LicenseAccess.allowed(this))return true
  report("STYXYBOT needs a valid device license. Open the app to activate.")
  return false
 }
'''
s=replace_one(s,' private fun arm(initial:Int){',
 helper+' private fun arm(initial:Int){\n  if(!licensePermitsRun())return',
 'manual attack start')
s=replace_one(s,' private fun armTaught(){',
 ' private fun armTaught(){\n  if(!licensePermitsRun())return',
 'Mercenary start')
s=replace_one(s,' private fun startStreetWars(){',
 ' private fun startStreetWars(){\n  if(!licensePermitsRun())return',
 'Street Wars start')
s=replace_one(s,' private fun taughtStep(current:Int){',
 ''' private fun taughtStep(current:Int){
  if(!LicenseAccess.allowed(this)){
   abortTaught("Device license expired or revoked. No further taps.");return
  }''',
 'Mercenary timer enforcement')
s=replace_one(s,' private fun streetWarTick(serial:Int){',
 ''' private fun streetWarTick(serial:Int){
  if(!LicenseAccess.allowed(this)){
   stopStreetWars("Device license expired or revoked. No further taps.")
   return
  }''',
 'Street Wars timer enforcement')
if 'android.permission.INTERNET' not in m:
 m=replace_one(m,'<application',
  '<uses-permission android:name="android.permission.INTERNET" />\n    <application',
  'Internet permission')
activity.write_text(a,encoding="utf-8")
service.write_text(s,encoding="utf-8")
manifest.write_text(m,encoding="utf-8")
print("v0.82: device activation UI and both automation service gates installed")
