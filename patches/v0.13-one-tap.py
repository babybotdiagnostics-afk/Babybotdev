from pathlib import Path
import sys
p=Path(sys.argv[1]); s=p.read_text()
needle='  val dryRunButton = Button(this).apply {'
assert s.count(needle)==1
addition='''  fun touchServiceEnabled(): Boolean {
   val mgr = getSystemService(ACCESSIBILITY_SERVICE) as android.view.accessibility.AccessibilityManager
   return mgr.getEnabledAccessibilityServiceList(android.accessibilityservice.AccessibilityServiceInfo.FEEDBACK_ALL_MASK)
    .any { it.resolveInfo.serviceInfo.packageName == packageName &&
           it.resolveInfo.serviceInfo.name.endsWith("OneAttackService") }
  }
  val checkTouch = Button(this).apply {
   text="CHECK TOUCH SERVICE STATUS"
   setOnClickListener {
    status.text = if (touchServiceEnabled()) "Touch service ENABLED. Ready to open manual panel."
     else "Touch service OFF. No touches can run. STYXY will stay open."
   }
  }
  val accessibilitySetup = Button(this).apply {
   text="ENABLE ONE-ATTACK TOUCH CONTROL"
   setOnClickListener {
    startActivity(Intent(android.provider.Settings.ACTION_ACCESSIBILITY_SETTINGS))
    status.text="Enable STYXY Bot in Installed apps > Accessibility, then return here."
   }
  }
  val armOne = Button(this).apply {
   text="APPROVE ONE MARCH TAP"
   setOnClickListener {
    if (!touchServiceEnabled()) { status.text="Touch service OFF. Cannot send tap."; return@setOnClickListener }
    sendBroadcast(Intent(OneAttackService.ARM).setPackage(packageName))
    status.text="One March tap requested. Returning to game automatically."
    moveTaskToBack(true)
   }
  }
  val armSequence = Button(this).apply {
   text="RUN ONE MERCENARY (5 STEPS)"
   setOnClickListener {
    if (!touchServiceEnabled()) { status.text="Touch service OFF. Cannot run sequence."; return@setOnClickListener }
    sendBroadcast(Intent(OneAttackService.ARM_SEQUENCE).setPackage(packageName))
    status.text="ONE MERCENARY armed. Returning to Mafia City automatically."
    moveTaskToBack(true)
   }
  }
  val teachPanelButton = Button(this).apply {
   text="OPEN TEACHABLE TOUCH PANEL"
   setOnClickListener {
    if (!touchServiceEnabled()) { status.text="Touch service OFF. Panel requires Accessibility."; return@setOnClickListener }
    sendBroadcast(Intent(OneAttackService.SHOW_PANEL).setPackage(packageName))
    status.text="Manual panel requested. Switching to Mafia City."
    moveTaskToBack(true)
   }
  }
  val stopOne = Button(this).apply {
   text="STOP ONE-ATTACK MODE"
   setOnClickListener {
    sendBroadcast(Intent(OneAttackService.STOP).setPackage(packageName))
    status.text="Stopped. No further taps authorized."
   }
  }
'''
s=s.replace(needle,addition+needle)
needle='  root.addView(captureUnselected);root.addView(dryRunButton);root.addView(nextStep);root.addView(clear);root.addView(stop)'
assert s.count(needle)==1
s=s.replace(needle,'  root.addView(checkTouch);root.addView(accessibilitySetup);root.addView(armOne);root.addView(armSequence);root.addView(teachPanelButton);root.addView(stopOne);root.addView(captureUnselected);root.addView(dryRunButton);root.addView(nextStep);root.addView(clear);root.addView(stop)')
# Save preview dimensions so service can map preset rectangle to game pixels.
s=s.replace('     .putFloat("preset_left", area.left).putFloat("preset_top", area.top)', '     .putInt("preset_view_width", preview.width).putInt("preset_view_height", preview.height)\n     .putFloat("preset_left", area.left).putFloat("preset_top", area.top)')
s=s.replace('STYXY BOT · V0.12','STYXY BOT · V0.15')
p.write_text(s)
