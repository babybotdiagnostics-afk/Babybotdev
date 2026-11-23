"""STYXYBOT/Babybot floating-window parity and separate Raid settings.

Works on both assembled OWNER and licensed FRIEND projects. No changes to
automation engines, permissions, purchase safeguards, licensing, or reports.
"""
from pathlib import Path
import sys

project=Path(sys.argv[1])
src=project/"app/src/main/java/com/styxy/bot"
panel=src/"TeachPanel.kt"
raid=src/"RaidMode.kt"
owner_install=Path("owner-retreat/install.py").read_text(encoding="utf-8")

def once(s,old,new,label):
    n=s.count(old)
    assert n==1, f"{label}: expected one anchor, saw {n}"
    return s.replace(old,new,1)

def owner_template(name):
    marker=name+' = """'
    assert owner_install.count(marker)==1, "Owner UI template moved: "+name
    return owner_install.split(marker,1)[1].split('"""',1)[0]

p=panel.read_text(encoding="utf-8")

# Shared v1.17 SETTINGS is misleading, because Raid settings belong in Raid.
# Keep Mercenary presets by attaching the existing controls to mercFold;
# move (not duplicate) the Raid preset controls into the Raid window.
start='  // Shared top-level settings, independent of Mercenary/Street War folds.'
end='  root.addView(settingsFold)'
assert p.count(start)==1 and p.count(end)==1, "Old top-level Settings fold changed"
a=p.index(start)
b=p.index(end,a)+len(end)
p=p[:a]+p[b:].removeprefix('\n')

raid_selector_start='  val raidPresetButtons=mutableListOf<Button>()'
raid_selector_end='  refreshRaidPresetButtons(presetPrefs.getInt("raid_troop_preset",6).coerceIn(1,10))'
if raid_selector_start in p:
    assert p.count(raid_selector_start)==1 and p.count(raid_selector_end)==1
    a=p.index(raid_selector_start)
    b=p.index(raid_selector_end,a)+len(raid_selector_end)
    p=p[:a]+p[b:].removeprefix('\n')
else:
    assert raid_selector_end not in p
assert 'settingsFold.addView(' in p, "Mercenary preset controls are missing"
p=p.replace('settingsFold.addView(', 'mercFold.addView(')
assert 'settingsToggle' not in p and 'settingsFold' not in p
assert 'refreshPresetButtons(presetPrefs.getInt("troop_preset",6)' in p and 'mercFold.addView(line)' in p, "Mercenary preset control was lost"

# Babybot reuses OWNER's exact existing resize code. OWNER already has it.
if 'resizeGrip({controller},scroll)' not in p:
    size_pref=' private val positionPrefs=service.getSharedPreferences("styxy_floating_position",Context.MODE_PRIVATE)'
    p=once(p,size_pref,
       size_pref+'\n private val panelSizePrefs=service.getSharedPreferences("styxy_floating_size",Context.MODE_PRIVATE)',
       "main panel size preferences")
    p=once(p,' fun open(){',owner_template('resize_methods')+' fun open(){',
       "main panel corner grip")
    p=once(p,'  val setupToggle=Button(service).apply{',
       owner_template('size_controls')+'  val setupToggle=Button(service).apply{',
       "main panel width slider")
    old='''  shell.addView(state)
  controller=shell
  val display=screen()
  wm.addView(shell,params((display.x*.70f).toInt(),
   WindowManager.LayoutParams.WRAP_CONTENT,Gravity.TOP or Gravity.END))'''
    new='''  shell.addView(state)
  val resizeFooter=LinearLayout(service).apply {
   orientation=LinearLayout.HORIZONTAL
   gravity=Gravity.END or Gravity.CENTER_VERTICAL
  }
  resizeFooter.addView(TextView(service).apply {
   text="Resize ↘";textSize=10f;setTextColor(BetaChrome.STEEL)
  })
  resizeFooter.addView(resizeGrip({controller},scroll),
   LinearLayout.LayoutParams(dp(34),dp(28)))
  shell.addView(resizeFooter)
  controller=shell
  val display=screen()
  val minWidth=dp(158).coerceAtMost(display.x)
  val defaultWidth=(display.x*.2625f).toInt().coerceIn(minWidth,display.x)
  val savedWidth=panelSizePrefs.getInt("width",defaultWidth).coerceIn(minWidth,display.x)
  val savedHeight=panelSizePrefs.getInt("height",-1)
  val minHeight=dp(180).coerceAtMost(display.y)
  val maxHeight=(display.y-dp(24)).coerceAtLeast(minHeight)
  val panelHeight=if(savedHeight>0)savedHeight.coerceIn(minHeight,maxHeight)
   else WindowManager.LayoutParams.WRAP_CONTENT
  if(panelHeight>0)scroll.layoutParams=LinearLayout.LayoutParams(-1,0,1f)
  wm.addView(shell,params(savedWidth,panelHeight,Gravity.TOP or Gravity.END))'''
    p=once(p,old,new,"Babybot main panel geometry")
