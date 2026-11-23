"""Connect Season Farming to STYXYBOT's existing overlay and AccessibilityService."""
from pathlib import Path
import sys

root = Path(sys.argv[1]) / "app/src/main/java/com/styxy/bot"


def replace_once(source, marker, replacement):
    assert source.count(marker) == 1, f"Season Farming integration marker changed: {marker}"
    return source.replace(marker, replacement, 1)


panel = root / "TeachPanel.kt"
source = panel.read_text()
# The legacy Raid row (Raid + compact 20 shortcut) is installed first by
# v1.15-raiding-mode.py. Keep Farming immediately beneath it.
anchor = "   root.addView(raidRow)"
source = replace_once(source, anchor, anchor + "\n  SeasonFarmingControls.add(service,root,startSeason)")
source = replace_once(source, " private val mercRunning: () -> Boolean\n",
                      " private val mercRunning: () -> Boolean,\n private val startSeason: (SeasonFarmingSettings) -> Unit,\n"
                      " private val seasonRunning: () -> Boolean\n")
source = replace_once(source, "PixelFormat.TRANSLUCENT).apply{",
                      "PixelFormat.TRANSLUCENT).apply{\n"
                      "    if(seasonRunning())flags=flags or WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON")
panel.write_text(source)

service = root / "OneAttackService.kt"
source = service.read_text()
source = replace_once(source, '{stopStreetWars("Street War stopped.")}, {toggleMercPause()}, {mercPaused}, {taughtRun||enabled})',
                      '{stopStreetWars("Street War stopped.")}, {toggleMercPause()}, {mercPaused}, {taughtRun||enabled}, {startSeasonFarming(it)}, {seasonRun!=null})')
anchor = " private fun halt(message:String){"
source = replace_once(source, anchor, r''' private var seasonRun:SeasonFarmingRun?=null

 private fun stopSeasonFarming(){
  seasonRun?.stop()
  seasonRun=null
 }

 private fun startSeasonFarming(settings:SeasonFarmingSettings){
  if(!licensePermitsRun())return
  if(Build.VERSION.SDK_INT<30){
   teachPanel?.setControllerStatus("Season Farming requires Android 11 or newer.")
   return
  }
  if(streetEnabled)stopStreetWars("Switched to Season Farming.")
  halt("Switching to Season Farming.")
  closeMarchMonitor()
  if(teachPanel==null)teachPanel=createTeachPanel()
  val run=SeasonFarmingRun(settings,handler,
   { callback -> screenshotFrame(callback=callback) },
   { inGame() }, { LicenseAccess.allowed(this) },
   { status ->
    lastRunStatus=status
    teachPanel?.updateRunStatus(status)
    StyxyDiagnostics.status(this,"Season Farming",status,"Verified game screen",status)
   }, { point,width,height,done -> seasonTap(point,width,height,done) },
   { stage, reason -> StyxyDiagnostics.failure(this,"Season Farming",
    "SEASON_RECOVERY_"+stage,"Verified progress from "+stage,reason,true) })
  seasonRun=run
  teachPanel?.showStopOnly()
  teachPanel?.updateRunStatus("Season Farming · Reading the world map.")
  run.start()
 }

 private fun seasonTap(point:SeasonPoint,width:Int,height:Int,done:(Boolean)->Unit){
  val x=point.x*width
  val y=point.y*height
  if(seasonRun==null || !inGame() || !LicenseAccess.allowed(this) ||
   x<=0 || x>=width || y<=0 || y>=height ||
   teachPanel?.screenBounds()?.contains(x.toInt(),y.toInt())==true){
   done(false);return
  }
  val path=Path().apply{moveTo(x,y)}
  val gesture=GestureDescription.Builder()
   .addStroke(GestureDescription.StrokeDescription(path,0L,48L)).build()
  val accepted=try{
   dispatchProtectedGesture(gesture,object:GestureResultCallback(){
    override fun onCompleted(description:GestureDescription?){done(true)}
    override fun onCancelled(description:GestureDescription?){done(false)}
   },handler)
  }catch(_:Exception){false}
  if(!accepted)done(false)
 }

 private fun halt(message:String){
  stopSeasonFarming()''')
for anchor in [
    " private fun arm(initial:Int){",
    " private fun armTaught(){",
]:
    source = replace_once(source, anchor, anchor + "\n  stopSeasonFarming()")
source = replace_once(source,
    '  if(taughtRun||enabled)halt("Mercenary mode stopped for Street War.")',
    '  stopSeasonFarming()\n  if(taughtRun||enabled)halt("Mercenary mode stopped for Street War.")')
source = replace_once(
    source, "if(taughtRun||enabled||streetEnabled||pending||screenCheckPending){",
    "if(taughtRun||enabled||streetEnabled||seasonRun!=null||pending||screenCheckPending){",
)
service.write_text(source)

# A window-change event expires while the map stays open. Let the existing
# inGame() guard confirm the current game application window on every poll.
accessibility = root.parents[3] / "res/xml/one_attack_accessibility.xml"
source = accessibility.read_text()
anchor = '    android:canTakeScreenshot="true"'
source = replace_once(source, anchor, anchor + '\n    android:canRetrieveWindowContent="true"')
accessibility.write_text(source)
