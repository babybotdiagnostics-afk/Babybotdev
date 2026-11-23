"""v1.32: Full fail-closed Guard Dog for Raids and Street Wars.

Runs only after v1.29 Progress Guardian is integrated. Recoveries require two
independent, matching live screenshots. Timer catches dead callbacks, invalidates
old run generations, and never authorizes taps, purchases, or goal increments.
Retreat Bot and Mercenaries remain untouched.
"""
from pathlib import Path
import sys

src=Path(sys.argv[1])/"app/src/main/java/com/styxy/bot"

def once(s,old,new,label):
    count=s.count(old)
    if count!=1:
        raise AssertionError(f"Guard Dog {label}: expected one anchor; found {count}: {old[:120]!r}")
    return s.replace(old,new,1)

raid=src/"RaidMode.kt"
s=raid.read_text(encoding="utf-8")
s=once(s," private var running = false", """ private val raidGuardDog=GuardDogScenePolicy()
 private var raidGuardActive=false
 private var raidGuardReadSeq=0
 private var running = false""","raid state")
s=once(s,"  sent = 0\n", """  sent = 0
  raidGuardDog.verifiedProgress()
  raidGuardActive=false
  raidGuardReadSeq++
""","raid start budget")
s=once(s,"  schedule(generation,if(sessionOptical)90L else manualDelay(500L))", """  schedule(generation,if(sessionOptical)90L else manualDelay(500L))
  handler.postDelayed({raidGuardHeartbeat(generation)},8000L)""","raid heartbeat start")
s=once(s," private fun poll(g: Int) {\n  if (!running || generation != g) return", """ private fun poll(g: Int) {
  if (!running || generation != g || raidGuardActive) return""","raid idle callbacks")
# Existing execute and executeOptical callbacks already reject stale generation IDs.
# Guard Dog increments generation before probing, so they cannot race recovery.
s=once(s,"     sent++\n", """     sent++
      // The existing raid launch proof, not a tap, resets Guard Dog's budget.
      raidGuardDog.verifiedProgress()
""","raid verified goal")
s=once(s,"  running = false\n  generation++", """  running = false
  raidGuardActive=false
  raidGuardReadSeq++
  generation++""","raid stop")

raid_methods=""" private fun raidGuardHeartbeat(g:Int){
  if(!running || g!=generation || raidGuardActive)return
  val now=SystemClock.elapsedRealtime()
  // GoalProgressGuardian explicitly exempts occupied marches and two-minute waits.
  val snapshot=goalGuardian.heartbeat(GoalProgressGuardian.Mode.RAIDS,now)
  if(snapshot?.state==GoalProgressGuardian.State.STALLED){
   raidGuardBegin(g,"No verified Raid progress")
   return
  }
  handler.postDelayed({raidGuardHeartbeat(g)},8000L)
 }

 private fun raidGuardBegin(g:Int,reason:String){
  if(!running || g!=generation || raidGuardActive)return
  if(!raidGuardDog.begin()){
   failClosed("Guard Dog: Raid recovery budget exhausted; no unsafe taps.")
   return
  }
  raidGuardActive=true
  // Discard callbacks from the stalled raid sequence before reading new scenes.
  generation++
  val next=generation
  freeReadings=0
  lastAvailableReadingAt=0L
  raidGuardReadSeq++
  goalGuardian.recovering(GoalProgressGuardian.Mode.RAIDS,reason,
   SystemClock.elapsedRealtime())
  note("Guard Dog: verifying live Raid screens; attempt "+
   raidGuardDog.attempts+"/4. No speculative taps.")
  handler.postDelayed({raidGuardRead(next)},1000L)
 }

 private fun raidGuardRead(g:Int){
  if(!running || g!=generation || !raidGuardActive)return
  val read=++raidGuardReadSeq
  // An absent screenshot callback must not strand Guard Dog itself.
  handler.postDelayed({
   if(running && g==generation && raidGuardActive && raidGuardReadSeq==read){
    raidGuardReadSeq++
    raidGuardObserve(g,GuardDogScenePolicy.Scene.UNKNOWN)
   }
  },5000L)
  readScreen{frame->
   if(!running || g!=generation || !raidGuardActive || raidGuardReadSeq!=read){
    frame?.recycle()
    return@readScreen
   }
   raidGuardReadSeq++
   val scene=if(frame==null)GuardDogScenePolicy.Scene.UNKNOWN else try{
    when{
     optical.locateBattleDetailsBack(frame)!=null ->
      GuardDogScenePolicy.Scene.RAID_DETAILS
     StepScreenVerifier.mapReady(frame) -> GuardDogScenePolicy.Scene.MAP
     else -> GuardDogScenePolicy.Scene.UNKNOWN
    }
   }catch(_:Exception){GuardDogScenePolicy.Scene.UNKNOWN}
   frame?.recycle()
   raidGuardObserve(g,scene)
  }
 }

 private fun raidGuardObserve(g:Int,scene:GuardDogScenePolicy.Scene){
  if(!running || g!=generation || !raidGuardActive)return
  val confirmed=raidGuardDog.observe(scene)
  if(confirmed!=null){
   raidGuardActive=false
   freeReadings=0
   lastAvailableReadingAt=0L
   note("Guard Dog: confirmed "+confirmed+" in two new frames; resuming Raid safely.")
   // Unresolved launches still require the existing march-count proof.
   if(confirmed==GuardDogScenePolicy.Scene.RAID_DETAILS)
    confirmReturnToMap(g,0,raidTimeTapDelivered)
   else if(raidTimeTapDelivered && launchBaselineCount!=null)
    confirmReturnToMap(g,0,true)
   else{
    launchBaselineCount=null
    raidTimeTapDelivered=false
    schedule(g,350L)
   }
   handler.postDelayed({raidGuardHeartbeat(g)},8000L)
  }else if(raidGuardDog.exhausted()){
   failClosed("Guard Dog: Raid screen unrecognized after 12 fresh checks. Stopped safely.")
  }else handler.postDelayed({raidGuardRead(g)},1250L)
 }

"""
s=once(s," private fun poll(g: Int) {",raid_methods+" private fun poll(g: Int) {","raid watchdog implementation")
raid.write_text(s,encoding="utf-8")