assert 'resizeGrip({controller},scroll)' in p
assert 'panelSizePrefs.edit().putInt("width",p.width).putInt("height",p.height)' in p
assert 'settingsFold' not in p

# Regression: expanding Mercenaries may increase WRAP_CONTENT height enough
# to push the bottom-right resize grip off-screen. Keep the fixed footer visible
# while the options scroll, respecting explicit user-resized height.
p=once(p,
   ' private val panelSizePrefs=service.getSharedPreferences("styxy_floating_size",Context.MODE_PRIVATE)',
   ' private val panelSizePrefs=service.getSharedPreferences("styxy_floating_size",Context.MODE_PRIVATE)\n'
   ' private var mercenaryResizeScroll:ScrollView?=null',
   "store Mercenary options scroll container")
p=once(p,' fun open(){',""" private fun keepMercenaryResizeVisible(expanded:Boolean) {
  val target=controller?:return
  val params=target.layoutParams as? WindowManager.LayoutParams?:return
  val scroll=mercenaryResizeScroll?:return
  val bounds=screen()
  val minHeight=dp(180).coerceAtMost(bounds.y)
  val maxHeight=(bounds.y-dp(24)).coerceAtLeast(minHeight)
  // Do not override a height the user explicitly saved with the resize grip.
  val savedHeight=panelSizePrefs.getInt("height",-1)
  val chosenHeight=when {
   savedHeight>0 -> savedHeight.coerceIn(minHeight,maxHeight)
   expanded -> (bounds.y*.70f).toInt().coerceIn(minHeight,maxHeight)
   else -> WindowManager.LayoutParams.WRAP_CONTENT
  }
  params.height=chosenHeight
  scroll.layoutParams=if(chosenHeight>0)
   LinearLayout.LayoutParams(-1,0,1f)
   else LinearLayout.LayoutParams(-1,-2)
  // Expanded Mercenary controls must not push the persistent resize grip
  // below the display, even when the panel was previously dragged low.
  val visibleHeight=if(chosenHeight>0)chosenHeight else target.height
  params.y=params.y.coerceIn(0,(bounds.y-visibleHeight-dp(8)).coerceAtLeast(0))
  try{wm.updateViewLayout(target,params)}catch(_:Exception){}
 }
""" + ' fun open(){',
   "keep resize footer reachable when Mercenaries expands")
# Attach after the actual Mercenary click handler, which earlier UI patches may
# have rearranged, without replacing its existing behavior.
merc_button='  val mercToggle=Button(service).apply{'
assert p.count(merc_button)==1, "Expected one Mercenary tab"
button_start=p.index(merc_button)
button_end=p.index('  BetaChrome.button(mercToggle',button_start)
listener=p.index('setOnClickListener{',button_start,button_end)
brace=p.index('{',listener)
depth=0
closing=None
for index in range(brace,button_end):
    if p[index]=='{':
        depth+=1
    elif p[index]=='}':
        depth-=1
        if depth==0:
            closing=index
            break
assert closing is not None, "Mercenary click handler did not close"
line_start=p.rfind('\n',0,closing)+1
p=(p[:line_start]
   +'     keepMercenaryResizeVisible(mercFold.visibility==View.VISIBLE)\n'
   +p[line_start:])

p=once(p,'  controller=shell',
   '  mercenaryResizeScroll=scroll\n'
   '  controller=shell',
   "bind options scroll after assembling the panel")
# Other UI patches may already have replaced the ScrollView measure cap
# and draggable-header coordinate math. Avoid overwriting those implementations;
# the bounded panel and persistent footer fix works independently.
legacy_measure=('     super.onMeasure(widthMeasureSpec,\n'
 '      View.MeasureSpec.makeMeasureSpec(cap,View.MeasureSpec.AT_MOST))')
