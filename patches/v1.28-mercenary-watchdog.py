"""v1.28: Safe Mercenary recovery watchdog after verified screen stalls.

Does not touch Street Wars, Raids, Farming, energy spending, or licensing.
Takes no speculative action. Re-enters the existing verified stage handler only
when the screen is recognized twice independently. Preserves the unfinished
round and fails closed after bounded recovery attempts.
"""
from pathlib import Path
import sys

src=Path(sys.argv[1])/"app/src/main/java/com/styxy/bot"
p=src/"OneAttackService.kt"
s=p.read_text(encoding="utf-8")

def once(old,new):
 global s
 assert s.count(old)==1, f"v1.28 missing or ambiguous anchor: {old[:100]!r} ({s.count(old)})"
 s=s.replace(old,new,1)

once(" private var mercPaused=false\n",
""" private var mercPaused=false
 private val mercWatchdog=MercenaryRecoveryPolicy()
 private var mercWatchdogActive=false
""")

once(" private fun armTaught(){",
""" private fun armTaught(){
  mercWatchdog.resetRound()
  mercWatchdogActive=false""")

once(" private fun roundCompleted(current:Int){",
""" private fun roundCompleted(current:Int){
  // A verified completed round gets a fresh bounded recovery budget.
  if(enabled && taughtRun && current==token)mercWatchdog.resetRound()""")

once(" private fun taughtStep(current:Int){",
""" private fun taughtStep(current:Int){
  // No ordinary step may compete with the watchdog's fresh screenshots.
  if(mercWatchdogActive)return""")

once("  handler.postDelayed({taughtStep(current)},firstPause)",
"""  handler.postDelayed({taughtStep(current)},firstPause)
  // This cheap 8-second monitor uses existing progress state, not screenshots.
  handler.postDelayed({mercWatchdogHeartbeat(current)},8000L)""")

