"""v0.57 session safety without reducing normal Mercenary or Street Wars pace.

Live OCR warning checks only on unrecognized screens (Mercenary) or an
already-OCR-scanned Street Wars screen. Halt on same repeated touch on a stuck
screen. Optional rest setting is OFF by default. Do not alter speed formulas.
"""
from pathlib import Path
import sys
service,panel=map(Path,sys.argv[1:3])
s=service.read_text(encoding="utf-8")
p=panel.read_text(encoding="utf-8")
def once(t,old,new,why):
 n=t.count(old)
 if n!=1:raise AssertionError(f"v0.57 {why}: expected 1 anchor, found {n}")
 return t.replace(old,new)

s=once(s,
 ' private var streetWantedPending=false',
 ''' private var streetWantedPending=false
 private var streetRestSeconds=0
 private var streetRestUntil=0L
 private var streetLastRestCount=0
 private var streetLastActionKey=""
 private var streetConsecutiveSameAction=0
 private var mercRestSeconds=0
 private var mercRestUntil=0L
 private var mercUnreadyFrames=0''',
 'guard fields')

s=once(s,
 '''  streetWantedPending=false
  // Old pins must stay excluded''',
 '''  streetWantedPending=false
  streetRestSeconds=getSharedPreferences("styxy_session",Context.MODE_PRIVATE)
   .getInt("street_rest_seconds",0).coerceIn(0,120)
  streetRestUntil=0L
  streetLastRestCount=0
  streetLastActionKey=""
  streetConsecutiveSameAction=0
  // Old pins must stay excluded''',
 'fresh Street War run')

s=once(s,
 '''  completedRounds=0
  mercCooldownUntil=0L''',
 '''  completedRounds=0
  mercRestSeconds=getSharedPreferences("styxy_session",Context.MODE_PRIVATE)
   .getInt("merc_rest_seconds",0).coerceIn(0,120)
  mercRestUntil=0L
  mercUnreadyFrames=0
  mercCooldownUntil=0L''',
 'new merc run')

s=once(s,
 '''  completedRounds++
  if(visualBootstrapRound){''',
 '''  completedRounds++
  if(mercRestSeconds>0 && completedRounds<requestedRounds &&
     completedRounds%50==0)
   mercRestUntil=SystemClock.elapsedRealtime()+mercRestSeconds*1000L
  if(visualBootstrapRound){''',
 'optional Merc break')

s=once(s,
 '''  slotWaiting=false
  prePresetSignature=null
  presetGestureDeliveredAt=0L
  stageStartedAt=SystemClock.elapsedRealtime()
  report("Round "+completedRounds''',
 '''  slotWaiting=false
  prePresetSignature=null
  mercUnreadyFrames=0
  presetGestureDeliveredAt=0L
  stageStartedAt=SystemClock.elapsedRealtime()
  report("Round "+completedRounds''',
 'reset readiness on round')

s=once(s,
 '''  val now=SystemClock.elapsedRealtime()
  if(now>deadline){
   abortTaught("Session time limit reached. No more taps.");return
  }
  if(stage==1 && mercCooldownUntil>now){''',
 '''  val now=SystemClock.elapsedRealtime()
  if(now>deadline){
   abortTaught("Session time limit reached. No more taps.");return
  }
  if(mercRestUntil>now){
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
  if(stage==1 && mercCooldownUntil>now){''',
 'skip requested rest without triggering timeout')

s=once(s,
 '''       val result=MercenaryCooldown.inspect(ocr.text,completedRounds)
       when{''',
 '''       val warning=GameGuard.warning(ocr.text)
       if(warning!=null){
        abortTaught("Mercenary screen needs your attention: "+warning+
         ". No further touches.")
        return@addOnSuccessListener
       }
       val result=MercenaryCooldown.inspect(ocr.text,completedRounds)
       when{''',
 'Merc cooldown danger first')

