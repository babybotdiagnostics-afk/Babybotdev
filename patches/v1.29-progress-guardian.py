"""Shared Progress Guardian integration applied after v1.28.
Does not authorize new tap points, energy purchases, or license changes.
"""
from pathlib import Path
import sys
root=Path(sys.argv[1])/"app/src/main/java/com/styxy/bot"
def once(s,old,new,label):
 assert s.count(old)==1, f"{label}: expected one anchor, found {s.count(old)}"
 return s.replace(old,new,1)

path=root/"OneAttackService.kt"
s=path.read_text(encoding="utf-8")
s=once(s," private var mercHeartbeatStage=-1",
""" private val goalGuardian=GoalGuardRegistry.guardian
 private var mercHeartbeatStage=-1""","service guardian")
s=once(s,"  completedRounds=0\n",
"""  completedRounds=0
  goalGuardian.start(GoalProgressGuardian.Mode.MERCENARIES,
   requestedRounds,0,"Starting",SystemClock.elapsedRealtime())
""","merc start")
s=once(s,"   stage==4 || mercCooldownUntil>now\n",
"""   stage==4 || mercCooldownUntil>now
  // The authoritative count is completedRounds, not gestures delivered.
  val goalState=goalGuardian.observe(GoalProgressGuardian.Mode.MERCENARIES,
   completedRounds,requestedRounds,"step "+(stage+1),now,waiting)
  if(goalState.state==GoalProgressGuardian.State.STALLED &&
     !waiting && !mercWatchdogActive && stage in 0..3)
   tryMercWatchdog("Unfamiliar Mercenary screen did not advance")
""","merc progress heartbeat")
s=once(s,"  mercWatchdogActive=true\n",
"""  mercWatchdogActive=true
  goalGuardian.recovering(GoalProgressGuardian.Mode.MERCENARIES,
   "Recovering stalled Mercenary stage",SystemClock.elapsedRealtime())
""","merc recovery")
s=once(s,'    mercWatchdogActive=false\n    report("Watchdog recovered "+screen',
'''    mercWatchdogActive=false
    goalGuardian.observe(GoalProgressGuardian.Mode.MERCENARIES,
     completedRounds,requestedRounds,"step "+(stage+1),SystemClock.elapsedRealtime())
    report("Watchdog recovered "+screen''',"verified merc resync")
s=once(s," private fun report(message:String){",
""" private fun report(message:String){
  if(streetEnabled && !taughtRun && !enabled){
   // Street Wars has no universally verified absolute completion counter.
   // Observe only; never claim a mission succeeded because of a tap.
   goalGuardian.observe(GoalProgressGuardian.Mode.STREET_WARS,
    null,null,message,SystemClock.elapsedRealtime(),
    message.contains("wait",true) || message.contains("cooldown",true))
  }
""","street status")
path.write_text(s,encoding="utf-8")

path=root/"RaidMode.kt"
s=path.read_text(encoding="utf-8")
s=once(s," private var running = false",
""" private val goalGuardian=GoalGuardRegistry.guardian
 private var running = false""","raid guardian")
s=once(s,"  sent = 0\n",
"""  sent = 0
  goalGuardian.start(GoalProgressGuardian.Mode.RAIDS,
   if(sessionEternal)null else sessionGoal,0,"Launching",SystemClock.elapsedRealtime())
""","raid start")
s=once(s," private fun note(s: String) {\n  if (status == s) return",
""" private fun note(s: String) {
  if(running)goalGuardian.observe(GoalProgressGuardian.Mode.RAIDS,
   sent,if(sessionEternal)null else sessionGoal,s,SystemClock.elapsedRealtime(),
   s.contains("waiting",true) || s.contains("occupied",true) ||
    s.contains("marches out",true) || s.contains("watching for return",true))
  if (status == s) return""","raid status")
s=once(s,"     sent++\n",
"""     sent++
     // This follows verified march-count evidence, not an unverified tap.
     goalGuardian.observe(GoalProgressGuardian.Mode.RAIDS,
      sent,if(sessionEternal)null else sessionGoal,"Raid confirmed",
      SystemClock.elapsedRealtime())
""","raid proven count")
s=once(s,"  val total = sent\n  stop()",
"""  val total = sent
  goalGuardian.complete(GoalProgressGuardian.Mode.RAIDS,SystemClock.elapsedRealtime())
  stop()""","raid completed")
s=once(s," private fun failClosed(reason: String) {\n  stop()",
""" private fun failClosed(reason: String) {
  goalGuardian.blocked(GoalProgressGuardian.Mode.RAIDS,reason)
  stop()""","raid blocked")
path.write_text(s,encoding="utf-8")

path=root/"SeasonFarmingRun.kt"
s=path.read_text(encoding="utf-8")
s=once(s," private val poll = Runnable { captureScreen() }",
""" private val goalGuardian=GoalGuardRegistry.guardian
 private val poll = Runnable { captureScreen() }
 init {
  goalGuardian.start(GoalProgressGuardian.Mode.SEASON_FARMING,
   null,0,"MAP",SystemClock.elapsedRealtime())
 }""","season guardian")
s=once(s,'  status("Season Farming · ${stage.name} · $message")',
'''  goalGuardian.observe(GoalProgressGuardian.Mode.SEASON_FARMING,
   departures,null,stage.name,now(),
   message.contains("Waiting",true) || message.contains("Next search",true) ||
    message.contains("No eligible sites",true),message)
  status("Season Farming · ${stage.name} · $message")''',"season status")
s=once(s,"  stageStarted = now()\n",
"""  stageStarted = now()
  goalGuardian.observe(GoalProgressGuardian.Mode.SEASON_FARMING,
   departures,null,stage.name,stageStarted)
""","season stage")
s=once(s,"     departures++\n",
"""     departures++
     // Verified by repeated readings of the game's march HUD.
     goalGuardian.observe(GoalProgressGuardian.Mode.SEASON_FARMING,
      departures,null,"MAP",now())
""","season proof")
s=once(s,"  capture { frame ->",
"""  val health=goalGuardian.heartbeat(GoalProgressGuardian.Mode.SEASON_FARMING,now())
  if(health?.state==GoalProgressGuardian.State.STALLED &&
     stage!=Stage.MAP && stage!=Stage.RECOVER && stage!=Stage.DEPARTURE){
   recover("Progress Guardian: stage stalled. Rechecking from a known screen.")
   return
  }
  capture { frame ->""","season check")
path.write_text(s,encoding="utf-8")
print("Progress Guardian integrated with Mercenaries, Raids, Street Wars telemetry and Farming.")
