from pathlib import Path
import re
import sys

p=Path(sys.argv[1])
s=p.read_text()

# Apply AFTER the existing legacy interface, teachable panel, and feedback
# patches. Keep those tools usable under Advanced rather than deleting them.
old=re.compile(
 r'  root\.addView\(title\);root\.addView\(status\);[^\n]+\n'
 r'  root\.addView\(preview,LinearLayout\.LayoutParams\(-1,0,1f\)\)\n'
 r'  root\.addView\(checkTouch\);[^\n]+\n'
)
replacement='''  // v0.21: everyday controls only; expert tools are still accessible.
  title.text="STYXY BOT · v0.24"
  status.text="Choose a troop preset, open STYXY, then run mercenary attacks in Mafia City."
  presetTitle.text="Troop preset used for every attack (1–10)"
  teachPanelButton.text="OPEN FLOATING CONTROLLER"
  accessibilitySetup.text="ACCESSIBILITY SETTINGS"

  root.addView(title)
  val quickHelp=TextView(this).apply {
   text="Select a preset, then open the floating controller."
   textSize=13f
   setTextColor(Color.LTGRAY)
  }
  root.addView(quickHelp)
  root.addView(presetTitle)
  root.addView(presetChoice)
  root.addView(teachPanelButton)
  root.addView(accessibilitySetup)
  root.addView(attackStatus)

  val advancedArea=LinearLayout(this).apply {
   orientation=LinearLayout.VERTICAL
  }
  val advancedScroll=ScrollView(this).apply {
   visibility=View.GONE
   addView(advancedArea)
  }
  val advancedToggle=Button(this).apply {
   text="Advanced training & diagnostics ▾"
   isAllCaps=false
   setOnClickListener {
    advancedScroll.visibility=if(advancedScroll.visibility==View.GONE)
     View.VISIBLE else View.GONE
    text=if(advancedScroll.visibility==View.VISIBLE)
     "Hide advanced tools ▴"
    else "Advanced training & diagnostics ▾"
   }
  }
  root.addView(advancedToggle)
  root.addView(advancedScroll,LinearLayout.LayoutParams(-1,0,1f))
  advancedArea.addView(status)
  advancedArea.addView(checkTouch)
  advancedArea.addView(savedStatus)
  advancedArea.addView(choice)
  advancedArea.addView(start)
  advancedArea.addView(preview,LinearLayout.LayoutParams(
   -1,(340f*resources.displayMetrics.density).toInt()))
  advancedArea.addView(captureUnselected)
  advancedArea.addView(dryRunButton)
  advancedArea.addView(nextStep)
  advancedArea.addView(clear)
  advancedArea.addView(stop)
  advancedArea.addView(armOne)
  advancedArea.addView(armSequence)
  advancedArea.addView(stopOne)
'''
s,n=old.subn(lambda m:replacement,s)
if n!=1:raise ValueError(f"Expected exactly one legacy layout block, got {n}")

p.write_text(s)
