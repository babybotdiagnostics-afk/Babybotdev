"""v1.19: Mercenaries march limit, verified from live march panel."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
src=root/"app/src/main/java/com/styxy/bot"
panel=src/"TeachPanel.kt"
p=panel.read_text()
anchor='  val roundsLabel=BetaChrome.caption(service,'
assert p.count(anchor)==1
ui='''  // Separate from total attacks and separate from Raids.
  mercFold.addView(BetaChrome.caption(service,"Simultaneous Mercenary marches · maximum 1–5"))
  val concurrencyPrefs=service.getSharedPreferences("styxy_merc_marches",Context.MODE_PRIVATE)
  val concurrencyRow=LinearLayout(service).apply{orientation=LinearLayout.HORIZONTAL}
  val concurrencyButtons=mutableListOf<Button>()
  fun repaintConcurrency(selected:Int){
   concurrencyButtons.forEachIndexed{index,button->
    BetaChrome.button(button,if(index+1==selected)BetaChrome.Role.ACTIVE
     else BetaChrome.Role.SECONDARY,true)
   }
  }
  for(amount in 1..5){
   val button=Button(service).apply{
    text=amount.toString();isAllCaps=false;textSize=11f
    minWidth=0;minimumWidth=0;setPadding(0,0,0,0)
    setOnClickListener{
     concurrencyPrefs.edit().putInt("maximum",amount).apply()
     repaintConcurrency(amount)
     statusView?.text="Mercenaries: maximum "+amount+" simultaneous marches."
    }
   }
   concurrencyButtons.add(button)
   concurrencyRow.addView(button,LinearLayout.LayoutParams(0,-2,1f))
  }
  mercFold.addView(concurrencyRow)
  repaintConcurrency(concurrencyPrefs.getInt("maximum",5).coerceIn(1,5))
'''
p=p.replace(anchor,ui+anchor,1)
panel.write_text(p)
service=src/"OneAttackService.kt"
s=service.read_text()
anchor=" private var requestedRounds=1"
assert s.count(anchor)==1, f'v1.19 anchor mismatch: {anchor!r}; matches={s.count(anchor)}; nearby='+repr([line for line in s.splitlines() if any(word in line for word in ('slotWaiting','requestedRounds','mercBuyPrefs','mapReady','staminaConfirmedCount'))][:35])
s=s.replace(anchor,anchor+'''
 private var mercMarchMaximum=5
 private var mercLastCount=-1
 private var mercCountStable=0
''',1)
anchor='  val mercBuyPrefs=getSharedPreferences("styxy_merc_energy",Context.MODE_PRIVATE)'
assert s.count(anchor)==1, f'v1.19 anchor mismatch: {anchor!r}; matches={s.count(anchor)}; nearby='+repr([line for line in s.splitlines() if any(word in line for word in ('slotWaiting','requestedRounds','mercBuyPrefs','mapReady','staminaConfirmedCount'))][:35])
s=s.replace(anchor,'''  mercMarchMaximum=getSharedPreferences("styxy_merc_marches",Context.MODE_PRIVATE)
   .getInt("maximum",5).coerceIn(1,5)
  mercLastCount=-1
  mercCountStable=0
'''+anchor,1)
# Optional reset anchor: older generated services may reset these fields separately.
anchor='  slotWaiting=false\n  prePresetSignature=null'
if s.count(anchor)==1:
 s=s.replace(anchor,'  slotWaiting=false\n  mercLastCount=-1\n  mercCountStable=0\n  prePresetSignature=null',1)
# Before the old boolean full/not-full check, gate the entire first map step with
# a fresh OCR reading. The detector's full reading requires no OCR. Every other
# count is verified from the left march panel; unknown always waits.
anchor='     if(stage==0 && (slotWaiting ||'
assert s.count(anchor)==1, f'v1.19 anchor mismatch: {anchor!r}; matches={s.count(anchor)}; nearby='+repr([line for line in s.splitlines() if any(word in line for word in ('slotWaiting','requestedRounds','mercBuyPrefs','mapReady','staminaConfirmedCount'))][:35])
gate='''     if(stage==0 && mapReady){
      screenCheckPending=true
      val snapshot=frame.copy(Bitmap.Config.ARGB_8888,false)
      frame.recycle()
      MercenaryMarchCount.read(snapshot,slots){occupied->
       screenCheckPending=false
       if(!enabled||!taughtRun||current!=token||stage!=0)return@read
       val safe=occupied!=null && occupied in 0..5
       mercCountStable=if(safe && occupied==mercLastCount)
        mercCountStable+1 else if(safe)1 else 0
       mercLastCount=if(safe)occupied!! else -1
       val canSend=safe && mercCountStable>=2 && occupied!!<mercMarchMaximum
       if(!canSend){
        slotWaiting=true
        slotPollCount++
        val reason=if(!safe)"March count unreadable"
         else if(mercCountStable<2)"Confirming march count"
         else "$occupied occupied; chosen maximum $mercMarchMaximum"
        report("Mercenaries waiting: "+reason+". No march dispatched.")
        handler.postDelayed({taughtStep(current)},2300L)
       }else{
        slotWaiting=false
        freeSlotStable=0
        slotPollCount=0
        stageStartedAt=SystemClock.elapsedRealtime()
        report("Verified "+occupied+" busy of 5, limit "+
         mercMarchMaximum+"; proceeding with one Mercenary attack.")
        // Gate has already consumed this screenshot. A subsequent map
        // screenshot is required before any gesture is authorized.
        mercCountStable=0
        handler.postDelayed({taughtStepAfterMarchGate(current)},120L)
       }
      }
      return@screenshotFrame
     }
'''
# To avoid recursively applying gate, next staged run must bypass gate once
# but still verify map and screen. Use a one-shot Boolean consumed only when
# a fresh map screenshot is available, at actual delivery path.
s=s.replace(' private var mercCountStable=0',' private var mercCountStable=0\n private var mercGatePassed=false',1)
s=s.replace('  mercCountStable=0\n  val mercBuyPrefs=', '  mercCountStable=0\n  mercGatePassed=false\n  val mercBuyPrefs=',1)
s=s.replace('  mercCountStable=0\n  prePresetSignature=null','  mercCountStable=0\n  mercGatePassed=false\n  prePresetSignature=null',1)
gate=gate.replace('if(stage==0 && mapReady){','if(stage==0 && mapReady && mercMarchMaximum<5 && !mercGatePassed){')
gate=gate.replace('        mercCountStable=0\n        handler.postDelayed({taughtStepAfterMarchGate(current)},120L)','        mercCountStable=0\n        mercGatePassed=true\n        handler.postDelayed({taughtStep(current)},120L)')
s=s.replace(anchor,gate+anchor,1)
# At the default maximum of five, skip OCR entirely and use the existing
# fast march-slot detector. Limits 1-4 retain the verified OCR gate.
# Old full gate can still intercept after verified OCR: if count can send, FULL
# can't coexist. Preserve the older guard as independent safety belt.
anchor='     if(stage==0 && (slotWaiting ||'
assert s.count(anchor)==1, f'v1.19 anchor mismatch: {anchor!r}; matches={s.count(anchor)}; nearby='+repr([line for line in s.splitlines() if any(word in line for word in ('slotWaiting','requestedRounds','mercBuyPrefs','mapReady','staminaConfirmedCount'))][:35])
s=s.replace(anchor,'     if(stage==0 && !mercGatePassed && (slotWaiting ||',1)
# Return to map after completion immediately resets gate before the next round.
# And stage 0 screenshot now re-checks the map after OCR before tapping.
anchor='  stage=0\n  staminaConfirmedCount=0'
assert s.count(anchor)==1, f'v1.19 anchor mismatch: {anchor!r}; matches={s.count(anchor)}; nearby='+repr([line for line in s.splitlines() if any(word in line for word in ('slotWaiting','requestedRounds','mercBuyPrefs','mapReady','staminaConfirmedCount'))][:35])
s=s.replace(anchor,'  stage=0\n  mercGatePassed=false\n  staminaConfirmedCount=0',1)
# If map is lost between gating and tap, never rely on a previous reading.
anchor='     val mapReady=stage==0 && StepScreenVerifier.mapReady(frame)'
assert s.count(anchor)==1, f'v1.19 anchor mismatch: {anchor!r}; matches={s.count(anchor)}; nearby='+repr([line for line in s.splitlines() if any(word in line for word in ('slotWaiting','requestedRounds','mercBuyPrefs','mapReady','staminaConfirmedCount'))][:35])
s=s.replace(anchor,anchor+'''
     if(stage==0 && !mapReady)mercGatePassed=false
''',1)
# The real march panel may change before the map tap and during five-step
# sequence. We only permit one dispatch per verified gate, not five blind taps.
service.write_text(s)
helper=src/"MercenaryMarchCount.kt"
helper.write_text(r'''package com.styxy.bot

import android.graphics.Bitmap
import com.google.mlkit.vision.common.InputImage
import com.google.mlkit.vision.text.TextRecognition
import com.google.mlkit.vision.text.latin.TextRecognizerOptions

/** Fail-closed snapshot of occupied slots. Never infer 1..4 from AVAILABLE. */
object MercenaryMarchCount {
 fun parse(raw:String):Int? {
  val text=raw.lowercase()
  val expanded=Regex("""(?<!\d)([0-5])\s*/\s*5(?!\d)""").find(text)
  if(expanded!=null)return expanded.groupValues[1].toInt()
  val hidden=Regex("""(?<!\d)([1-3])\s*more\b""").find(text)
  if(hidden!=null)return (hidden.groupValues[1].toInt()+2).coerceAtMost(5)
  return null
 }

 fun read(frame:Bitmap,detected:MarchSlotDetector.Result?,
  done:(Int?)->Unit) {
  if(detected?.state==MarchSlotDetector.State.FULL){
   frame.recycle();done(5);return
  }
  // The game's left-side march counter is restricted to this region.
  // Do not OCR the full screen: troop counts, levels and unrelated 1/5
  // labels could otherwise be mistaken for march-slot occupancy.
  val width=(frame.width*260/721f).toInt().coerceIn(1,frame.width)
  val height=(frame.height*620/1536f).toInt().coerceIn(1,frame.height)
  val crop=Bitmap.createBitmap(frame,0,0,width,height)
  frame.recycle()
  val recognizer=TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS)
  val image=InputImage.fromBitmap(crop,0)
  recognizer.process(image)
   .addOnSuccessListener { result->
    val count=parse(result.text)
    // EMPTY is allowed only if detector also sees zero occupied rows
    // and OCR didn't provide a conflicting nonzero count.
    done(count ?: if(detected?.state==MarchSlotDetector.State.EMPTY)0 else null)
   }
   .addOnFailureListener { done(null) }
   .addOnCompleteListener { crop.recycle();recognizer.close() }
 }
}
''')
print("v1.19 Mercenary 1-5 setting and fail-closed live count gate installed")
