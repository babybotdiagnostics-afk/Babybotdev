from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
needle='  val dryRunButton = Button(this).apply {'
assert s.count(needle)==1
new='''  // v0.13: explicitly supervised single-attack rehearsal.
  // Never dispatch Android input or automatically march.
  var supervisedStage = 0
  val supervised = Button(this).apply {
   text="SUPERVISED ATTACK: BEGIN (NO AUTO TAPS)"
   setOnClickListener {
    supervisedStage=1
    status.text="SUPERVISED 1/4: In Mafia City, find and open ONE mercenary's attack screen. Return here when ready."
   }
  }
  val supervisedNext = Button(this).apply {
   text="SUPERVISED: CONFIRM NEXT MANUAL STEP"
   setOnClickListener {
    when(supervisedStage) {
     1 -> { supervisedStage=2; status.text="SUPERVISED 2/4: In Mafia City, select your configured Preset ${presetChoice.selectedItemPosition+1}. Check troop count and target manually, then return." }
     2 -> { supervisedStage=3; status.text="SUPERVISED 3/4: You must tap MARCH yourself in Mafia City after checking target and troops. Nothing is sent by the bot." }
     3 -> { supervisedStage=4; status.text="SUPERVISED 4/4: Verify the actual mercenary result in game. Only count a confirmed defeat. No auto-attack or repeat." }
     else -> status.text="Begin a supervised attack first. No game inputs were sent."
    }
   }
  }
  val supervisedStop = Button(this).apply {
   text="STOP SUPERVISED TEST"
   setOnClickListener {
    supervisedStage=0
    dryRun=false
    status.text="Supervised test stopped. No automatic taps or marches."
   }
  }
'''
s=s.replace(needle,new+needle)
needle2='  root.addView(captureUnselected);root.addView(dryRunButton);'
assert s.count(needle2)==1
s=s.replace(needle2,'  root.addView(supervised);root.addView(supervisedNext);root.addView(supervisedStop);root.addView(captureUnselected);root.addView(dryRunButton);')
s=s.replace('STYXY BOT · V0.12','STYXY BOT · V0.13')
p.write_text(s)
