from pathlib import Path
import sys

p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8")
def replace_once(old,new):
    global s
    n=s.count(old)
    if n!=1:
        raise AssertionError(f"Expected one beta UI marker, got {n}: {old[:90]}")
    s=s.replace(old,new)

replace_once(
    'setBackgroundColor(Color.rgb(15,20,29))',
    'background=BetaChrome.panel(this@MainActivity)')
replace_once(
    'title.text="STYXY BOT · v0.24"',
    'title.text="BETA 0.28  •  PRIVATE TEST BUILD"\n'
    '  title.textSize=12f\n'
    '  title.setTextColor(BetaChrome.GOLD)')
replace_once(
    'status.text="Choose a troop preset, open STYXY, then run mercenary attacks in Mafia City."',
    'status.text="Open the floating controller, select a troop preset, and start a supervised run."')
replace_once(
    'presetTitle.text="Troop preset used for every attack (1–10)"',
    'presetTitle.text="Advanced: legacy preset calibration (1–10)"')
replace_once(
    'val quickHelp=TextView(this).apply {\n'
    '   text="Select a preset, then open the floating controller."',
    'val quickHelp=TextView(this).apply {\n'
    '   text="Control speed, presets and rounds directly from the floating window."')
replace_once(
    '  root.addView(title)\n  val quickHelp=',
    '  root.addView(BetaChrome.header(this))\n'
    '  root.addView(BetaChrome.separator(this),LinearLayout.LayoutParams(-1,3))\n'
    '  root.addView(title)\n  val quickHelp=')
replace_once(
    '  root.addView(presetTitle)\n  root.addView(presetChoice)\n'
    '  root.addView(teachPanelButton)\n  root.addView(accessibilitySetup)\n'
    '  root.addView(attackStatus)',
    '''  val calibrationPrefs=getSharedPreferences("styxy_taught_points",MODE_PRIVATE)
  val trained=listOf("map","search","attack","preset","march").count{
   calibrationPrefs.contains(it+"_x") && calibrationPrefs.contains(it+"_y")
  }
  val setupStatus=TextView(this).apply {
   text=if(trained==5)
    "DEVICE SETUP: 5/5 saved positions  •  Accessibility must remain enabled"
   else
    "FIRST RUN: Enable STYXY Accessibility, then calibrate and test the five buttons. "+
    "Saved touch positions are specific to each phone."
   textSize=12f
   setTextColor(if(trained==5)BetaChrome.GOLD else BetaChrome.GLOW)
   setPadding(6,10,6,10)
  }
  BetaChrome.button(teachPanelButton,BetaChrome.Role.PRIMARY)
  BetaChrome.button(accessibilitySetup,BetaChrome.Role.SECONDARY)
  root.addView(setupStatus)
  root.addView(teachPanelButton)
  root.addView(accessibilitySetup)
  attackStatus.setTextColor(BetaChrome.GOLD)
  root.addView(attackStatus)''')
replace_once(
    '  advancedArea.addView(status)',
    '  advancedArea.addView(BetaChrome.caption(this,"Advanced training & diagnostics"))\n'
    '  advancedArea.addView(presetTitle)\n'
    '  advancedArea.addView(presetChoice)\n'
    '  advancedArea.addView(status)')
replace_once(
    '  root.addView(advancedToggle)',
    '  BetaChrome.button(advancedToggle,BetaChrome.Role.SECONDARY)\n'
    '  root.addView(advancedToggle)')
replace_once(
    '  advancedArea.addView(checkTouch)',
    '  BetaChrome.button(checkTouch,BetaChrome.Role.SECONDARY,true)\n'
    '  advancedArea.addView(checkTouch)')
p.write_text(s,encoding="utf-8")