if p.count(legacy_measure)==1:
    p=p.replace(legacy_measure,
     '     super.onMeasure(widthMeasureSpec,\n'
     '      if(View.MeasureSpec.getMode(heightMeasureSpec)==View.MeasureSpec.EXACTLY)\n'
     '       heightMeasureSpec else View.MeasureSpec.makeMeasureSpec(cap,View.MeasureSpec.AT_MOST))',1)
legacy_move='       p.y=(py+(event.rawY-sy).toInt()).coerceIn(0,(size.y-dp(80)).coerceAtLeast(0))'
if p.count(legacy_move)==1:
    p=p.replace(legacy_move,
     '       p.y=(py+(event.rawY-sy).toInt()).coerceIn(0,(size.y-target.height).coerceAtLeast(0))',1)

for required in ('keepMercenaryResizeVisible(mercFold.visibility==View.VISIBLE)',
                 'mercenaryResizeScroll=scroll',
                 'contentDescription="Drag bottom-right corner to resize STYXY floating controls"',
                 'mercenaryResizeScroll=scroll'):
    assert required in p, "Missing Mercenary resize regression guard: "+required

panel.write_text(p,encoding="utf-8")

r=raid.read_text(encoding="utf-8")
# Only install Raid selector when OWNER has not already installed it.
if 'val raidPresetToggle = Button(service).apply {' not in r:
    r=once(r,'  root.addView(concurrentRow)',
       '  root.addView(concurrentRow)\n'+owner_template('preset_options').rstrip(),
       "Raid-only preset settings")

r=once(r,' private var panel: View? = null',
''' private var panel: View? = null
 private val windowPrefs=service.getSharedPreferences("styxy_raiding_window",android.content.Context.MODE_PRIVATE)''',
"separate Raid window size and location")

methods=''' /** Movable Raid header; positions saved independently from Mercenaries. */
 private fun raidMoveGrip():TextView {
  val grip=TextView(service).apply{
   text="↕";textSize=22f;gravity=Gravity.CENTER
   setTextColor(Color.WHITE)
   contentDescription="Drag to move Raid floating window"
  }
  grip.setOnTouchListener(object:View.OnTouchListener{
   var startX=0f;var startY=0f;var baseX=0;var baseY=0
   override fun onTouch(v:View,e:MotionEvent):Boolean{
    val target=panel?:return true
    val p=target.layoutParams as? WindowManager.LayoutParams?:return true
    when(e.actionMasked){
     MotionEvent.ACTION_DOWN->{
      startX=e.rawX;startY=e.rawY;baseX=p.x;baseY=p.y
      return true
     }
     MotionEvent.ACTION_MOVE->{
      val bounds=size()
      p.x=(baseX+(e.rawX-startX).toInt()).coerceIn(0,(bounds.x-target.width).coerceAtLeast(0))
      p.y=(baseY+(e.rawY-startY).toInt()).coerceIn(0,(bounds.y-target.height).coerceAtLeast(0))
      try{wm.updateViewLayout(target,p)}catch(_:Exception){}
      return true
     }
     MotionEvent.ACTION_UP->{
      windowPrefs.edit().putInt("x",p.x).putInt("y",p.y).apply()
      return true
     }
     else->return true
    }
   }
  })
  return grip
 }
 /** Same bottom-right drag-to-resize interaction used in OWNER Mercenaries. */
 private fun raidResizeGrip():TextView{
  val grip=TextView(service).apply{
   text="◢";textSize=22f;gravity=Gravity.CENTER
   setTextColor(Color.WHITE)
   setBackgroundColor(Color.rgb(47,58,71))
   contentDescription="Drag bottom-right corner to resize Raid floating window"
  }
  grip.setOnTouchListener(object:View.OnTouchListener{
   var sx=0f;var sy=0f;var oldW=0;var oldH=0
   override fun onTouch(v:View,e:MotionEvent):Boolean{
    val target=panel?:return true
    val p=target.layoutParams as? WindowManager.LayoutParams?:return true
    when(e.actionMasked){
     MotionEvent.ACTION_DOWN->{
      sx=e.rawX;sy=e.rawY
      oldW=if(p.width>0)p.width else target.width
      oldH=if(p.height>0)p.height else target.height
      return true
     }
     MotionEvent.ACTION_MOVE->{
      val bounds=size()
      val minWidth=dp(210).coerceAtMost(bounds.x)
      val minHeight=dp(200).coerceAtMost(bounds.y)
      val maxHeight=(bounds.y-dp(24)).coerceAtLeast(minHeight)
      p.width=(oldW+(e.rawX-sx).toInt()).coerceIn(minWidth,bounds.x)
      p.height=(oldH+(e.rawY-sy).toInt()).coerceIn(minHeight,maxHeight)
      p.x=p.x.coerceIn(0,(bounds.x-p.width).coerceAtLeast(0))
      p.y=p.y.coerceIn(0,(bounds.y-p.height).coerceAtLeast(0))
      try{wm.updateViewLayout(target,p)}catch(_:Exception){}
      return true
     }
     MotionEvent.ACTION_UP->{
      windowPrefs.edit().putInt("width",p.width).putInt("height",p.height)
       .putInt("x",p.x).putInt("y",p.y).apply()
      return true
     }
     else->return true
    }
   }
  })
  return grip
 }
'''
r=once(r,' fun open(preserveSession: Boolean = false) {',
   methods+' fun open(preserveSession: Boolean = false) {',
   "Raid resize and move event handlers")