hook=' private fun abortTaught(reason:String){'
watchdog=""" private var mercHeartbeatStage=-1
 private var mercHeartbeatRound=-1
 private var mercHeartbeatAt=0L

 // Lightweight timer: no screenshots or gameplay interactions while healthy.
 // It can revive a lost callback, even when the normal stall counter stops
 // receiving frames. Waiting for marches, cooldowns, or user Pause is exempt.
 private fun mercWatchdogHeartbeat(current:Int){
  if(!enabled || !taughtRun || current!=token)return
  val now=SystemClock.elapsedRealtime()
  val waiting=mercPaused || mercWatchdogActive || slotWaiting ||
   pending || screenCheckPending || underfillHandling || raidHandling ||
   stage==4 || mercCooldownUntil>now
  if(waiting || stage!=mercHeartbeatStage ||
     completedRounds!=mercHeartbeatRound){
   mercHeartbeatStage=stage
   mercHeartbeatRound=completedRounds
   mercHeartbeatAt=now
  }else if(now-mercHeartbeatAt>=28000L){
   // No verified progress for 28+ seconds. Check fresh screens, not a tap.
   if(!tryMercWatchdog("Unfamiliar Mercenary screen did not advance")){
    abortTaught("Watchdog: no verified progress; recovery budget exhausted.")
   }
   mercHeartbeatAt=now
  }
  if(enabled && taughtRun && current==token)
   handler.postDelayed({mercWatchdogHeartbeat(current)},8000L)
 }

 // The normal Mercenary loop already checks the screen frequently.
 // Escalate to a slow separate recovery check only on a real stall.
 private fun tryMercWatchdog(reason:String):Boolean{
  if(!enabled || !taughtRun || stage !in 0..3 ||
    mercPaused || pending || underfillHandling || raidHandling)return false
  val recoverable=reason.contains("Unfamiliar Mercenary screen",true) ||
   reason.contains("not recognized after 45s",true) ||
   reason.contains("screen did not advance",true)
  if(!recoverable)return false
  if(mercWatchdogActive)return true
  if(!mercWatchdog.begin())return false
  mercWatchdogActive=true
  stableVisualHits=0
  mercUnreadyFrames=0
  visualMisses=0
  screenCheckPending=false
  val current=token
  val delay=(mercWatchdog.attempts*2000L).coerceAtMost(8000L)
  report("Watchdog: stalled at round "+(completedRounds+1)+"/"+
   requestedRounds+", step "+(stage+1)+"/5. Safely checking the game "+
   "before resuming the SAME round (recovery "+mercWatchdog.attempts+"/4).")
  handler.postDelayed({mercWatchdogCheck(current)},delay)
  return true
 }

 private fun mercWatchdogCheck(current:Int){
  if(!enabled || !taughtRun || current!=token || !mercWatchdogActive)return
  if(mercPaused){
   handler.postDelayed({mercWatchdogCheck(current)},700L)
   return
  }
  if(!safeForegroundForTaught()){
   mercWatchdogActive=false
   abortTaught("Watchdog: game no longer in foreground. No recovery taps.")
   return
  }
  screenshotFrame{frame->
   if(!enabled || !taughtRun || current!=token || !mercWatchdogActive){
    frame?.recycle()
    return@screenshotFrame
   }
   val screen=if(frame==null)MercenaryRecoveryPolicy.Screen.UNKNOWN else try{
    // Never reset through a Tips, raid, underfill, or energy-purchase dialog.
    val energy=EnergyScreenDetector.detect(frame)
    val tips=StaminaPopupDetector.detect(frame)
    val raid=RaidInviteDetector.detect(frame)
    val underfill=UnderfillOpsPopupDetector.detect(frame)
    if(energy.state!=EnergyScreenDetector.State.NOT_ENERGY ||
       tips.state!=StaminaPopupDetector.State.NONE ||
       raid.found || underfill.found)
     MercenaryRecoveryPolicy.Screen.UNKNOWN
    else if(StepScreenVerifier.troopComposerReady(frame))
     MercenaryRecoveryPolicy.Screen.COMPOSER
    else if(StepScreenVerifier.check(frame,2,null,desiredPreset).ready)
     MercenaryRecoveryPolicy.Screen.TARGET
    else if(StepScreenVerifier.check(frame,1,null,desiredPreset).ready)
     MercenaryRecoveryPolicy.Screen.SEARCH
    else if(StepScreenVerifier.mapReady(frame))
     MercenaryRecoveryPolicy.Screen.MAP
    else MercenaryRecoveryPolicy.Screen.UNKNOWN
   }catch(_:Exception){MercenaryRecoveryPolicy.Screen.UNKNOWN}
   frame?.recycle()
   val confirmed=mercWatchdog.observe(screen)
   if(confirmed!=null){
    // Re-enter the existing screen-verified tap path; no tap here.
    stage=confirmed
    stageStartedAt=SystemClock.elapsedRealtime()
    stableVisualHits=0
    mercUnreadyFrames=0
    visualMisses=0
    visualTapStep=-1
    visualTapBounds=null
    trackedX=-1f;trackedY=-1f
    prePresetSignature=null
    presetGestureDeliveredAt=0L
    mercGatePassed=false
    mercWatchdogActive=false
    report("Watchdog recovered "+screen+" after two live checks. "+
      "Resuming round "+(completedRounds+1)+"/"+requestedRounds+
      " at step "+(stage+1)+"/5; no round was counted.")
    handler.postDelayed({taughtStep(current)},mercPace(380L))
   }else if(mercWatchdog.exhausted()){
    mercWatchdogActive=false
    abortTaught("Watchdog: no stable, verified game screen after "+
      mercWatchdog.observations+" checks. Stopped safely; "+
      mercWatchdog.remainingAttempts()+" recovery attempts remain.")
   }else{
    if(mercWatchdog.observations%4==0)
     report("Watchdog checking for a known game screen ("+
      mercWatchdog.observations+"/12). No speculative taps.")
    handler.postDelayed({mercWatchdogCheck(current)},1250L)
   }
  }
 }
"""
once(hook,watchdog+hook)
once(hook,hook+"\n  if(tryMercWatchdog(reason))return")

for required in [
 "mercWatchdog.resetRound()",
 "mercWatchdogCheck(current)",
 "mercWatchdog.observe(screen)",
 "mercWatchdogHeartbeat(current)",
 "if(tryMercWatchdog(reason))return",
 "mercGatePassed=false",
 "StaminaPopupDetector.State.NONE"
 ]:
 assert required in s,required
p.write_text(s,encoding="utf-8")
print("v1.28: bounded, no-blind-tap Mercenary recovery watchdog integrated")
