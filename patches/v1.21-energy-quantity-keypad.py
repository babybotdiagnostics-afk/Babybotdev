"""Use 50-Energy quantity keypad shown in owner video 22490.mp4; never drag slider or tap plus.

Fail closed if keypad disappears, or quantity/cost OCR disagree. The existing
spend opt-in, budget, double-confirmation, and one-time Buy stay intact.
"""
from pathlib import Path
import sys
src=Path(sys.argv[1])/"app/src/main/java/com/styxy/bot/EnergyRecovery.kt"
s=src.read_text(encoding="utf-8")
s=s.replace("quantity slider (1-40)", "quantity field and numeric keypad (1-40)", 1)
start=s.index(" private fun chooseQuantity(s:Session){")
end=s.index("\n private fun ",start+10)
old=s[start:end]
assert "gesture(" in old and "verifyQuantity(s)" in old, "Expected slider selection not found"
new=r''' // In-game numeric keypad captured in 22490.mp4. NOT Android IME.
 // Both orange bottom buttons must be visible before any digit/confirm tap.
 private fun energyQuantityKeypadVisible(frame:Bitmap):Boolean {
  if(frame.width<400 || frame.height<750)return false
  fun orangeShare(x1:Float,y1:Float,x2:Float,y2:Float):Float {
   val left=(frame.width*x1).toInt().coerceIn(0,frame.width-1)
   val top=(frame.height*y1).toInt().coerceIn(0,frame.height-1)
   val right=(frame.width*x2).toInt().coerceIn(left+1,frame.width)
   val bottom=(frame.height*y2).toInt().coerceIn(top+1,frame.height)
   var amber=0;var count=0
   val sx=((right-left)/13).coerceAtLeast(2)
   val sy=((bottom-top)/7).coerceAtLeast(2)
   var y=top
   while(y<bottom){
    var x=left
    while(x<right){
     val color=frame.getPixel(x,y)
     val r=android.graphics.Color.red(color)
     val g=android.graphics.Color.green(color)
     val b=android.graphics.Color.blue(color)
     if(r>150 && r>g*1.2f && g>b*1.2f && r-g>30)amber++
     count++;x+=sx
    }
    y+=sy
   }
   return if(count>0)amber.toFloat()/count else 0f
  }
  val clear=orangeShare(.18f,.79f,.31f,.837f)
  val accept=orangeShare(.45f,.79f,.58f,.837f)
  return clear>.28f && accept>.28f
 }
 private fun quantityKeypadTap(s:Session,x:Float,y:Float,description:String,
  onMissing:(()->Unit)?=null,next:()->Unit){
  if(!active(s))return
  capture{frame->
   if(!active(s)){frame?.recycle();return@capture}
   if(frame==null){
    fail(s,"Energy quantity keypad screenshot unavailable. No gold spent.")
    return@capture
   }
   val valid=try{energyQuantityKeypadVisible(frame)}catch(_:Exception){false}
   frame.recycle()
   if(!valid){
    if(onMissing!=null)onMissing()
    else fail(s,"Energy quantity keypad disappeared or changed. No gold spent.")
    return@capture
   }
   tap(s,x,y,description,next)
  }
 }
 private fun enterQuantityDigits(s:Session,digits:String,index:Int,canReopen:Boolean=false){
  if(!active(s))return
  if(index>=digits.length){
   quantityKeypadTap(s,.518f,.814f,
    "Closing verified 50-Energy quantity keypad (not Buy)."){
    verifyQuantity(s)
   }
   return
  }
  val digit=digits[index]-'0'
  val positions=mapOf(
   1 to Pair(.238f,.656f),2 to Pair(.378f,.656f),3 to Pair(.518f,.656f),
   4 to Pair(.238f,.709f),5 to Pair(.378f,.709f),6 to Pair(.518f,.709f),
   7 to Pair(.238f,.758f),8 to Pair(.378f,.758f),9 to Pair(.518f,.758f),
   0 to Pair(.378f,.814f))
  val position=positions[digit]?:run{
   fail(s,"Invalid requested 50-Energy quantity. No gold spent.");return
  }
  val reopen:(()->Unit)?=if(index==0 && canReopen) {
   {chooseQuantity(s,retriedOpening=true)}
  } else null
  quantityKeypadTap(s,position.first,position.second,
   "Typing 50-Energy quantity digit "+digit+" (no gold spent).",reopen){
   enterQuantityDigits(s,digits,index+1)
  }
 }
 private fun chooseQuantity(s:Session,retriedOpening:Boolean=false){
  read(s,"50-Energy purchase quantity"){text,_,_->
   if(!purchaseDialog(text)){
    fail(s,"This is not the 50-Energy purchase window. No payment.")
    return@read
   }
   val funds=Regex("(?:available|current|owned|balance)\\s+gold\\s*[:：]?\\s*([0-9,]+)",
    RegexOption.IGNORE_CASE).find(text.text)
    ?.groupValues?.getOrNull(1)?.replace(",","")?.toIntOrNull()
   if(funds!=null){
    val affordable=(funds/200).coerceIn(0,40)
    if(affordable<1){
     fail(s,"Not enough visible gold for one 50-Energy can.");return@read
    }
    s.quantity=minOf(s.quantity,affordable)
   }
   val q=s.quantity
   if(q !in 1..40){fail(s,"Invalid quantity; no gold spent.");return@read}
   s.price=q*200
   s.status("Entering "+q+" 50-Energy cans using numeric keypad; "+
    "expected cost "+s.price+" gold.")
   tap(s,.714f,.567f,"Opening 50-Energy quantity box (not Buy)."){
    enterQuantityDigits(s,q.toString(),0,canReopen=!retriedOpening)
   }
  }
 }
'''
s=s[:start]+new+s[end:]
start=s.index(" private fun selectVerifiedQuantity(s:Session,")
end=s.index("  s.price=desired*200",start)
old=s[start:end]
assert "if(chosen<desired)" in old and "tapping plus once" in old, "Expected plus fallback not found"
pos=s.index("  if(chosen<desired){",start)
s=s[:pos]+'''  if(chosen!=desired){
   fail(s,"Entered 50-Energy quantity differs from requested "+desired+
    "; no slider/plus adjustment and no gold spent.")
   return
  }
'''+s[end:]
assert "finalPurchaseButtonsVisible" in s and "finalPurchaseAmountsMatch" in s
assert "confirmationTapSent" in s and "energyQuantityKeypadVisible" in s
src.write_text(s,encoding="utf-8")
print("v1.21: keypad quantity entry, no slider/plus, exact independent checks preserved")
