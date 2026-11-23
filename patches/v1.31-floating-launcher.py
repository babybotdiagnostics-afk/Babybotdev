"""Open STYXYBOT directly into the existing overlay and Mafia City from its launcher icon.

Keep MainActivity accessible for updater, licensing, diagnostics and permissions.
Never arm a bot or enable touch protection just by opening the app.
"""
from pathlib import Path
import sys

activity = Path(sys.argv[1])
source = activity.read_text(encoding="utf-8")
anchor = "  super.onCreate(savedInstanceState)\n"
assert source.count(anchor) == 1, f"Unexpected MainActivity onCreate: {source.count(anchor)}"

helper = ''' private fun openFloatingControllerFromLauncher(): Boolean {
  // Explicit launcher entry only. In-app updates, diagnostics and settings
  // continue opening the full activity normally.
  val launch = intent ?: return false
  if (launch.action != Intent.ACTION_MAIN ||
      !launch.hasCategory(Intent.CATEGORY_LAUNCHER)) return false

  val accessibility = getSystemService(ACCESSIBILITY_SERVICE) as android.view.accessibility.AccessibilityManager
  val enabled = accessibility.getEnabledAccessibilityServiceList(
   android.accessibilityservice.AccessibilityServiceInfo.FEEDBACK_ALL_MASK
  ).any { info ->
   info.resolveInfo.serviceInfo.packageName == packageName &&
    info.resolveInfo.serviceInfo.name.endsWith("OneAttackService")
  }
  if (!enabled) return false // Show normal setup screen if permissions are missing.

  val game = packageManager.getLaunchIntentForPackage("com.yottagames.mafiawar")
   ?: return false // Retain app UI if game missing or not visible.
  try {
   // Show panel only. This does not arm any automation or spend resources.
   sendBroadcast(Intent(OneAttackService.SHOW_PANEL).setPackage(packageName))
   game.addFlags(Intent.FLAG_ACTIVITY_REORDER_TO_FRONT or Intent.FLAG_ACTIVITY_SINGLE_TOP)
   startActivity(game)
   finish() // Do not leave the giant MainActivity behind the game.
   return true
  } catch (_: Exception) {
   return false // Normal UI is always available on launch failure.
  }
 }
'''
marker="class MainActivity : Activity() {"
assert source.count(marker)==1
source=source.replace(marker,marker+"\n"+helper,1)
source=source.replace(anchor, anchor+"  if (openFloatingControllerFromLauncher()) return\n",1)
activity.write_text(source,encoding="utf-8")
print("Launcher icon opens floating controller + Mafia City. Existing explicit screens preserved.")
