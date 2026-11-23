"""v0.47: One verified march per Street War mission during an active session.

The user video 20910.mp4 shows the game rejecting a second Protection Fees
operation with "An Ops has been dispatched". This patch prevents re-dispatch
before tapping and recovers from a mission already active when AUTO starts.
Applied AFTER v0.46 so the grouped radar/menu routing remains intact.
"""
from pathlib import Path
import sys

p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8")

def once(old,new):
    global s
    count=s.count(old)
    if count!=1:
        raise AssertionError("v0.47 expected exactly one anchor, found %d: %s"%(count,old[:140]))
    s=s.replace(old,new)

once(' private var streetMenuRetries=0',
r''' private var streetMenuRetries=0
 // An accepted march belongs to a mission, not just a radar pin.
 // Retain across STOP/START in this service, so a restart cannot immediately
 // dispatch a second march while the first operation is still active.
 private val streetDispatchedMissions=mutableSetOf<String>()
 private var streetCurrentMission:String?=null
 private var streetLastMissionDispatchAt=0L
 private var streetDuplicateBackAt=0L''')

# Only identify a mission from live OCR when the details have both type
# and level. This avoids treating a map or an arbitrary popup as a mission.
# Grade is deliberately not part of the identifier because OCR sometimes
# misreads "Epic"; type + level is stable in the supplied screen recordings.
helpers=r'''
 private fun streetMissionIdentity(ocr:com.google.mlkit.vision.text.Text):String?{
  // ML Kit often returns left-hand labels and right-hand values as separate
  // blocks, rather than the human-readable row shown on the game screen.
  val lines=ocr.textBlocks.flatMap{it.lines}
  fun rowValue(label:String):String?{
   val head=lines.firstOrNull{it.text.lowercase(java.util.Locale.ROOT)
    .contains(label)} ?:return null
   val inline=head.text.substringAfter(':',"").trim()
   if(inline.isNotEmpty() && !inline.lowercase(java.util.Locale.ROOT)
      .startsWith("mission"))return inline
   val a=head.boundingBox?:return null
   val tolerance=(a.height()*0.70f).toInt().coerceAtLeast(12)
   return lines.mapNotNull{candidate->
    val b=candidate.boundingBox?:return@mapNotNull null
    if(candidate===head || b.left < a.right-10 ||
       kotlin.math.abs(b.centerY()-a.centerY())>tolerance)
     return@mapNotNull null
    b.left to candidate.text.trim()
   }.minByOrNull{it.first}?.second
  }
  val type=rowValue("mission type")
   ?.lowercase(java.util.Locale.ROOT)
   ?.replace(Regex("[^a-z0-9 ]"),"")?.trim()
  val level=rowValue("mission level")
   ?.let{Regex("\\b\\d{1,2}\\b").find(it)?.value}
  if(type.isNullOrBlank() || type.length<4 ||
     type.length>45 || level.isNullOrBlank())return null
  return "$type|$level"
 }

 private fun streetAlreadyDispatchedWarning(raw:String):Boolean{
  val t=raw.lowercase(java.util.Locale.ROOT)
   .replace(Regex("\\s+")," ")
  return t.contains("an ops has been dispatched") ||
   (t.contains("ops") && t.contains("dispatched") &&
    t.contains("do not send")) ||
   (t.contains("another ops") && t.contains("later"))
 }

 /** A verified game modal is still present. Back once, not through its Go
  * button, and let the visual radar/menu state machine resume normally.
  */
 private fun streetSkipActiveMission(serial:Int,w:Int,h:Int,reason:String){
  val now=SystemClock.elapsedRealtime()
  if(now-streetDuplicateBackAt<1800L){
   streetStatus("Previously started mission; waiting for popup to close.")
   handler.postDelayed({streetWarTick(serial)},streetDelay(850L))
   return
  }
  streetDuplicateBackAt=now
  streetStatus(reason)
  streetTap(Rect(0,0,40,40),VisionEngine.Kind.TAP_BACK,serial,w,h)
 }
'''
once(' private fun streetVisualGame(ocrText:String):Boolean{',
     helpers+' private fun streetVisualGame(ocrText:String):Boolean{')

# OCR detection MUST happen before VisionEngine sees a green Go. Otherwise
# the same modal is tapped over and over on the game warning screen.
once('         val decision=streetVision.decide(ocr,frame,true,count)',
r'''         val missionIdentity=streetMissionIdentity(ocr)
         if(missionIdentity!=null)streetCurrentMission=missionIdentity
         if(streetAlreadyDispatchedWarning(ocr.text)){
          streetCurrentMission?.let{streetDispatchedMissions.add(it)}
          streetSkipActiveMission(serial,frame.width,frame.height,
           "Street War: this Ops is already dispatched. Skipping it.")
          return@addOnSuccessListener
         }
         if(missionIdentity!=null &&
            streetDispatchedMissions.contains(missionIdentity)){
          streetSkipActiveMission(serial,frame.width,frame.height,
           "Street War: already sent one march for "+missionIdentity+".")
          return@addOnSuccessListener
         }
         val decision=streetVision.decide(ocr,frame,true,count)''')

# A newly selected pin may have a DIFFERENT task beneath its radial menu;
# forget the previous selection, but retain all accepted mission identities.
once('      streetVision.recordPinTap(r)\n      streetPinUiUntil',
     '      streetVision.recordPinTap(r)\n      streetCurrentMission=null\n      streetPinUiUntil')

# Do not issue a second Attack even while the game is animating and keeps
# showing the same formation screen. Wait briefly before backing out.
once('  streetUnknown=0\n  if(d.kind==VisionEngine.Kind.TAP_MENU',
r'''  if((d.kind==VisionEngine.Kind.TAP_ATTACK ||
      d.kind==VisionEngine.Kind.TAP_ASSIST) &&
     streetCurrentMission?.let{streetDispatchedMissions.contains(it)}==true){
   if(SystemClock.elapsedRealtime()-streetLastMissionDispatchAt<4200L){
    streetStatus("One march already dispatched; waiting for game response.")
    handler.postDelayed({streetWarTick(serial)},streetDelay(800L))
   }else{
    streetSkipActiveMission(serial,w,h,
     "Street War: refusing second march for the same mission.")
   }
   return
  }
  streetUnknown=0
  if(d.kind==VisionEngine.Kind.TAP_MENU''')

# Record only once Android confirms the Attack/Assistance tap was sent.
# Never mark a mission complete merely because a Go or menu button was tapped.
once('     if(kind==VisionEngine.Kind.TAP_ATTACK||',
r'''     if(kind==VisionEngine.Kind.TAP_ATTACK ||
        kind==VisionEngine.Kind.TAP_ASSIST){
      streetCurrentMission?.let{streetDispatchedMissions.add(it)}
      streetLastMissionDispatchAt=SystemClock.elapsedRealtime()
     }
     if(kind==VisionEngine.Kind.TAP_ATTACK||''')

assert 'streetAlreadyDispatchedWarning(ocr.text)' in s
assert 'streetDispatchedMissions.add(it)' in s
assert 'return@addOnSuccessListener' in s
p.write_text(s,encoding="utf-8")
print("v0.47: mission-level single march + duplicate-warning dismissal")
