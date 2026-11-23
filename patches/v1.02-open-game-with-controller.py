"""Open Mafia City when the existing floating-controller button is pressed."""
from pathlib import Path
import sys
activity, manifest = map(Path, sys.argv[1:])
a=activity.read_text(encoding="utf-8")
m=manifest.read_text(encoding="utf-8")
old='''    status.text="Manual panel requested. Switching to Mafia City."
    moveTaskToBack(true)'''
new='''    status.text="Floating controller requested. Opening Mafia City."
    val game = packageManager.getLaunchIntentForPackage("com.yottagames.mafiawar")
    if (game != null) {
     game.addFlags(Intent.FLAG_ACTIVITY_REORDER_TO_FRONT or Intent.FLAG_ACTIVITY_SINGLE_TOP)
     try { startActivity(game) } catch (e: Exception) {
      status.text="Could not open Mafia City: " + e.message
      moveTaskToBack(true)
     }
    } else {
     status.text="Mafia City not installed or not visible. Open it manually."
     moveTaskToBack(true)
    }'''
assert a.count(old)==1, "Existing floating controller action not found"
a=a.replace(old,new,1)
q='''<queries>
        <package android:name="com.yottagames.mafiawar" />
    </queries>'''
assert m.count("<application")==1
if "com.yottagames.mafiawar" not in m:
 m=m.replace("<application",q+"\n    <application",1)
activity.write_text(a,encoding="utf-8")
manifest.write_text(m,encoding="utf-8")
print("Floating controller now opens Mafia City; existing updater remains enabled")
