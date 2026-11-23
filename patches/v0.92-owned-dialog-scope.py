#!/usr/bin/env python3
"""v0.92: inspect only the actual Tips dialog for free owned 50-Energy use.

A full-screen OCR transcription also includes unrelated gold / Buy offers in
the game header and STYXYBOT overlay. v0.78 correctly rejects Buy or Gold
language for an owned-item confirmation, but applying that reject rule to
the entire screenshot falsely rejects a valid free Use dialog.

Keep the green-button color guard and all purchase/price/budget guards.
Do not send a gesture when either dialog OCR or color verification fails.
"""
from pathlib import Path
import sys

p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8")
start=s.index(" private fun confirmOwnedEnergy(s:Session){")
end=s.index(" private fun frameWidthSafe(s:Session)",start)
segment=s[start:end]

def once(old,new,label):
 global segment
 hits=segment.count(old)
 if hits!=1:
  raise AssertionError(f"v0.92 {label}: expected 1 anchor, got {hits}")
 segment=segment.replace(old,new,1)

once(
 "   val x=(frame.width*.39f).toInt()",
 """   // Capture actual screenshot dimensions before the asynchronous OCR callback.
   val screenshotW=frame.width
   val screenshotH=frame.height
   val x=(frame.width*.39f).toInt()""",
 "capture screenshot dimensions")

once(
 "      val t=text.text.lowercase(java.util.Locale.ROOT)",
 """      // OCR the modal only: the global game header says Buy $4.99 and
      // the bot controls can say 'spending gold', even for a FREE owned item.
      // The Tips dialog occupies approximately y=35%-66% of the screen.
      val t=inside(text,screenshotW,screenshotH,
       .08f,.35f,.92f,.66f).lowercase(java.util.Locale.ROOT)""",
 "limit OCR words to owned-item dialog")

once(
 """      if(!correct||!greenButton){
       fail(s,"Owned 50-Energy Use confirmation unverified. "+
        "No Use or purchase confirmation pressed.")""",
 """      if(!correct||!greenButton){
       // Distinguish a failed text match from a failed green-button check,
       // so we can diagnose future failures from real-device recordings.
       val why=if(!correct)"dialog text missing or unexpected"
        else "green Use button not confirmed"
       fail(s,"Owned 50-Energy Use confirmation unverified ("+why+"). "+
        "No Use or purchase confirmation pressed.")""",
 "state which confirmation evidence failed")

# There must be no fallback to full-screen text and no weakening of
# purchase guards, click coordinates, or the green-button safeguard.
assert 'val t=text.text.lowercase' not in segment
assert 'val t=inside(text,screenshotW,screenshotH,' in segment
assert 'if(!correct||!greenButton)' in segment
assert '!t.contains("gold")' in segment
assert '!t.contains("buy")' in segment
assert 'tap(s,.50f,.589f,' in segment or 'tap(s,.50f,.591f,' in segment
s=s[:start]+segment+s[end:]
p.write_text(s,encoding="utf-8")
print("v0.92: owned 50-Energy confirmation reads modal only; free-use and gold guards preserved")
