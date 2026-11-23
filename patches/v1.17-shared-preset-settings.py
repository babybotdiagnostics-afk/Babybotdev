"""Move Mercenary preset selection into a shared Settings menu and add Raiding preset.
Apply after the existing Raiding integration. No other automation mode is modified.
"""
from pathlib import Path
import sys
root=Path(sys.argv[1])/"app/src/main/java/com/styxy/bot"
panel=root/"TeachPanel.kt"
raid=root/"RaidMode.kt"
p=panel.read_text()
r=raid.read_text()
def once(s,old,new,label):
    assert s.count(old)==1, f"{label}: found {s.count(old)} anchors"
    return s.replace(old,new,1)

# Move the existing selector (and its original styxy_settings preference) rather
# than creating a competing Mercenary preference.
start=p.index('  // STYXY reads this same setting in armTaught()')
end=p.index('  mercFold.addView(BetaChrome.separator(service)',start)
old=p[start:end]
moved=old.replace('mercFold.addView(', 'settingsFold.addView(')
# Both selectors use the same shared settings store, but independent keys.
raidSelector='''  val raidPresetButtons=mutableListOf<Button>()
  fun refreshRaidPresetButtons(n:Int){
   BetaChrome.selected(raidPresetButtons,n-1)
  }
  settingsFold.addView(BetaChrome.caption(service,"Raiding march preset · 1–10"))
  for(rowIndex in 0..1){
   val line=LinearLayout(service).apply{orientation=LinearLayout.HORIZONTAL}
   for(column in 0..4){
    val n=rowIndex*5+column+1
    val b=Button(service).apply{
     text=n.toString();textSize=11f
     contentDescription="Raiding march preset "+n
     setOnClickListener{
      presetPrefs.edit().putInt("raid_troop_preset",n).apply()
      refreshRaidPresetButtons(n)
      statusView?.text="Raiding will use march preset "+n+"."
     }
    }
    raidPresetButtons.add(b)
    line.addView(b,LinearLayout.LayoutParams(0,-2,1f))
   }
   settingsFold.addView(line)
  }
  refreshRaidPresetButtons(presetPrefs.getInt("raid_troop_preset",6).coerceIn(1,10))
'''
p=p[:start]+p[end:]
anchor='  root.addView(mercToggle);root.addView(mercFold)'
assert p.count(anchor)==1
settings='''  // Shared top-level settings, independent of Mercenary/Street War folds.
  val settingsFold=LinearLayout(service).apply{
   orientation=LinearLayout.VERTICAL;visibility=View.GONE
  }
  val settingsToggle=Button(service).apply{
   text="⚙ SETTINGS";isAllCaps=false
   setOnClickListener{
    val show=settingsFold.visibility!=View.VISIBLE
    settingsFold.visibility=if(show)View.VISIBLE else View.GONE
    text=if(show)"⚙ SETTINGS ▴" else "⚙ SETTINGS"
   }
  }
  BetaChrome.button(settingsToggle,BetaChrome.Role.SECONDARY,true)
  root.addView(settingsToggle)
  root.addView(settingsFold)
'''
p=once(p,anchor,anchor+"\n"+settings,"settings menu")
# Place the existing Mercenary selector plus the new Raiding selector inside settings.
anchor='  refreshRoundButtons(speedPrefs.getInt("round_count",1))'
p=once(p,anchor,anchor+"\n"+moved+raidSelector,"preset settings")
panel.write_text(p)

# Snapshot the Raiding preference at START, so editing settings mid-raid cannot
# switch troops during a live sequence.
r=once(r,' private var sessionOptical = true',
''' private var sessionOptical = true
 private var presetSelectedThisRaid=false
 private var presetConfirmationFrames=0''',"raid state")
# Find the exact start() initialization before applying.
anchor='  if (step == 6 && !checkedFinalMap && launchBaselineCount != null) {'
assert r.count(anchor)==1
# We add the selection after the existing 'already launched' map check.
# Only the optical route is changed. A missing preset row must not cause a blind tap.
anchor='  if (sessionOptical) { executeOptical(g,step,attempt,null); return }'
assert r.count(anchor)==1
r=r.replace(anchor,'''  if(sessionOptical && step==6 && !presetSelectedThisRaid){
   selectRaidPreset(g,attempt)
   return
  }
'''+anchor,1)
# Initialize selection for each new raid, not once per session.
anchor='    execute(g, 0, 0, 0)'
r=once(r,anchor,'''    presetSelectedThisRaid=false
    presetConfirmationFrames=0
    execute(g, 0, 0, 0)''',"reset preset")
# Selection routine verifies actual numbered preset coordinates on the live
# formation screen twice before tapping. It never uses saved coordinates.
anchor=' private fun gestureAt(nx:Float,ny:Float,done:(Boolean)->Unit) {'
selector=''' private fun selectRaidPreset(g:Int,attempt:Int){
  if(!running || generation!=g)return
  val wanted=service.getSharedPreferences("styxy_settings",
   android.content.Context.MODE_PRIVATE).getInt("raid_troop_preset",6).coerceIn(1,10)
  readScreen {frame->
   if(!running || generation!=g){frame?.recycle();return@readScreen}
   if(frame==null){
    if(attempt>=35)failClosed("Raiding preset: no screenshot; no raid sent.")
    else handler.postDelayed({selectRaidPreset(g,attempt+1)},130L)
    return@readScreen
   }
   val target=try{GamePresetRow.target(frame,wanted,raidLayout=true)}catch(_:Exception){null}
   val selected=try{GamePresetRow.selected(frame,wanted,raidLayout=true)}catch(_:Exception){false}
   val x=target?.x?.div(frame.width)
   val y=target?.y?.div(frame.height)
   frame.recycle()
   if(selected){
    presetSelectedThisRaid=true
    note("Raiding preset $wanted already selected.")
    handler.post{execute(g,6,0,0,true)}
    return@readScreen
   }
   if(x==null || y==null || x !in .01f.. .99f || y !in .01f.. .99f){
    presetConfirmationFrames=0
    if(attempt>=35)failClosed("March preset $wanted not visible; refusing to send wrong troops.")
    else handler.postDelayed({selectRaidPreset(g,attempt+1)},140L)
    return@readScreen
   }
   presetConfirmationFrames++
   if(presetConfirmationFrames<2){
    handler.postDelayed({selectRaidPreset(g,attempt+1)},100L)
    return@readScreen
   }
   verifiedThisFrame()
   gestureAt(x,y){ok->
    if(!running || generation!=g)return@gestureAt
    if(!ok){failClosed("March preset $wanted tap cancelled.");return@gestureAt}
    presetSelectedThisRaid=true
    note("Tapped Raiding march preset $wanted.")
    handler.postDelayed({execute(g,6,0,0,true)},180L)
   }
  }
 }

'''
r=once(r,anchor,selector+anchor,"raid selector")
# Preserve the Raid source's current timing values; this patch only wires shared presets.
raid.write_text(r)
print("Shared Settings menu and separate Mercenary/Raiding presets installed.")