# Unexpected screens: inspect text only when the existing visual readiness
# gate fails multiple times. Successful normal path never performs extra OCR.
helper=r'''
 private fun inspectMercUnknown(frame:Bitmap,current:Int){
  try{
   streetReader.process(InputImage.fromBitmap(frame,0))
    .addOnSuccessListener{recognized->
     try{
      if(enabled&&taughtRun&&current==token){
       val warning=GameGuard.warning(recognized.text)
       if(warning!=null){
        abortTaught("Mercenary stopped on unexpected "+warning+
         ". Please inspect game before restarting.")
       }else{
        if(mercUnreadyFrames>=12 &&
           SystemClock.elapsedRealtime()-stageStartedAt>=5500L){
         abortTaught("Unfamiliar Mercenary screen did not advance after "+
          mercUnreadyFrames+" checks. Stopped without guessing a tap.")
        }else handler.postDelayed({taughtStep(current)},mercPace(250L))
       }
      }
     }finally{frame.recycle()}
    }
    .addOnFailureListener{
     frame.recycle()
     if(enabled&&taughtRun&&current==token)
      handler.postDelayed({taughtStep(current)},mercPace(350L))
    }
  }catch(_:Exception){
   frame.recycle()
   if(enabled&&taughtRun&&current==token)
    handler.postDelayed({taughtStep(current)},mercPace(350L))
  }
 }
'''
s=once(s," private fun inspectMercCooldown(frame:Bitmap,current:Int){",
 helper+"\n private fun inspectMercCooldown(frame:Bitmap,current:Int){",
 'Merc unknown handler')

s=once(s,
 '''      if(!verdict.ready){
       frame.recycle()
       stableVisualHits=0
       report("Optical mode step "+(stage+1)+"/5: "+verdict.reason)''',
 '''      if(!verdict.ready){
       mercUnreadyFrames++
       stableVisualHits=0
       if(stage!=1 && mercUnreadyFrames>=3 &&
          mercUnreadyFrames%3==0){
        inspectMercUnknown(frame,current)
        return@screenshotFrame
       }
       frame.recycle()
       report("Optical mode step "+(stage+1)+"/5: "+verdict.reason)''',
 'optical unexpected screen')

s=once(s,
 '''      }else{
       if(stage==3)prePresetSignature=StepScreenVerifier.troopSignature(frame)
       locateTaughtTarget(frame,current,stage,mapReady,requiredHits)''',
 '''      }else{
       mercUnreadyFrames=0
       if(stage==3)prePresetSignature=StepScreenVerifier.troopSignature(frame)
       locateTaughtTarget(frame,current,stage,mapReady,requiredHits)''',
 'optical progress')

s=once(s,
 '''     if(stage==1 && !verdict.ready){
      stableVisualHits=0
      inspectMercCooldown(frame,current)
      return@screenshotFrame
     }
     stableVisualHits=if(verdict.ready)stableVisualHits+1 else 0''',
 '''     if(stage==1 && !verdict.ready){
      stableVisualHits=0
      inspectMercCooldown(frame,current)
      return@screenshotFrame
     }
     mercUnreadyFrames=if(verdict.ready)0 else mercUnreadyFrames+1
     if(!verdict.ready && stage!=1 && mercUnreadyFrames>=3 &&
        mercUnreadyFrames%3==0){
      stableVisualHits=0
      inspectMercUnknown(frame,current)
      return@screenshotFrame
     }
     stableVisualHits=if(verdict.ready)stableVisualHits+1 else 0''',
 'saved positions unexpected screen')

s=once(s,
 ''' private fun streetWarTick(serial:Int){
  if(!streetEnabled||streetPaused||serial!=streetSerial)return
  if(streetActions>=80){''',
 ''' private fun streetWarTick(serial:Int){
  if(!streetEnabled||streetPaused||serial!=streetSerial)return
  val nowForRest=SystemClock.elapsedRealtime()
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
  if(streetActions>=80){''',
 'optional Street War rest off by default')