service=src/"OneAttackService.kt"
s=service.read_text(encoding="utf-8")
street_state=""" private val streetGuardDog=GuardDogScenePolicy()
 private var streetGuardActive=false
 private var streetGuardReadSeq=0
 private var streetGuardLastEvidenceAt=0L
 private var streetGuardLastSignature=""
"""
s=once(s," private fun streetWarTick(serial:Int){",street_state+""" private fun streetWarTick(serial:Int){""","street state")
# Locate the START function rather than assuming old tap pacing remains unchanged.
a=s.index(" private fun startStreetWars(")
b=s.index(" private fun pauseStreetWars(",a)
block=s[a:b]
block=once(block,"  streetSerial++\n","""  streetSerial++
  streetGuardDog.verifiedProgress()
  streetGuardActive=false
  streetGuardReadSeq++
  streetGuardLastEvidenceAt=SystemClock.elapsedRealtime()
  streetGuardLastSignature=""
  val guardSerial=streetSerial
  handler.postDelayed({streetGuardHeartbeat(guardSerial)},8000L)
""","street heartbeat start")
s=s[:a]+block+s[b:]
s=once(s," private fun pauseStreetWars(){\n",""" private fun pauseStreetWars(){
  streetGuardActive=false
  streetGuardReadSeq++
""","street pause")
s=once(s," private fun stopStreetWars(reason:String){\n",""" private fun stopStreetWars(reason:String){
  streetGuardActive=false
  streetGuardReadSeq++
""","street stop")
s=once(s," private fun streetWarTick(serial:Int){",
""" private fun streetWarTick(serial:Int){
  if(streetGuardActive)return""","street suppress stale loop")

