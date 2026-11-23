"""v0.56: confirm the actual final 50-Energy purchase dialog reliably.

The in-game 2026-10-24 screenshot 20955.jpg shows the green Buy button
center near x=.71, y=.569. The previous tap at y=.552 grazed its top
border; it also relied on one OCR pass without checking the button
appearance. This patch requires TWO matching OCR + button-color frames
before a single confirmed tap. Every confirmed price and quantity must
still equal the user's opt-in purchase budget.
"""
from pathlib import Path
import sys

p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8")

def once(old,new,why):
 global s
 found=s.count(old)
 if found!=1:
  raise AssertionError("v0.56 "+why+": expected 1 anchor, got "+str(found))
 s=s.replace(old,new)

once(
 """  var beforeEnergy:Int?=null,
  val minimumEnergyRequired:Int=5""",
 """  var beforeEnergy:Int?=null,
  val minimumEnergyRequired:Int=5,
  var confirmationTapSent:Boolean=false""",
 "prevent duplicate Buy gesture")

first=s.index(" private fun verifyFinalConfirmation(s:Session){")
last=s.index(" private fun checkPurchaseResult(s:Session,attempt:Int=0){",first)

replacement=r'''
 private fun finalButtonColor(frame:Bitmap,
   x1:Float,y1:Float,x2:Float,y2:Float,green:Boolean):Double{
  val left=(x1*frame.width).toInt().coerceIn(0,frame.width-1)
  val top=(y1*frame.height).toInt().coerceIn(0,frame.height-1)
  val right=(x2*frame.width).toInt().coerceIn(left+1,frame.width)
  val bottom=(y2*frame.height).toInt().coerceIn(top+1,frame.height)
  var matching=0
  var samples=0
  for(y in top until bottom step 4)for(x in left until right step 4){
   val px=frame.getPixel(x,y)
   val r=android.graphics.Color.red(px)
   val g=android.graphics.Color.green(px)
   val b=android.graphics.Color.blue(px)
   val yes=if(green)
    g>70 && g>r*1.06 && g>b*1.25
   else
    r>85 && g>50 && r>g*1.20 && g>b*1.70
   if(yes)matching++
   samples++
  }
  return if(samples>0)matching.toDouble()/samples else 0.0
 }
 private fun finalPurchaseButtonsVisible(frame:Bitmap):Boolean{
  // Actual final confirmation from 20955.jpg: green Buy on right,
  // amber Cancel on left. A quantity slider or a game background
  // cannot authorize spending just because OCR saw a price.
  val buy=finalButtonColor(frame,.55f,.556f,.88f,.584f,true)
  val cancel=finalButtonColor(frame,.11f,.556f,.46f,.584f,false)
  return buy>.65 && cancel>.55
 }
 private fun finalPurchaseAmountsMatch(raw:String,s:Session):Boolean{
  // Check independently parsed currency and amount, not a substring
  // such as 200 also matching 1200. Normalize game's multiplication sign.
  val t=raw.lowercase(java.util.Locale.ROOT)
   .replace("×","*").replace("✕","*")
   .replace(",","").replace(Regex("\\s+")," ")
  if(!t.contains("purchase") || !t.contains("energy") ||
     !t.contains("gold"))return false
  val spend=Regex("""\bspend\s+(\d+)\s+gold\b""")
   .findAll(t).mapNotNull{it.groupValues[1].toIntOrNull()}.toList()
  val cans=Regex("""\b50\s+energy\s*[*x]\s*(\d{1,2})\b""")
   .findAll(t).mapNotNull{it.groupValues[1].toIntOrNull()}.toList()
  return spend==listOf(s.price) && cans==listOf(s.quantity)
 }
 private fun finalBuyLabelLocation(text:Text,w:Int,h:Int):Pair<Float,Float>?{
  val labels=text.textBlocks.flatMap{it.lines}.flatMap{it.elements}
  val buy=labels.firstOrNull{
   val rect=it.boundingBox
   it.text.trim().equals("buy",ignoreCase=true) && rect!=null &&
    rect.centerX()/w.toFloat() in .52f.. .94f &&
    rect.centerY()/h.toFloat() in .54f.. .61f
  }?.boundingBox ?:return null
  return Pair(buy.centerX()/w.toFloat(),buy.centerY()/h.toFloat())
 }
 private fun verifyFinalConfirmation(s:Session,validFrames:Int=0){
  if(!active(s)||s.confirmationTapSent)return
  capture{frame->
   if(!active(s)){frame?.recycle();return@capture}
   if(frame==null){fail(s,"Final Energy confirmation screenshot unavailable.");return@capture}
   val w=frame.width
   val h=frame.height
   val buttonsVisible=try{finalPurchaseButtonsVisible(frame)}catch(_:Exception){false}
   try{
    reader.process(InputImage.fromBitmap(frame,0))
     .addOnSuccessListener{text->
      frame.recycle()
      if(!active(s)||s.confirmationTapSent)return@addOnSuccessListener
      val exact=finalPurchaseAmountsMatch(text.text,s)
      if(!exact||!buttonsVisible){
       fail(s,"Cannot verify exact final Buy: expected "+s.quantity+
        " × 50 Energy for "+s.price+
        " Gold, with green Buy and amber Cancel. No gold spent.")
       return@addOnSuccessListener
      }
      if(validFrames<1){
       s.status("Final purchase matches "+s.price+
        " Gold / "+s.quantity+" cans. Checking confirmation again.")
       handler.postDelayed({verifyFinalConfirmation(s,validFrames+1)},350L)
       return@addOnSuccessListener
      }
      // Dynamic OCR text center if available. If white Buy letters aren't
      // read, use the checked GREEN rectangle's center from this frame,
      // never the previous top-border y=.552 coordinate.
      val center=finalBuyLabelLocation(text,w,h)
      val x=center?.first ?: .710f
      val y=center?.second ?: .569f
      s.confirmationTapSent=true
      tap(s,x,y,"Verified "+s.price+" Gold for "+s.quantity+
       " × 50 Energy. Pressing green Buy exactly once."){
       // A completed Android touch is treated as a possible purchase.
       // Count it immediately to prevent a second billable attempt.
       s.recordPurchase(s.quantity)
       checkPurchaseResult(s)
      }
     }
     .addOnFailureListener{
      frame.recycle()
      fail(s,"Cannot read final confirmation; Buy not pressed.")
     }
   }catch(_:Exception){
    frame.recycle()
    fail(s,"Final Energy confirmation recognition failed; no purchase.")
   }
  }
 }
'''
s=s[:first]+replacement+s[last:]
once("Returning to Street Wars.","Returning to Mafia City.","shared purchase success label")
assert "finalPurchaseButtonsVisible" in s
assert "finalPurchaseAmountsMatch" in s
assert "confirmationTapSent=true" in s
assert "verifyFinalConfirmation(s,validFrames+1)" in s
p.write_text(s,encoding="utf-8")
print("v0.56 applied: two OCR+color confirmations, Buy center, single transaction")