# Street War OCR is already performed on unfamiliar/non-radar views;
# screen-specific warning never triggers another screenshot.
s=once(s,
 '''         val reward=streetVision.rewardDecision(ocr,frame.width,frame.height)''',
 '''         val warning=GameGuard.warning(ocr.text)
         if(warning!=null){
          pauseStreetWars()
          streetStatus("Street War stopped: "+warning+
           ". Please review the game screen.")
          return@addOnSuccessListener
         }
         val reward=streetVision.rewardDecision(ocr,frame.width,frame.height)''',
 'Street War danger gate')

s=once(s,
 ''' private fun streetTap(r:Rect,kind:VisionEngine.Kind,serial:Int,w:Int,h:Int){
  if(r.width()<4||r.height()<4){''',
 ''' private fun streetTap(r:Rect,kind:VisionEngine.Kind,serial:Int,w:Int,h:Int){
  val actionKey=kind.name+":"+(r.centerX()*24/w)+":"+(r.centerY()*24/h)
  if(actionKey==streetLastActionKey && streetConsecutiveSameAction>=2){
   pauseStreetWars()
   streetStatus("Game did not advance after two identical "+kind.name+
    " touches. Paused instead of repeating this action.")
   return
  }
  if(r.width()<4||r.height()<4){''',
 'no repeated stuck taps')

s=once(s,
 '''     streetActions++
     streetLastTap=SystemClock.elapsedRealtime()''',
 '''     streetActions++
     if(actionKey==streetLastActionKey)streetConsecutiveSameAction++
     else{streetLastActionKey=actionKey;streetConsecutiveSameAction=1}
     streetLastTap=SystemClock.elapsedRealtime()''',
 'only count confirmed touches')

# Add small optional controls in the existing accordion folds. No new
# panels, no changed speed settings, no rest unless user opts in.
ui=r'''
  val sessionPrefs=service.getSharedPreferences("styxy_session",Context.MODE_PRIVATE)
  fun addRestSelector(parent:LinearLayout,key:String,unit:String){
   parent.addView(BetaChrome.caption(service,
    "Optional rest · off by default (normal speed unchanged)"))
   val seconds=listOf(0,30,60,120)
   val items=listOf("Off","30 sec","60 sec","120 sec")
   val rest=Spinner(service)
   rest.adapter=ArrayAdapter(service,
    android.R.layout.simple_spinner_dropdown_item,items)
   rest.setSelection(seconds.indexOf(sessionPrefs.getInt(key,0)
    .coerceIn(0,120)).coerceAtLeast(0))
   rest.onItemSelectedListener=object:android.widget.AdapterView.OnItemSelectedListener{
    override fun onNothingSelected(parent:android.widget.AdapterView<*>?){}
    override fun onItemSelected(parent:android.widget.AdapterView<*>?,
     view:View?,position:Int,id:Long){
     sessionPrefs.edit().putInt(key,seconds[position]).apply()
    }
   }
   parent.addView(rest)
   parent.addView(BetaChrome.caption(service,
    "If enabled, rest after every "+unit+". No rest by default."))
  }
'''
p=once(p,
 '  refreshRoundButtons(speedPrefs.getInt("round_count",1))',
 '  refreshRoundButtons(speedPrefs.getInt("round_count",1))\n'+ui+
 '  addRestSelector(mercFold,"merc_rest_seconds","50 Mercenary attacks")',
 'merc rest selector')
p=once(p,
 '   EnergyPurchaseControls.add(service,swFold,"styxy_street_energy")',
 '   addRestSelector(swFold,"street_rest_seconds","20 Street War actions")\n'
 '   EnergyPurchaseControls.add(service,swFold,"styxy_street_energy")',
 'street rest selector')

for path,body in ((service,s),(panel,p)):
 path.write_text(body,encoding="utf-8")
print("v0.57: add guarded OCR on unknown screens, stop repeated gestures, optional OFF-by-default rest; no normal speed changes")
