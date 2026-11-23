#!/usr/bin/env python3
"""v1.16: price-button -> final Buy transition fails in video 22370.mp4.

Observed: The selected quantity reaches 40/40 (8,000 gold), then the
orange quantity/price modal persists. The previous verifier immediately
requires the *next* green Buy / amber Cancel modal and stops, although
the gold-cost button was not followed by a scene transition.

Never skip any OCR, budget or consent guard. Wait for transition; only if
the original non-payment quantity modal is still confirmed, re-check exact
quantity and displayed cost and allow ONE extra amber price-button touch.
The real green final Buy is still permitted ONCE, after TWO independently
verified text+color frames; no repeat actual payment or automatic overspend.
"""
from pathlib import Path
import sys

p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8")

def once(old,new,label):
 global s
 n=s.count(old)
 assert n==1, f"v1.16 {label}: expected one anchor, found {n}"
 s=s.replace(old,new,1)

# The session remains in one continuous purchase attempt through modal retries.
# The count resets only when a NEW energy purchase session is constructed.
once("  var confirmationTapSent:Boolean=false",
     "  var confirmationTapSent:Boolean=false,\n"
     "  var pricePromptTapAttempts:Int=0",
     "per-purchase price tap counter")

# This is an OPEN-DETAIL/PRICE button, not the final billable green Buy.
anchor="""  s.price=desired*200
  // This is the center of the observed AMBER cost button"""
replacement="""  s.price=desired*200
  // One initial press and at most ONE repeat if the same modal persists.
  // Every attempt comes through the unchanged exact quantity*200 verifier.
  if(s.pricePromptTapAttempts>=2){
   fail(s,"Amber price button did not open final confirmation after two " +
    "verified attempts. No final Buy sent or gold spent.")
   return
  }
  s.pricePromptTapAttempts++
  // This is the center of the observed AMBER cost button"""
once(anchor,replacement,"price-button retry budget")

# Retain the existing two confirmed OCR+color frames before final green Buy.
# Waiting and retrying happen only while the *original quantity dialog*
# stays visible, and before any final Buy gesture has been sent.
once(" private fun verifyFinalConfirmation(s:Session,validFrames:Int=0){",
     " private fun verifyFinalConfirmation(s:Session,validFrames:Int=0,"
     "pendingFrames:Int=0){",
     "final transition retry signature")

old="""      if(!exact||!buttonsVisible){
       fail(s,"Cannot verify exact final Buy: expected "+s.quantity+
        " × 50 Energy for "+s.price+
        " Gold, with green Buy and amber Cancel. No gold spent.")
       return@addOnSuccessListener
      }"""
new="""      if(!exact||!buttonsVisible){
       // A delivered Android gesture does not mean Mafia City opened
       // the confirmation. Video 22370 still shows the quantity slider.
       // Check its distinctive "Boss, do you want to buy this Item?"
       // wording, rather than tapping again on an ambiguous screen.
       val stillSelecting=purchaseDialog(text)
       if(stillSelecting && !s.confirmationTapSent){
        when {
         pendingFrames<3->{
          s.status("Waiting for gold price button to open final confirmation "+
           "("+(pendingFrames+1)+"/4). No payment sent.")
          handler.postDelayed({
           verifyFinalConfirmation(s,0,pendingFrames+1)
          },650L)
         }
         s.pricePromptTapAttempts<2->{
          s.status("Orange price dialog still visible. Rechecking exact "+
           "can count and gold price before one non-payment retry.")
          handler.postDelayed({verifyQuantity(s)},350L)
         }
         else->fail(s,"50-Energy quantity dialog remained after "+
          "two checked gold-price button touches. Final green Buy "+
          "was never pressed; no gold spent.")
        }
        return@addOnSuccessListener
       }
       fail(s,"Cannot verify exact final Buy: expected "+s.quantity+
        " × 50 Energy for "+s.price+
        " Gold, with green Buy and amber Cancel. No gold spent.")
       return@addOnSuccessListener
      }"""
once(old,new,"non-payment modal fallback")

# No changes are made to the one-shot confirmation or successful post-Buy
# result tracking. Preserve all independently checked spending protections.
assert "if(validFrames<1)" in s
assert "s.confirmationTapSent=true" in s
assert "s.recordPurchase(s.quantity)" in s
assert "finalPurchaseAmountsMatch(text.text,s)" in s
assert "finalPurchaseButtonsVisible(frame)" in s
assert "if(!s.autoBuy)" in s
assert "pricePromptTapAttempts++" in s
assert "verifyQuantity(s)" in new
assert "return@addOnSuccessListener" in new
p.write_text(s,encoding="utf-8")
print("v1.16: bounded non-payment gold-price transition retry; final Buy remains one-shot")
