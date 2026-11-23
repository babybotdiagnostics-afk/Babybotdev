"""v0.93: Quarter speed-dependent idle waits in all modes, unify launcher, remove rests.
Physical gesture dwell, Android screenshot throttle, confirmation and purchase checks,
march-slot waits, troop presets and stop controls are deliberately preserved.
"""
from pathlib import Path
import sys
sp,up,ap=map(Path,sys.argv[1:4])
s=sp.read_text(encoding="utf-8")
p=up.read_text(encoding="utf-8")
a=ap.read_text(encoding="utf-8")
def one(t,x,y,label):
 n=t.count(x)
 assert n==1, f"v0.93 {label}: expected 1 anchor, got {n}"
 return t.replace(x,y,1)
# Wrap the existing speed functions rather than matching their internals.
# This makes all selectable pace settings use 25% of their prior delays.
# The screenshot/gesture/march safety code is not altered.
s=one(s," private fun mercPace(delayMs:Long):Long =",
      """ private fun mercPace(delayMs:Long):Long =
  (legacyMercPace(delayMs)/4L).coerceAtLeast(3L)
 private fun legacyMercPace(delayMs:Long):Long =""",
      "4x Mercenary speed function")
s=one(s," private fun streetExtraPace(delayMs:Long):Long=",
      """ private fun streetExtraPace(delayMs:Long):Long=
  (legacyStreetExtraPace(delayMs)/4L).coerceAtLeast(5L)
 private fun legacyStreetExtraPace(delayMs:Long):Long=""",
      "4x Street War speed function")
removals=[
(""" private var streetRestSeconds=0
 private var streetRestUntil=0L
 private var streetLastRestCount=0
""","street rest fields"),
(""" private var mercRestSeconds=0
 private var mercRestUntil=0L
""","merc rest fields"),
("""  streetRestSeconds=getSharedPreferences("styxy_session",Context.MODE_PRIVATE)
   .getInt("street_rest_seconds",0).coerceIn(0,120)
  streetRestUntil=0L
  streetLastRestCount=0
""","street rest setup"),
("""  mercRestSeconds=getSharedPreferences("styxy_session",Context.MODE_PRIVATE)
   .getInt("merc_rest_seconds",0).coerceIn(0,120)
  mercRestUntil=0L
""","merc rest setup"),
("""  if(mercRestSeconds>0 && completedRounds<requestedRounds &&
     completedRounds%50==0)
   mercRestUntil=SystemClock.elapsedRealtime()+mercRestSeconds*1000L
""","merc rest schedule"),
("""  if(mercRestUntil>now){
   val remaining=mercRestUntil-now
   report("Optional rest: "+MercenaryCooldown.remaining(remaining)+
    ". "+completedRounds+"/"+requestedRounds+
    " completed. STOP available; speed unchanged after rest.")
   handler.postDelayed({taughtStep(current)},remaining.coerceIn(1000L,10000L))
   return
  }
  if(mercRestUntil>0L){
   mercRestUntil=0L
   stageStartedAt=now
  }
""","merc rest pause"),
("""  val nowForRest=SystemClock.elapsedRealtime()
  if(streetRestSeconds>0 && streetActions>0 &&
     streetActions%20==0 && streetLastRestCount!=streetActions){
   streetLastRestCount=streetActions
   streetRestUntil=nowForRest+streetRestSeconds*1000L
  }
  if(streetRestUntil>nowForRest){
   val remaining=streetRestUntil-nowForRest
   streetStatus("Optional Street War rest: "+
    MercenaryCooldown.remaining(remaining)+
    ". STOP anytime. Normal speed resumes afterward.")
   handler.postDelayed({streetWarTick(serial)},remaining.coerceIn(1000L,10000L))
   return
  }
  streetRestUntil=0L
""","street rest pause")]
for part,label in removals:s=one(s,part,"",label)
start='  val sessionPrefs=service.getSharedPreferences("styxy_session",Context.MODE_PRIVATE)\n'
end='  addRestSelector(mercFold,"merc_rest_seconds","50 Mercenary attacks")\n'
assert p.count(start)==1 and p.count(end)==1,"rest UI not found"
left=p.index(start);right=p.index(end)
assert 0<right-left<2000,"Unexpected rest UI length"
p=p[:left]+p[right+len(end):]
p=one(p,'   addRestSelector(swFold,"street_rest_seconds","20 Street War actions")\n',"","street rest UI")
a=one(a,"""  val streetWarsButton=Button(this).apply{
   text="STREET WARS  ·  OPEN CONTROLS"
   isAllCaps=false
   setOnClickListener{
    sendBroadcast(Intent(OneAttackService.SHOW_STREET_WARS).setPackage(packageName))
   }
  }
  BetaChrome.button(streetWarsButton,BetaChrome.Role.PRIMARY)
  root.addView(streetWarsButton)
""","","duplicate main controller launch button")
assert a.count("root.addView(teachPanelButton)")==1
for x in ("mercRestSeconds","mercRestUntil","streetRestSeconds","streetRestUntil","streetLastRestCount"): assert x not in s,x
assert "addRestSelector" not in p and "streetWarsButton" not in a
assert "learnedScreenshotMinMs" in s and "mercPace" in s and "streetExtraPace" in s
for f,v in ((sp,s),(up,p),(ap,a)): f.write_text(v,encoding="utf-8")
print("v0.93: quarter speed-dependent waits in all modes; single entry point; optional rest removed")
