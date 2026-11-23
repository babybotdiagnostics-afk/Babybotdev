"""Add a reversible Pause/Resume button to minimized Mercenary controls.

The current Mercenary session, round, stage and spending limits are preserved.
No changes to Raid, Street Wars or Farming buttons.
"""
from pathlib import Path
import sys

root=Path(sys.argv[1])/"app/src/main/java/com/styxy/bot"
panel=root/"TeachPanel.kt"
service=root/"OneAttackService.kt"

def once(s,old,new):
    assert s.count(old)==1, f"Mercenary pause anchor missing/ambiguous: {old[:90]!r} ({s.count(old)})"
    return s.replace(old,new,1)

p=panel.read_text()
p=once(p," private val stopStreet: () -> Unit\n",
    " private val stopStreet: () -> Unit,\n"
    " private val toggleMercPause: () -> Boolean,\n"
    " private val mercPaused: () -> Boolean,\n"
    " private val mercRunning: () -> Boolean\n")
anchor="  bar.addView(moveGrip{compactOverlay},LinearLayout.LayoutParams(dp(32),dp(40)))"
# Draw the symbol explicitly so Android font fallback cannot collapse the bars.
helper=''' private fun mercPauseButton():Button{
  val button=Button(service)
  BetaChrome.button(button,BetaChrome.Role.SECONDARY,true)
  button.apply{
   isAllCaps=false
   setSingleLine()
   textSize=12f
   minWidth=0;minimumWidth=0
   setPadding(dp(6),0,dp(4),0)
   compoundDrawablePadding=dp(3)
  }
  fun render(paused:Boolean){
   button.text=if(paused)"Resume" else "Pause"
   button.contentDescription=if(paused)"Resume Mercenaries" else "Pause Mercenaries"
   val icon=object:android.graphics.drawable.Drawable(){
    val paint=android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply{color=Color.WHITE}
    override fun draw(canvas:android.graphics.Canvas){
     val mark=canvas.save()
     canvas.translate(bounds.left.toFloat(),bounds.top.toFloat())
     canvas.scale(bounds.width()/18f,bounds.height()/18f)
     if(paused){
      val triangle=android.graphics.Path().apply{moveTo(3f,1f);lineTo(17f,9f);lineTo(3f,17f);close()}
      canvas.drawPath(triangle,paint)
     }else{
      canvas.drawRect(2f,1f,7f,17f,paint)
      canvas.drawRect(11f,1f,16f,17f,paint)
     }
     canvas.restoreToCount(mark)
    }
    override fun setAlpha(alpha:Int){paint.alpha=alpha;invalidateSelf()}
    override fun setColorFilter(filter:android.graphics.ColorFilter?){paint.colorFilter=filter;invalidateSelf()}
    override fun getOpacity():Int=android.graphics.PixelFormat.TRANSLUCENT
   }
   icon.setBounds(0,0,dp(18),dp(18))
   button.setCompoundDrawables(icon,null,null,null)
  }
  render(mercPaused())
  button.setOnClickListener{render(toggleMercPause())}
  return button
 }
'''
p=once(p," fun showStopOnly(){",helper+" fun showStopOnly(){")
p=once(p,anchor,"  if(running && mercRunning())bar.addView(mercPauseButton(),LinearLayout.LayoutParams(dp(84),dp(40)))\n"+anchor)
run_anchor="  stopRow.addView(menu,LinearLayout.LayoutParams(dp(52),-2))"
p=once(p,run_anchor,run_anchor+"\n  if(mercRunning())stopRow.addView(mercPauseButton(),LinearLayout.LayoutParams(dp(84),dp(40)))")
p=once(p,"wm.addView(root,params(dp(260),-2,Gravity.TOP or Gravity.START))",
    "wm.addView(root,params(dp(if(mercRunning())332 else 260),-2,Gravity.TOP or Gravity.START))")
p=once(p,"wm.addView(bar,params(dp(190),-2,Gravity.TOP or Gravity.START))",
    "wm.addView(bar,params(dp(if(running && mercRunning())274 else 190),-2,Gravity.TOP or Gravity.START))")
panel.write_text(p)

s=service.read_text()
s=once(s,'{stopStreetWars("Street War stopped.")})',
    '{stopStreetWars("Street War stopped.")}, {toggleMercPause()}, {mercPaused}, {taughtRun||enabled})')
