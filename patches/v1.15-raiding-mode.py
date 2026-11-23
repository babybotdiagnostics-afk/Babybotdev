"""Add the independent Raiding controller AFTER all existing STYXY patches.

No changes to Mercenary taps, Street War selectors, purchases, licensing or
signing. A separate launch button opens the automatic optical controller.
"""
from pathlib import Path
import sys

project = Path(sys.argv[1])
src = project / "app/src/main/java/com/styxy/bot"
service = src / "OneAttackService.kt"
panel = src / "TeachPanel.kt"
s = service.read_text(encoding="utf-8")
p = panel.read_text(encoding="utf-8")

def once(text, old, new, label):
    count = text.count(old)
    assert count == 1, f"Raiding {label}: expected one anchor, found {count}"
    return text.replace(old, new, 1)

s = once(s,
    " private var teachPanel:TeachPanel?=null",
    " private var teachPanel:TeachPanel?=null\n private var raidMode:RaidMode?=null",
    "owned controller")

s = once(s,
    " private fun createTeachPanel():TeachPanel =",
    """ /** Raiding has independent automatic optical control and monitoring. */
 fun openRaidingMode(quick:Boolean=false){
  if(!licensePermitsRun())return
  if(streetEnabled)stopStreetWars("Switched to Raiding.")
  halt("Switching to Raiding")
  closeMarchMonitor()
  if(raidMode==null) raidMode=RaidMode(this,
   {callback->
    if(LicenseAccess.allowed(this))screenshotFrame(callback=callback) else callback(null)
   }, {inGame() && LicenseAccess.allowed(this)}, {report(it)})
  if(quick) raidMode?.startTwenty() else raidMode?.openOptical()
 }
 /** Return to the compact main STYXYBOT controller without restarting a bot. */
 fun raidBackToMainMenu(){
  raidMode?.close()
  releaseTouchShield()
  if(teachPanel==null)teachPanel=createTeachPanel()
  teachPanel?.open()
 }
 private fun createTeachPanel():TeachPanel =""",
    "entry point")

s = once(s,
    ' private fun halt(message:String){',
    ' private fun halt(message:String){\n  raidMode?.close()',
    "STOP isolation")

for anchor in (
    " private fun arm(initial:Int){\n  if(!licensePermitsRun())return",
    " private fun armTaught(){\n  if(!licensePermitsRun())return",
    "  if(!licensePermitsRun())return\n  if(taughtRun||enabled)halt(\"Mercenary mode stopped for Street War.\")",
):
    s = once(s, anchor, anchor.replace("if(!licensePermitsRun())return",
                                      "if(!licensePermitsRun())return\n  raidMode?.close()"),
             "close Raiding when switching modes")

p = once(p,
    "   root.addView(semiStreetButton)",
    """   root.addView(semiStreetButton)
   // Independent Raiding, not a Street War/Mercenary checkbox.
   val raidingButton=Button(service).apply{
    text="Raid";isAllCaps=false;textSize=12f
    contentDescription="Open automatic optical Raiding. No teaching required."
    setOnClickListener{(service as? OneAttackService)?.openRaidingMode()}
   }
   BetaChrome.button(raidingButton,BetaChrome.Role.SECONDARY,true)
   val raidRow=LinearLayout(service)
   raidRow.addView(raidingButton,LinearLayout.LayoutParams(0,-1,1f))
   val quickRaid=Button(service).apply{
    text="20"
    contentDescription="Start 20 raids"
    setOnClickListener{(service as? OneAttackService)?.openRaidingMode(true)}
   }
   BetaChrome.button(quickRaid,BetaChrome.Role.PRIMARY,true)
   val targetSize=(48*service.resources.displayMetrics.density+0.5f).toInt()
   raidRow.addView(quickRaid,LinearLayout.LayoutParams(targetSize,targetSize))
   root.addView(raidRow)""",
    "Raiding launch button")

service.write_text(s, encoding="utf-8")
panel.write_text(p, encoding="utf-8")
print("Raiding mode isolated and wired to existing STOP.")
