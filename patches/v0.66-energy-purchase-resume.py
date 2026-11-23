"""v0.66: repair real Energy slider OCR and rejoin game safely.

Video 21017: the game *visibly* displays quantity 1 and 200 Gold but
full-screen MLKit omitted small glyph(s), stopping at 4/5. Give it a
second crop-and-enlarge OCR path, with independently verified amber 200
Gold button. Never guess a purchase quantity or confirm twice.

After energy is added, re-synchronize Mercenary to the actual visible
map / Search dialog / troop composer instead of blindly resuming a stale
step. These checks never authorize purchases.
"""
from pathlib import Path
import sys
energy,service=map(Path,sys.argv[1:])
e=energy.read_text(encoding="utf-8")
s=service.read_text(encoding="utf-8")
def one(src,old,new,name):
 n=src.count(old)
 if n!=1:raise AssertionError(f"v0.66 {name} expected one match found {n}")
 return src.replace(old,new)

# Full-frame OCR is good at identifying the modal. Small slider/cost numerals
# need independently cropped enlarged screenshots when full OCR misses.
helper=r'''
 private fun zoomCrop(frame:Bitmap,
   l:Float,t:Float,r:Float,b:Float):Bitmap{
  val x=(frame.width*l).toInt().coerceIn(0,frame.width-2)
  val y=(frame.height*t).toInt().coerceIn(0,frame.height-2)
  val right=(frame.width*r).toInt().coerceIn(x+1,frame.width)
  val bottom=(frame.height*b).toInt().coerceIn(y+1,frame.height)
  val cropped=Bitmap.createBitmap(frame,x,y,right-x,bottom-y)
  val enlarged=Bitmap.createScaledBitmap(cropped,
   cropped.width*3,cropped.height*3,true)
  cropped.recycle()
  return enlarged
 }
 private fun purchaseAmberVisible(frame:Bitmap):Boolean{
  // The "200 Gold" button must be visible in the *quantity* modal,
  // at y~60% in screenshot 21017; never on the final Tips screen.
  var amber=0
  var total=0
  val w=frame.width
  val h=frame.height
  for(y in (h*.591).toInt() until (h*.625).toInt() step 4)
   for(x in (w*.33).toInt() until (w*.68).toInt() step 4){
    val c=frame.getPixel(x,y)
    val red=android.graphics.Color.red(c)
    val green=android.graphics.Color.green(c)
    val blue=android.graphics.Color.blue(c)
    if(red>100 && green>55 && red>green*1.15 && green>blue*1.4)amber++
    total++
   }
  return total>0 && amber.toDouble()/total>.28
 }
 private fun numericRegion(text:Text,w:Int,h:Int,
  a:Float,b:Float,c:Float,d:Float):Int?{
  val raw=inside(text,w,h,a,b,c,d)
  val numbers=Regex("""(?<!\d)\d{1,5}(?!\d)""").findAll(raw)
   .mapNotNull{it.value.toIntOrNull()}.toList()
  return numbers.distinct().singleOrNull()
 }
 private fun confirmCropNumbers(
  s:Session,adjustments:Int,lastRead:Int,attempt:Int
 ){
  if(!active(s))return
  capture{frame->
   if(!active(s)){frame?.recycle();return@capture}
   if(frame==null){
    if(attempt<2)handler.postDelayed({
     confirmCropNumbers(s,adjustments,lastRead,attempt+1)},450L)
    else fail(s,"Energy quantity could not be photographed. No gold spent.")
    return@capture
   }
   if(!purchaseAmberVisible(frame)){
    frame.recycle()
    fail(s,"Energy quantity purchase button not visible. No gold spent.")
    return@capture
   }
   val qty=try{zoomCrop(frame,.63f,.536f,.82f,.588f)}catch(_:Exception){null}
   val price=try{zoomCrop(frame,.32f,.585f,.70f,.638f)}catch(_:Exception){null}
   frame.recycle()
   if(qty==null||price==null){
    qty?.recycle();price?.recycle()
    fail(s,"Energy quantity crop unavailable; no gold spent.")
    return@capture
   }
   try{
    reader.process(InputImage.fromBitmap(qty,0)).addOnSuccessListener{a->
     qty.recycle()
     if(!active(s)){price.recycle();return@addOnSuccessListener}
     try{
      reader.process(InputImage.fromBitmap(price,0)).addOnSuccessListener{b->
       price.recycle()
       if(!active(s))return@addOnSuccessListener
       val chosen=Regex("""\b\d{1,2}\b""").findAll(a.text)
        .mapNotNull{it.value.toIntOrNull()}.toList()
        .distinct().singleOrNull()
       val shown=Regex("""\b\d{1,5}\b""").findAll(b.text)
        .mapNotNull{it.value.toIntOrNull()}.toList()
        .distinct().singleOrNull()
       if(chosen!=null && chosen in 1..s.quantity &&
          shown==chosen*200){
        selectVerifiedQuantity(s,chosen,shown,adjustments,lastRead)
       }else if(attempt<2){
        s.status("Zoomed OCR retry: verifying quantity and gold cost.")
        handler.postDelayed({
         confirmCropNumbers(s,adjustments,lastRead,attempt+1)},480L)
       }else fail(s,"Energy quantity or price unreadable even zoomed. "+
        "No gold spent.")
      }.addOnFailureListener{
       price.recycle()
       if(active(s))fail(s,"Cannot read enlarged gold price; no purchase.")
      }
     }catch(_:Exception){
      price.recycle()
      if(active(s))fail(s,"Enlarged price reader failed; no purchase.")
     }
    }.addOnFailureListener{
     qty.recycle();price.recycle()
     if(active(s))fail(s,"Cannot read enlarged energy quantity; no purchase.")
    }
   }catch(_:Exception){
    qty.recycle();price.recycle()
    if(active(s))fail(s,"Energy OCR failed; no purchase.")
   }
  }
 }
 private fun selectVerifiedQuantity(s:Session,chosen:Int,shownPrice:Int,
  adjustments:Int,lastRead:Int){
  if(!active(s))return
  val desired=s.quantity
  if(chosen !in 1..desired || shownPrice!=chosen*200){
   fail(s,"Gold amount or can quantity changed; no purchase.");return
  }
  if(chosen<desired){
   if(adjustments>=5 || (adjustments>0 && chosen<=lastRead)){
    fail(s,"Energy slider stopped at "+chosen+"/"+desired+
     " after verified adjustments. No gold spent.")
    return
   }
   tap(s,.593f,.567f,"Energy quantity "+chosen+"/"+desired+
    "; tapping plus once (no gold spent)."){
    verifyQuantity(s,adjustments+1,chosen)
   }
   return
  }
  s.price=desired*200
  // This is the center of the observed AMBER cost button in the 50-Energy
  // selection dialog, not the green final confirmation.
  tap(s,.49f,.599f,"Verified "+desired+" cans = "+s.price+
   " gold. Opening final confirmation."){
   verifyFinalConfirmation(s)
  }
 }
'''
e=one(e," private fun verifyQuantity(s:Session,adjustments:Int=0,lastRead:Int=0){",
 helper+"\n private fun verifyQuantity(s:Session,adjustments:Int=0,lastRead:Int=0){",
 "add enlarged OCR fallback")