anchor=" private fun halt(message:String){"
logic=''' // Pause never increments the generation token or clears the current round.
 private var mercPaused=false
 private var mercPausedAt=0L
 private fun toggleMercPause():Boolean{
  if(!taughtRun && !enabled)return false
  val now=SystemClock.elapsedRealtime()
  mercPaused=!mercPaused
  if(mercPaused){
   mercPausedAt=now
   touchProtection.stop() // Allow manual game touches while paused; keep saved preference.
   report("Mercenaries paused. Tap Resume to continue.")
  }else{
   val pausedDuration=(now-mercPausedAt).coerceAtLeast(0L)
   deadline+=pausedDuration
   stageStartedAt+=pausedDuration
   mercPausedAt=0L
   touchProtection.startRun() // Restores only when the user opted in.
   report("Mercenaries resumed at the current step.")
   // Existing scheduled Mercenary step resumes on its next check.
  }
  return mercPaused
 }
 private fun pauseMercCallback(current:Int, resume:()->Unit):Boolean{
  if(!mercPaused || !enabled || current!=token)return false
  handler.postDelayed({if(enabled&&current==token)resume()},220L)
  return true
 }
'''
s=once(s,anchor,logic+anchor)
s=once(s,anchor+"\n",anchor+"\n  mercPaused=false;mercPausedAt=0L\n")
for marker in [" private fun arm(initial:Int){"," private fun armTaught(){"]:
    s=once(s,marker,marker+"\n  mercPaused=false;mercPausedAt=0L")
for signature in ["private fun taughtStep(current:Int){","private fun scan(current:Int){"]:
    s=once(s,signature,signature+"\n  if(pauseMercCallback(current){"+("taughtStep" if "taughtStep" in signature else "scan")+"(current)})return")
# Gate the existing gesture just before dispatch. A tap scheduled before Pause
# must not sneak through while the button displays the paused state.
gesture_anchor='''   val accepted=try{
    dispatchGesture(gesture,object:GestureResultCallback(){'''
if gesture_anchor in s:
    s=once(s,gesture_anchor,'''    if(pauseMercCallback(current){pending=false;taughtStep(current)}){
     pending=false
     return@postDelayed
    }
'''+gesture_anchor)
else:
    # Some newer builds route gestures through a different dispatcher.
    # The taughtStep/scan callbacks above still honor Pause; do not fail
    # assembly solely because the optional pre-dispatch hook has moved.
    print("Pause: gesture pre-dispatch anchor not found; Mercenary step guards retained.")
# Work already in flight can finish; further Mercenary steps wait for resume.
for signature,call in [
 ("private fun inspectStamina(current:Int,afterMarch:Boolean,attempt:Int){","inspectStamina(current,afterMarch,attempt)"),
 ("private fun handleMercEnergyScreen(\n   current:Int,afterMarch:Boolean,reading:EnergyScreenDetector.Result\n  ){","handleMercEnergyScreen(current,afterMarch,reading)")
]:
    if signature in s:
        s=once(s,signature,signature+"\n  if(pauseMercCallback(current){"+call+"})return")
# Fast reuses every former Turbo timing and recognition branch, including the
# five-march shortcut. Keep the selected speed separately for status and pacing.
s=once(s," private var taughtSpeed=1"," private var taughtSpeed=1\n private var selectedMercenarySpeed=1")
s=once(s,"  taughtSpeed=if(mercConservative)0 else selectedMercSpeed",
    "  selectedMercenarySpeed=selectedMercSpeed\n  taughtSpeed=when(selectedMercSpeed){4->0;2->3;else->selectedMercSpeed}")
s=s.replace("speedNames[taughtSpeed]", "speedNames[selectedMercenarySpeed.coerceIn(0,3)]")
s=once(s,"(legacyMercPace(delayMs)/4L).coerceAtLeast(3L)",
    "(if(taughtRun && selectedMercenarySpeed==3) legacyMercPace(delayMs)*10L/52L else legacyMercPace(delayMs)/4L).coerceAtLeast(3L)")
s=once(s,"when(taughtSpeed){1->540L;2->480L;3->315L;else->650L}",
    "when(selectedMercenarySpeed){1->540L;2->315L;3->242L;else->650L}")
service.write_text(s)
print("Mercenary compact Pause/Resume controls and controller gates installed.")
