"""v1.04: opt-in physical touch shield without changes to gameplay logic."""
from pathlib import Path
import re
import sys

root=Path(sys.argv[1]) / "app/src/main/java/com/styxy/bot"
service=root/"OneAttackService.kt"
main=root/"MainActivity.kt"
panel=root/"TeachPanel.kt"
energy=root/"EnergyRecovery.kt"
s=service.read_text(encoding="utf-8")
a=main.read_text(encoding="utf-8")
p=panel.read_text(encoding="utf-8")
e=energy.read_text(encoding="utf-8")

def once(value,old,new,label):
 n=value.count(old)
 assert n==1,f"v1.04 {label}: expected one anchor, found {n}"
 return value.replace(old,new,1)

a=once(a,"  setContentView(root)",'''  val touchProtectionCheck=android.widget.CheckBox(this).apply {
   text="Block accidental game touches while bot runs"
   isChecked=getSharedPreferences("styxy_touch_protection",MODE_PRIVATE)
    .getBoolean("enabled",false)
   setOnCheckedChangeListener { _,on ->
    getSharedPreferences("styxy_touch_protection",MODE_PRIVATE)
     .edit().putBoolean("enabled",on).apply()
   }
  }
  root.addView(touchProtectionCheck)
  setContentView(root)''',"main checkbox")

p=once(p,"  root.addView(header)",'''   root.addView(header)
   val touchProtectionCheck=android.widget.CheckBox(service).apply {
    text="Touch protection during bot runs"
    textSize=12f
    isChecked=service.getSharedPreferences("styxy_touch_protection",Context.MODE_PRIVATE)
     .getBoolean("enabled",false)
    setOnCheckedChangeListener { _,on ->
     service.getSharedPreferences("styxy_touch_protection",Context.MODE_PRIVATE)
      .edit().putBoolean("enabled",on).apply()
    }
   }
   root.addView(touchProtectionCheck)''',"floating checkbox")

s=once(s," private var teachPanel:TeachPanel?=null",
   " private var teachPanel:TeachPanel?=null\n private val touchProtection by lazy{TouchProtectionOverlay(this)}",
   "service shield")
uses=len(re.findall(r"(?<![\w.])dispatchGesture\s*\(",s))
assert uses>=6,f"v1.04: expected service gestures, got {uses}"
s=re.sub(r"(?<![\w.])dispatchGesture\s*\(","dispatchProtectedGesture(",s)

helper=''' /**
  * Suspend touch interception, let Android accept the injected gesture, then
  * restore interception before allowing automation to schedule another tap.
  */
 fun dispatchProtectedGesture(
  gesture:GestureDescription, callback:GestureResultCallback?, callbackHandler:Handler?
 ):Boolean {
  val epoch=touchProtection.releaseForGesture()
   ?:return dispatchGesture(gesture,callback,callbackHandler)
  val deliveryHandler=callbackHandler?:handler
  val scheduled=handler.postDelayed({
   if(!touchProtection.isCurrent(epoch) ||
      (!enabled && !taughtRun && (!streetEnabled || streetPaused))){
    touchProtection.finishGesture(epoch)
   }else{
    val wrapped=object:GestureResultCallback(){
     override fun onCompleted(description:GestureDescription?){
      touchProtection.finishGesture(epoch)
      callback?.onCompleted(description)
     }
     override fun onCancelled(description:GestureDescription?){
      touchProtection.finishGesture(epoch)
      callback?.onCancelled(description)
     }
    }
    val accepted=try{dispatchGesture(gesture,wrapped,deliveryHandler)}
     catch(_:Exception){false}
    if(!accepted){
     touchProtection.finishGesture(epoch)
     callback?.onCancelled(gesture)
    }
   }
  },55L)
  if(!scheduled){
   touchProtection.finishGesture(epoch)
   return false
  }
  return true
 }
'''
s=once(s," private fun report(message:String){",helper+" private fun report(message:String){",
       "gesture dispatch")
arm="  if(teachPanel==null)teachPanel=createTeachPanel()\n  teachPanel?.showStopOnly()"
assert s.count(arm)==2,"v1.04: mercenary run anchors changed"
s=s.replace(arm,"  if(teachPanel==null)teachPanel=createTeachPanel()\n  touchProtection.startRun()\n  teachPanel?.showStopOnly()")
s=once(s,"  val serial=streetSerial\n  teachPanel?.showStopOnly()",
       "  val serial=streetSerial\n  touchProtection.startRun()\n  teachPanel?.showStopOnly()",
       "street run")
stopped="  enabled=false;pending=false;busy=false;taughtRun=false;token++"
assert s.count(stopped)==2,"v1.04: halt/abort anchors changed"
s=s.replace(stopped,stopped+"\n  touchProtection.stop()")
s=once(s,"  enabled=false;taughtRun=false;pending=false;token++",
       "  enabled=false;taughtRun=false;pending=false;token++\n  touchProtection.stop()",
       "mercenary finish")
s=once(s,"enabled=false;token++;teachPanel?.close()",
       "enabled=false;token++;touchProtection.stop();teachPanel?.close()",
       "single march finish")
s=once(s," private fun pauseStreetWars(){",
       " private fun pauseStreetWars(){\n  touchProtection.stop()",
       "street pause")
s=once(s," private fun stopStreetWars(reason:String){",
       " private fun stopStreetWars(reason:String){\n  touchProtection.stop()",
       "street stop")
e=once(e,"service.dispatchGesture(","service.dispatchProtectedGesture(",
       "energy gesture")

assert s.count("dispatchProtectedGesture(")>=uses+1
for filename,content in ((service,s),(main,a),(panel,p),(energy,e)):
 filename.write_text(content,encoding="utf-8")
print("v1.04: optional touch shield, emergency unlock, guarded bot gestures, saved checkboxes.")
