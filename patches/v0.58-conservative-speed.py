"""Optional Conservative pace in both existing speed menus.
Old Fast (2) and Turbo (3) settings and delays remain unchanged.
Conservative uses verified Slow (0) timing; rests are separately opt-in.
"""
from pathlib import Path
import sys
service,panel=map(Path,sys.argv[1:3])
s=service.read_text(encoding="utf-8");p=panel.read_text(encoding="utf-8")
def one(src,old,new,label):
 n=src.count(old)
 if n!=1:raise AssertionError(label+" anchor: "+str(n))
 return src.replace(old,new)

s=one(s,' private var streetSpeed=2',
        ' private var streetSpeed=2\n private var streetConservative=false\n private var mercConservative=false',
        'speed flags')
s=one(s,
 '  taughtSpeed=runPrefs.getInt("speed_mode",1).coerceIn(0,3)',
 '''  val selectedMercSpeed=runPrefs.getInt("speed_mode",1).coerceIn(0,4)
  mercConservative=(selectedMercSpeed==4)
  taughtSpeed=if(mercConservative)0 else selectedMercSpeed''',
 'Mercenary read')
s=one(s,
 '''  streetSpeed=getSharedPreferences("styxy_street_speed",Context.MODE_PRIVATE)
   .getInt("speed_mode",2).coerceIn(0,3)''',
 '''  val selectedStreetSpeed=getSharedPreferences("styxy_street_speed",Context.MODE_PRIVATE)
   .getInt("speed_mode",2).coerceIn(0,4)
  streetConservative=(selectedStreetSpeed==4)
  streetSpeed=if(streetConservative)0 else selectedStreetSpeed''',
 'Street read')
s=one(s,
 '   " | Speed "+speedNames[taughtSpeed]+',
 '   " | Speed "+(if(mercConservative)"Conservative" else speedNames[taughtSpeed])+',
 'display mode')
p=one(p,
 '  val selectedSpeed=speedPrefs.getInt("speed_mode",1).coerceIn(0,3)',
 '  val selectedSpeed=speedPrefs.getInt("speed_mode",1).coerceIn(0,4)',
 'UI Mercenary speed')
p=one(p,
 '''  refreshSpeedButtons(selectedSpeed)
  val roundsLabel''',
 '''  val conservativeSpeed=Button(service).apply{
   text="Conservative · careful checks"
   textSize=11f
   isAllCaps=false
   setOnClickListener{
    speedPrefs.edit().putInt("speed_mode",4).apply()
    refreshSpeedButtons(4)
    statusView?.text="Conservative selected for next START."
   }
  }
  BetaChrome.button(conservativeSpeed,BetaChrome.Role.SECONDARY,true)
  speedButtons.add(conservativeSpeed)
  mercFold.addView(conservativeSpeed)
  refreshSpeedButtons(selectedSpeed)
  val roundsLabel''',
 'Mercenary UI button')
p=one(p,
 '''  swFold.addView(swSpeeds)
  BetaChrome.selected(swSpeedButtons,swPrefs.getInt("speed_mode",2).coerceIn(0,3))''',
 '''  swFold.addView(swSpeeds)
  val safeStreetSpeed=Button(service).apply{
   text="Conservative · careful checks"
   textSize=11f
   isAllCaps=false
   setOnClickListener{
    swPrefs.edit().putInt("speed_mode",4).apply()
    BetaChrome.selected(swSpeedButtons,4)
    streetStatusView?.text="Street War Conservative applies next START."
   }
  }
  BetaChrome.button(safeStreetSpeed,BetaChrome.Role.SECONDARY,true)
  swSpeedButtons.add(safeStreetSpeed)
  swFold.addView(safeStreetSpeed)
  BetaChrome.selected(swSpeedButtons,swPrefs.getInt("speed_mode",2).coerceIn(0,4))''',
 'Street War UI button')
assert "mercConservative" in s and "streetConservative" in s
assert "Conservative · careful checks" in p
service.write_text(s,encoding="utf-8")
panel.write_text(p,encoding="utf-8")
print("v0.58: Conservative added; Fast/Turbo unchanged")
