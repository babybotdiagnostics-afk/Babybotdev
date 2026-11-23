"""Passive gesture tracing for S23 Ultra diagnostics. No gesture or timing changes."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
service=root/"app/src/main/java/com/styxy/bot/OneAttackService.kt"
s=service.read_text()
needle="dispatchGesture("
count=s.count(needle)
assert count>=1, f"Expected at least one gesture dispatch site, found {count}"
s=s.replace(needle,"tracedDispatchGesture(")
# Place method immediately inside service class, before existing members.
import re
m=re.search(r"class OneAttackService\s*:\s*AccessibilityService\(\)\s*\{",s)
assert m, "AccessibilityService declaration not found"
wrapper='''
 private var traceGestureNumber=0L
 private fun tracedDispatchGesture(
  gesture: android.accessibilityservice.GestureDescription,
  callback: android.accessibilityservice.AccessibilityService.GestureResultCallback?,
  handler: android.os.Handler?
 ): Boolean {
  val id=++traceGestureNumber
  val started=android.os.SystemClock.elapsedRealtime()
  val pkg=try { rootInActiveWindow?.packageName?.toString() ?: "none" }
          catch (_:Exception) { "unavailable" }
  val bounds=android.graphics.RectF()
  val details=buildString {
   append("strokes=").append(gesture.strokeCount)
   for(i in 0 until gesture.strokeCount){
    val stroke=gesture.getStroke(i)
    stroke.path.computeBounds(bounds,true)
    append(" #").append(i).append(" bounds=")
    append(bounds.left.toInt()).append(",").append(bounds.top.toInt())
    append(",").append(bounds.right.toInt()).append(",").append(bounds.bottom.toInt())
    append(" duration=").append(stroke.duration)
   }
  }
  StyxyDiagnostics.status(this,"GestureTrace","DISPATCH id=$id pkg=$pkg $details")
  val wrapped=object:android.accessibilityservice.AccessibilityService.GestureResultCallback(){
   override fun onCompleted(g:android.accessibilityservice.GestureDescription?){
    StyxyDiagnostics.status(this@OneAttackService,"GestureTrace",
      "COMPLETED id=$id elapsedMs="+(android.os.SystemClock.elapsedRealtime()-started))
    callback?.onCompleted(g)
   }
   override fun onCancelled(g:android.accessibilityservice.GestureDescription?){
    StyxyDiagnostics.failure(this@OneAttackService,"GestureTrace","GESTURE_CANCELLED",
      "Gesture completed","CANCELLED id=$id elapsedMs="+
       (android.os.SystemClock.elapsedRealtime()-started))
    callback?.onCancelled(g)
   }
  }
  return try {
   val accepted=dispatchGesture(gesture,wrapped,handler)
   if(!accepted) StyxyDiagnostics.failure(this,"GestureTrace","GESTURE_REJECTED",
     "Android accepts gesture","REJECTED id=$id")
   accepted
  } catch(e:Exception) {
   StyxyDiagnostics.failure(this,"GestureTrace","GESTURE_EXCEPTION",
     "Gesture dispatch does not throw","EXCEPTION id=$id type="+e.javaClass.simpleName)
   throw e
  }
 }
'''
s=s[:m.end()]+"\n"+wrapper+s[m.end():]
assert s.count("tracedDispatchGesture(")==count+1
service.write_text(s)
print(f"Instrumented {count} gesture dispatch sites without changing dispatch behavior")