start=e.index(" private fun verifyQuantity(s:Session,adjustments:Int=0,lastRead:Int=0){")
end=e.index(" private fun finalButtonColor(",start)
replacement=r'''
 private fun verifyQuantity(s:Session,adjustments:Int=0,lastRead:Int=0){
  read(s,"chosen quantity and gold button"){text,w,h->
   if(!purchaseDialog(text)){
    fail(s,"Unrecognized 50-Energy selection dialog; no gold spent.")
    return@read
   }
   // First use actual OCR element boxes in a generous region. MLKit can
   // shift tiny single digits into adjacent text blocks when UI is dimmed.
   val chosen=numericRegion(text,w,h,.60f,.522f,.83f,.59f)
   val shown=numericRegion(text,w,h,.31f,.58f,.71f,.642f)
   if(chosen!=null && chosen in 1..s.quantity && shown==chosen*200){
    selectVerifiedQuantity(s,chosen,shown,adjustments,lastRead)
   }else{
    s.status("Energy cost visible; magnifying quantity/price before paying.")
    confirmCropNumbers(s,adjustments,lastRead,0)
   }
  }
 }
'''
e=e[:start]+replacement+e[end:]

# Improved post-transaction status, without weakening the original
# exact-before/after energy verification or ever pressing Buy twice.
e=one(e,
 '''    s.status("Purchase verified: energy now "+amount+
     " (expected at least "+expected+"). Returning to Mafia City.")''',
 '''    s.status("Purchase verified: energy now "+amount+
     " (expected at least "+expected+"). Exiting Energy to resume attacks.")''',
 'explicit resume transition')

