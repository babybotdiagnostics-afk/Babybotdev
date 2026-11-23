"""Integrate Elusive Desert Raider 10 under a single Season tab, no presets.

The Season Farming and Raider modes share protected Android screenshot/tap
adapters but have entirely separate state and counters. Fail if a code anchor
drifts so the APK cannot silently ship without the new feature.
"""
from pathlib import Path
import sys

project=Path(sys.argv[1])
src=project/"app/src/main/java/com/styxy/bot"

def replace_once(text,old,new,what):
    count=text.count(old)
    assert count==1, f"Season Raider {what}: expected 1, found {count}"
    return text.replace(old,new,1)

controls=src/"SeasonFarmingControls.kt"
s=controls.read_text()
s=replace_once(s,
 "fun add(service: AccessibilityService, root: LinearLayout, startRun: (SeasonFarmingSettings) -> Unit) {",
 "fun add(service: AccessibilityService, root: LinearLayout, startRun: (SeasonFarmingSettings) -> Unit, startRaider: () -> Unit) {",
 "Season callback")
s=replace_once(s,'button("▸ SEASON FARMING")','button("▸ SEASON")',"Season tab title")
s=replace_once(s,'"▾ SEASON FARMING" else "▸ SEASON FARMING"','"▾ SEASON" else "▸ SEASON"',"Season tab fold")
s=replace_once(s,'  root.addView(fold)\n  var current=SeasonFarmingPreferences.load(service)',
 '''  root.addView(fold)
  val raider=button("ELUSIVE DESERT RAIDER · 10").apply {
   BetaChrome.button(this,BetaChrome.Role.ACTIVE,true)
   textSize=13f
   setOnClickListener{ startRaider() }
  }
  fold.addView(raider)
  fold.addView(caption("10 targets · summon, attack, wait for disappearance. No preset selection."))
  fold.addView(caption("SEASON FARMING"))
  var current=SeasonFarmingPreferences.load(service)''',"Raider entry")
controls.write_text(s)

panel=src/"TeachPanel.kt"
s=panel.read_text()
s=replace_once(s,
 ' private val seasonRunning: () -> Boolean\n',
 ' private val seasonRunning: () -> Boolean,\n private val startRaider: () -> Unit\n',
 "TeachPanel constructor")
s=replace_once(s,
 'SeasonFarmingControls.add(service,root,startSeason)',
 'SeasonFarmingControls.add(service,root,startSeason,startRaider)',
 "Season tab opening")
panel.write_text(s)

service=src/"OneAttackService.kt"
s=service.read_text()
s=replace_once(s,
 '{startSeasonFarming(it)}, {seasonRun!=null})',
 '{startSeasonFarming(it)}, {seasonRun!=null || seasonRaiderRun!=null}, {startSeasonRaider()})',
 'TeachPanel service args')
s=replace_once(s,
 ' private var seasonRun:SeasonFarmingRun?=null',
 ''' private var seasonRun:SeasonFarmingRun?=null
 private var seasonRaiderRun:SeasonRaiderRun?=null

 private fun stopSeasonRaider(){
  seasonRaiderRun?.stop()
  seasonRaiderRun=null
 }

 /** A separate confirmed-kill counter, never shared with raid or gathering. */
 private fun startSeasonRaider(){
  if(!licensePermitsRun())return
  if(android.os.Build.VERSION.SDK_INT<30){
   teachPanel?.setControllerStatus("Elusive Desert Raider requires Android 11 or newer.")
   return
  }
  if(streetEnabled)stopStreetWars("Switched to Season Raider.")
  halt("Switching to Season Raider.")
  closeMarchMonitor()
  if(teachPanel==null)teachPanel=createTeachPanel()
  val run=SeasonRaiderRun(handler,
   { callback -> screenshotFrame(callback=callback) },
   { inGame() }, { LicenseAccess.allowed(this) },
   { message ->
    lastRunStatus=message
    teachPanel?.updateRunStatus(message)
    StyxyDiagnostics.status(this,"Season Raider",message,"Verified game screen",message)
   },
   { point,width,height,done -> seasonTap(point,width,height,done) },
   { stage,reason ->
    StyxyDiagnostics.failure(this,"Season Raider",stage,
     "Elusive Desert Raider verification failed",reason,true)
   },
   {
    lastRunStatus="Season Raider: 10/10 done."
    teachPanel?.updateRunStatus(lastRunStatus)
   })
  seasonRaiderRun=run
  teachPanel?.showStopOnly()
  run.start()
 }''',"service session")
s=replace_once(s,
 ' private fun halt(message:String){\n  stopSeasonFarming()',
 ' private fun halt(message:String){\n  stopSeasonRaider()\n  stopSeasonFarming()',
 'global STOP')
s=replace_once(s,
 'if(seasonRun==null || !inGame() || !LicenseAccess.allowed(this) ||',
 'if((seasonRun==null && seasonRaiderRun==null) || !inGame() || !LicenseAccess.allowed(this) ||',
 'protected tap authorization')
for anchor in (' private fun arm(initial:Int){',' private fun armTaught(){'):
 s=replace_once(s,anchor,anchor+'\n  stopSeasonRaider()','mode switch '+anchor)
s=replace_once(s,
 '  stopSeasonFarming()\n  if(taughtRun||enabled)halt("Mercenary mode stopped for Street War.")',
 '  stopSeasonRaider()\n  stopSeasonFarming()\n  if(taughtRun||enabled)halt("Mercenary mode stopped for Street War.")',
 'Street War switch')
s=replace_once(s,
 'if(taughtRun||enabled||streetEnabled||seasonRun!=null||pending||screenCheckPending){',
 'if(taughtRun||enabled||streetEnabled||seasonRun!=null||seasonRaiderRun!=null||pending||screenCheckPending){',
 'active session poll')
service.write_text(s)

print("Season tab, independent Raider 10 loop, STOP, license checks, and diagnostics installed.")
