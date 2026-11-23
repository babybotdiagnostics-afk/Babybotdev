"""v0.59 fixes grounded in 20962/20963: Energy 6/100 OCR and radar reward loops.

No premium purchases are authorized by a guessed energy value. Display price,
quantity and user-chosen gold limit retain v0.56's verification and one-tap cap.
"""
from pathlib import Path
import sys
energy,service,radar=map(Path,sys.argv[1:4])
e=energy.read_text(encoding="utf-8")
s=service.read_text(encoding="utf-8")
r=radar.read_text(encoding="utf-8")
def one(source,old,new,label):
 n=source.count(old)
 if n!=1:raise AssertionError("v0.59 "+label+" expected one anchor; got "+str(n))
 return source.replace(old,new)

e=one(e,
''' private fun energyTotal(text:Text):Int?{
  val label=text.text.lowercase().replace(",","")
  val matcher=Regex("energy\\\\s*:\\\\s*(\\\\d+)\\\\s*/\\\\s*\\\\d+").find(label)
  return matcher?.groupValues?.getOrNull(1)?.toIntOrNull()
 }''',
r''' private fun energyTotal(text:Text,w:Int,h:Int):Int?{
  // Video 20962: overlay/status partly obscures "Energy:" but 6/100
  // is legible on the HUD immediately under the controller.
  val label=text.text.lowercase(java.util.Locale.ROOT).replace(",","")
  val direct=Regex("""\benergy\s*:?\s*(\d{1,3})\s*/\s*100\b""")
   .find(label)?.groupValues?.getOrNull(1)?.toIntOrNull()
  if(direct!=null && direct in 0..100)return direct
  // Independently located HUD text must be near the game energy header,
  // not the inventory quantity, a purchase price or a mission counter.
  val lineMatches=mutableListOf<Int>()
  for(block in text.textBlocks)for(line in block.lines){
   val b=line.boundingBox?:continue
   val x=b.centerX()/w.toFloat()
   val y=b.centerY()/h.toFloat()
   if(x !in .28f.. .81f || y !in .075f.. .157f)continue
   val token=line.text.replace(" ","").replace(",","")
   val ratio=Regex("""(?<!\d)(\d{1,3})/100(?!\d)""").find(token)
    ?.groupValues?.getOrNull(1)?.toIntOrNull()
   if(ratio!=null && ratio in 0..100)lineMatches.add(ratio)
  }
  return lineMatches.distinct().singleOrNull()
 }''',
 'strict energy OCR hud fallback')

e=one(e, ' private fun buy(s:Session){',' private fun buy(s:Session,attempt:Int=0){','energy retries')
e=one(e,
'''  read(s,"remaining Energy before automatic purchase"){text,_,_->
   val remaining=energyTotal(text)
   if(remaining==null || remaining>=s.minimumEnergyRequired){''',
'''  read(s,"remaining Energy before automatic purchase"){text,w,h->
   val remaining=energyTotal(text,w,h)
   if(remaining==null && attempt<2){
    s.status("Checking Energy HUD again before spending (attempt "+
     (attempt+2)+"/3).")
    handler.postDelayed({buy(s,attempt+1)},430L)
    return@read
   }
   if(remaining==null || remaining>=s.minimumEnergyRequired){''',
 'read energy robustly and retry')
e=one(e,
'''  read(s,"50-Energy purchase quantity"){text,_,_->
   if(!purchaseDialog(text)){''',
'''  read(s,"50-Energy purchase quantity"){text,w,h->
   if(!purchaseDialog(text)){''',
 'purchase modal bounds')
e=one(e, 'val energyInModal=energyTotal(text)', 'val energyInModal=energyTotal(text,w,h)', 'modal energy read')
e=one(e,
'''  read(s,"energy total after 50-Energy Buy & Use"){text,_,_->
   val amount=energyTotal(text)''',
'''  read(s,"energy total after 50-Energy Buy & Use"){text,w,h->
   val amount=energyTotal(text,w,h)''',
 'purchase result energy HUD')
e=one(e,'   }else if(attempt<2){','   }else if(attempt<4){','wait for game animation')
e=one(e,
 '''   tap(s,.059f,.071f,"50 Energy applied; pressing Energy Back once."){''',
 '''   tap(s,.049f,.054f,"50 Energy applied; pressing the visible Back arrow."){''',
 'real back arrow center')
e=one(e,
 '''   if(state==EnergyScreenDetector.State.UNKNOWN||backs>=1){''',
 '''   if(state==EnergyScreenDetector.State.UNKNOWN||backs>=2){''',
 'allow bounded back retry')

# A collected reward is not authorization to press the premium shortcut.
# After the first verified free Collect All, do not get stuck trying it
# forever, and never blindly repeat gold purchases.
s=one(s,
 '''   if(d.kind==VisionEngine.Kind.TAP_COLLECT && streetCollectionAttempted){
    pauseStreetWars()
    streetStatus("Collect All already pressed once. Paused to verify rewards.")
    return
   }''',
 '''   if(d.kind==VisionEngine.Kind.TAP_COLLECT && streetCollectionAttempted){
    pauseStreetWars()
    streetStatus("Collect All already used this run; no new collectable "+
     "missions confirmed. Stopped rather than opening completed tasks.")
    return
   }''',
 'replace duplicate collect dead end')

# Live radar exclusion: completed badge is a small separate red dot. Relax
# the small-circle size/position check for purple pins only; red fabric
# on large banners still uses strict dot rules.
r=one(r,
 'private static boolean hasCompletedRedDot(int[] pixels,int w,int h,int cx,int cy) {',
 'private static boolean hasCompletedRedDot(int[] pixels,int w,int h,int cx,int cy,boolean purple) {',
 'dot classifier input')
r=one(r,
 '''            if(area>=9&&area<=115&&cw>=4&&ch>=4&&cw<=14&&ch<=14
                &&shape>=.67f&&shape<=1.52f&&fill>.55f
                &&mx>=cx+2 && my<=cy-5) {''',
 '''            if(area>=(purple?4:9)&&area<=115 &&
               cw>=(purple?3:4)&&ch>=(purple?3:4)&&cw<=16&&ch<=16
                &&shape>=.65f&&shape<=1.55f&&fill>.50f
                &&(purple ? (mx>=cx-2 && mx<=cx+17 &&
                              my>=cy-24 && my<=cy+3)
                           : (mx>=cx+2 && my<=cy-5))) {''',
 'complete dot classifier')
r=one(r,
 'if(hasCompletedRedDot(pixels,w,h,cx,cy)){',
 'if(hasCompletedRedDot(pixels,w,h,cx,cy,group==0)){',
 'purple-only relaxed dot')
r=one(r,
 'if(dx*dx+dy*dy<Math.pow(original.getWidth()*.075,2)){',
 'if(dx*dx+dy*dy<Math.pow(original.getWidth()*.085,2)){',
 'merge completed body fragments')

for p,b in ((energy,e),(service,s),(radar,r)):
 p.write_text(b,encoding="utf-8")
print("v0.59: 6/100 HUD verified OCR, retry before purchase, energy back center, safe collection stop, completed-dot filtering")
