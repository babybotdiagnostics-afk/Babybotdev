"""Passive Babybot diagnostics WITHOUT any floating REPORT window.

All crash/error/progress information remains available via MainActivity's
Report Problem and saved ZIP reports. Raid event attribution is corrected.
The overlay is exclusively reserved for Mercenary/Raid controls and STOP.
"""
from pathlib import Path
import sys

src=Path(sys.argv[1])/"app/src/main/java/com/styxy/bot"
raid=src/"RaidMode.kt"
service=src/"OneAttackService.kt"

def once(source,old,new,why):
    assert source.count(old)==1, f"{why}: found {source.count(old)} anchors"
    return source.replace(old,new,1)

r=raid.read_text(encoding="utf-8")
r=once(r,"  status = s\n  statusView?.text = s",
'''  status = s
  StyxyDiagnostics.status(service,"Raids",s,
   "Verified Raid progress and recovery state",s)
  statusView?.text = s''',"raid telemetry")
r=once(r," private fun failClosed(reason: String) {",
''' private fun failClosed(reason: String) {
  if(!reason.contains("Stopped by user",true))
   StyxyDiagnostics.failure(service,"Raids","RAID_ABORT",
    "Verified Raid launch and safe recovery",reason,true)''',"raid error reporting")
raid.write_text(r,encoding="utf-8")

s=service.read_text(encoding="utf-8")
s=once(s,
 'StyxyDiagnostics.status(this,if(streetEnabled && !taughtRun)"Street Wars" else "Mercenary",',
 '''StyxyDiagnostics.status(this,when {
   message.startsWith("Raiding: ") -> "Raids"
   streetEnabled && !taughtRun -> "Street Wars"
   else -> "Mercenaries"
  },''',"correct source attribution")
service.write_text(s,encoding="utf-8")

p=(src/"TeachPanel.kt").read_text(encoding="utf-8")
assert 'babyReportButton()' not in p, "Floating reporting UI must not be installed"
assert 'StyxyDiagnostics.status(service,"Raids"' in r
print("Passive Raid/Mercenary diagnostics retained; no REPORT buttons on floating controls.")