street_methods=""" private fun streetGuardHeartbeat(serial:Int){
  if(!streetEnabled || streetPaused || serial!=streetSerial || streetGuardActive)return
  val now=SystemClock.elapsedRealtime()
  // Semi-Auto explicitly waits for the player's next mission selection.
  if(streetSemiAuto && streetSemiAwaitManual){
   streetGuardLastEvidenceAt=now
   handler.postDelayed({streetGuardHeartbeat(serial)},8000L)
   return
  }
  // Normal energy recovery and gold-choice flows must not be interrupted.
  if(!energyRecovery.isHandling &&
     now-streetGuardLastEvidenceAt>=180000L){
   streetGuardBegin(serial,"No verified Street Wars scene progress")
   return
  }
  handler.postDelayed({streetGuardHeartbeat(serial)},8000L)
 }

 private fun streetGuardBegin(serial:Int,reason:String){
  if(!streetEnabled || streetPaused || serial!=streetSerial ||
     streetGuardActive || energyRecovery.isHandling)return
  if(!streetGuardDog.begin()){
   pauseStreetWars()
   streetPanel?.update("Guard Dog: Street Wars recovery budget exhausted. Paused safely.")
   return
  }
  streetGuardActive=true
  // Discard old OCR/gesture callbacks. A recovered scene must be newly seen.
  streetSerial++
  val next=streetSerial
  streetBusy=false
  streetHits=0
  streetLastRect=null
  streetGuardReadSeq++
  goalGuardian.recovering(GoalProgressGuardian.Mode.STREET_WARS,reason,
   SystemClock.elapsedRealtime())
  streetPanel?.update("Guard Dog: independently verifying Street Wars scene "+
   "(recovery "+streetGuardDog.attempts+"/4). No blind taps.")
  handler.postDelayed({streetGuardRead(next)},1000L)
 }

 private fun streetGuardRead(serial:Int){
  if(!streetEnabled || streetPaused || serial!=streetSerial || !streetGuardActive)return
  val read=++streetGuardReadSeq
  handler.postDelayed({
   if(streetEnabled && !streetPaused && serial==streetSerial &&
      streetGuardActive && streetGuardReadSeq==read){
    streetGuardReadSeq++
    streetGuardObserve(serial,GuardDogScenePolicy.Scene.UNKNOWN)
   }
  },5000L)
  screenshotFrame{frame->
   if(!streetEnabled || streetPaused || serial!=streetSerial ||
      !streetGuardActive || streetGuardReadSeq!=read){
    frame?.recycle()
    return@screenshotFrame
   }
   if(frame==null){
    streetGuardReadSeq++
    streetGuardObserve(serial,GuardDogScenePolicy.Scene.UNKNOWN)
    return@screenshotFrame
   }
   val radar=try{StreetWarRadarScreen.isRadar(frame)}
    catch(_:Exception){false}
   if(radar){
    frame.recycle()
    streetGuardReadSeq++
    streetGuardObserve(serial,GuardDogScenePolicy.Scene.STREET_RADAR)
    return@screenshotFrame
   }
   // OCR is used only on a stall, not on every heartbeat.
   try{
    streetReader.process(InputImage.fromBitmap(frame,0))
     .addOnSuccessListener{ocr->
      frame.recycle()
      if(streetGuardReadSeq==read && streetEnabled &&
         !streetPaused && serial==streetSerial && streetGuardActive){
       streetGuardReadSeq++
       streetGuardObserve(serial,if(streetVisualGame(ocr.text))
        GuardDogScenePolicy.Scene.STREET_MISSIONS
        else GuardDogScenePolicy.Scene.UNKNOWN)
      }
     }.addOnFailureListener{
      frame.recycle()
      if(streetGuardReadSeq==read && streetEnabled &&
         !streetPaused && serial==streetSerial && streetGuardActive){
       streetGuardReadSeq++
       streetGuardObserve(serial,GuardDogScenePolicy.Scene.UNKNOWN)
      }
     }
   }catch(_:Exception){
    frame.recycle()
    if(streetGuardReadSeq==read){
     streetGuardReadSeq++
     streetGuardObserve(serial,GuardDogScenePolicy.Scene.UNKNOWN)
    }
   }
  }
 }

 private fun streetGuardObserve(serial:Int,scene:GuardDogScenePolicy.Scene){
  if(!streetEnabled || streetPaused || serial!=streetSerial || !streetGuardActive)return
  val confirmed=streetGuardDog.observe(scene)
  if(confirmed!=null){
   streetGuardActive=false
   streetBusy=false
   streetUnknown=0
   streetHits=0
   streetLastRect=null
   streetLastKind=""
   streetGuardLastSignature=""
   streetGuardLastEvidenceAt=SystemClock.elapsedRealtime()
   streetPanel?.update("Guard Dog: confirmed "+confirmed+
    " twice. Resuming normal verified Street Wars recognition.")
   handler.postDelayed({streetWarTick(serial)},360L)
   handler.postDelayed({streetGuardHeartbeat(serial)},8000L)
  }else if(streetGuardDog.exhausted()){
   pauseStreetWars()
   streetPanel?.update("Guard Dog: no stable Street Wars screen after 12 checks. Paused safely.")
  }else handler.postDelayed({streetGuardRead(serial)},1250L)
 }

"""
s=once(s," private fun streetWarTick(serial:Int){",street_methods+" private fun streetWarTick(serial:Int){","street watchdog implementation")
s=once(s," private fun streetHandleDecision(d:VisionEngine.Decision,serial:Int,w:Int,h:Int){\n  if(!streetEnabled||streetPaused||serial!=streetSerial)return",
""" private fun streetHandleDecision(d:VisionEngine.Decision,serial:Int,w:Int,h:Int){
  if(!streetEnabled||streetPaused||serial!=streetSerial||streetGuardActive)return
  // Eighth unknown observation now invokes safe resynchronization rather than
  // immediately pausing without attempting to find a known live scene.
  if(d.kind==VisionEngine.Kind.UNKNOWN && streetUnknown>=7){
   streetGuardBegin(serial,"Eight unknown Street Wars scenes")
   return
  }
  // Only a newly verified scene/action LOCATION is evidence of progression.
  // Gestures and energy spending never reset this timer.
  if(d.kind!=VisionEngine.Kind.UNKNOWN && d.kind!=VisionEngine.Kind.HOLD &&
     d.target!=null){
   val r=d.target!!
   val sig=d.kind.name+":"+(r.centerX()/64)+":"+(r.centerY()/64)
   if(sig!=streetGuardLastSignature){
    streetGuardLastSignature=sig
    streetGuardLastEvidenceAt=SystemClock.elapsedRealtime()
   }
  }""","street unknown escalation and evidence")
service.write_text(s,encoding="utf-8")

for required in [
 "raidGuardHeartbeat(generation)","raidGuardRead(next)",
 "GuardDogScenePolicy.Scene.RAID_DETAILS",
 "GuardDogScenePolicy.Scene.STREET_RADAR",
 "streetGuardHeartbeat(serial)","streetGuardBegin(serial",
 "streetGuardRead(next)","Guard Dog: no stable Street Wars screen"
]:
 assert required in (raid.read_text()+service.read_text()),required
print("v1.32: Guard Dog wired into Raids and Street Wars; Mercenaries and Retreat unchanged")