# Once the purchase ends, the original interrupted step may no longer
# match the current game screen. Synchronize from a fresh live screenshot.
# Locate Mercenary's energy handoff inside its own method, not by an
# obsolete exact text snapshot changed in earlier source patches.
begin=s.index(" private fun handleMercEnergyScreen(")
a=s.index("   resume={mapReturned->",begin)
b=s.index("   blocked={reason->",a)
old=s[a:b]
assert old.count("resume={mapReturned->")==1
s=s[:a]+'''    resume={mapReturned->
     // The purchase was already verified and Energy inventory exited.
     // Re-synchronize to the *current* visible game screen, not a stale
     // pre-purchase stage or an unconfirmed repeat purchase.
     if(mapReturned)report("Energy added; verifying map before resuming.")
     else report("Energy added; identifying interrupted attack screen.")
     handler.postDelayed({
      if(enabled&&taughtRun&&current==token)
       resyncMercAfterEnergy(current,afterMarch)
     },180L)
    },
'''+s[b:]

helperService=r'''
 private fun resyncMercAfterEnergy(current:Int,afterMarch:Boolean,attempt:Int=0){
  if(!enabled||!taughtRun||current!=token)return
  screenshotFrame{frame->
   if(!enabled||!taughtRun||current!=token){
    frame?.recycle();return@screenshotFrame
   }
   if(frame==null){
    if(attempt<3)handler.postDelayed({
     resyncMercAfterEnergy(current,afterMarch,attempt+1)},400L)
    else abortTaught("Energy applied, but return screen cannot be verified.")
    return@screenshotFrame
   }
   val energyState=try{EnergyScreenDetector.detect(frame).state}
    catch(_:Exception){EnergyScreenDetector.State.UNKNOWN}
   val map=try{StepScreenVerifier.mapReady(frame)}
    catch(_:Exception){false}
   val search=if(!map)try{
    StepScreenVerifier.check(frame,1,null,desiredPreset).ready
   }catch(_:Exception){false} else false
   val composer=if(!map&&!search)try{
    StepScreenVerifier.troopComposerReady(frame)
   }catch(_:Exception){false} else false
   frame.recycle()
   if(energyState==EnergyScreenDetector.State.USE_50 ||
      energyState==EnergyScreenDetector.State.EMPTY_50 ||
      energyState==EnergyScreenDetector.State.UNKNOWN){
    // Still inside Energy inventory or an unfamiliar intermediate window.
    // A successful purchase is counted; do not reopen buying.
    if(attempt<3)handler.postDelayed({
     resyncMercAfterEnergy(current,afterMarch,attempt+1)},450L)
    else abortTaught("Energy applied but inventory did not safely close.")
    return@screenshotFrame
   }
   when{
    map->{
     stage=0
     marchAttempts=0
     report("Energy purchased; world map verified. Starting interrupted round.")
    }
    search->{
     stage=1
     marchAttempts=0
     report("Energy purchased; Mercenary Search verified. Continuing.")
    }
    composer->{
     stage=4
     // The insufficient-energy popup prevented the previous march.
     // Permit ONE visually verified Attack, not two blind repeats.
     marchAttempts=0
     report("Energy purchased; troop composer verified. Retrying March once.")
    }
    else->{
     if(attempt<3){
      handler.postDelayed({resyncMercAfterEnergy(current,afterMarch,attempt+1)},
       450L)
     }else abortTaught("Energy purchased, but the return screen is unfamiliar. "+
      "No blind taps or repeat purchase.")
     return@screenshotFrame
    }
   }
   stableVisualHits=0
   mercUnreadyFrames=0
   prePresetSignature=null
   presetGestureDeliveredAt=0L
   stageStartedAt=SystemClock.elapsedRealtime()
   handler.postDelayed({taughtStep(current)},mercPace(160L))
  }
 }
'''
s=one(s," private fun handleMercEnergyScreen(",
 helperService+"\n private fun handleMercEnergyScreen(",
 "screen-reconciled Mercenary resume")

assert "selectVerifiedQuantity(s,chosen,shown" in e
assert "confirmCropNumbers" in e
assert "purchaseAmberVisible" in e
assert "resyncMercAfterEnergy" in s
energy.write_text(e,encoding="utf-8")
service.write_text(s,encoding="utf-8")
print("v0.66: zoomed/positional verification of 1 can / 200 gold, never double buy, verified post-energy Mercenary resync")