r=once(r,'  root.addView(header)',
   '''  header.addView(raidMoveGrip(),LinearLayout.LayoutParams(dp(36),dp(42)))
  root.addView(header)''',"Raid draggable header")
old='''  val panelScroll=ScrollView(service).apply {
   isFillViewport=false
   addView(root)
  }
  panel=panelScroll
  val maxHeight = -2
  wm.addView(panelScroll,params(panelWidth(),maxHeight).apply {
   flags = flags and WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE.inv()
   softInputMode = WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE
  })'''
new='''  val panelScroll=ScrollView(service).apply {
   isFillViewport=false
   addView(root)
  }
  val footer=LinearLayout(service).apply {
   orientation=LinearLayout.HORIZONTAL
   gravity=Gravity.END or Gravity.CENTER_VERTICAL
   addView(TextView(service).apply {
    text="Resize ↘";textSize=10f;setTextColor(BetaChrome.STEEL)
   })
   addView(raidResizeGrip(),LinearLayout.LayoutParams(dp(35),dp(30)))
  }
  val shell=LinearLayout(service).apply {
   orientation=LinearLayout.VERTICAL
   background=BetaChrome.panel(service,true)
   addView(panelScroll,LinearLayout.LayoutParams(-1,0,1f))
   addView(footer,LinearLayout.LayoutParams(-1,dp(31)))
  }
  panel=shell
  val bounds=size()
  val minWidth=dp(210).coerceAtMost(bounds.x)
  val minHeight=dp(200).coerceAtMost(bounds.y)
  val maxHeight=(bounds.y-dp(24)).coerceAtLeast(minHeight)
  val defaultHeight=(bounds.y*.56f).toInt().coerceIn(minHeight,maxHeight)
  val panelW=windowPrefs.getInt("width",panelWidth()).coerceIn(minWidth,bounds.x)
  val panelH=windowPrefs.getInt("height",defaultHeight).coerceIn(minHeight,maxHeight)
  val config=params(panelW,panelH).apply {
   x=windowPrefs.getInt("x",(bounds.x-panelW-dp(8)).coerceAtLeast(0))
    .coerceIn(0,(bounds.x-panelW).coerceAtLeast(0))
   y=windowPrefs.getInt("y",dp(65))
    .coerceIn(0,(bounds.y-panelH).coerceAtLeast(0))
   flags=flags and WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE.inv()
   softInputMode=WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE
  }
  wm.addView(shell,config)'''
r=once(r,old,new,"Raid resize shell with scrollable controls")
assert 'raidResizeGrip()' in r and 'raidMoveGrip()' in r
assert r.count('val raidPresetToggle = Button(service).apply {')==1
assert 'windowPrefs.edit().putInt("width",p.width).putInt("height",p.height)' in r
raid.write_text(r,encoding="utf-8")
print("Mercenary and Raid UI parity: draggable/resizable saved windows, Raid settings nested in Raids, no top-level Raid selector.")
