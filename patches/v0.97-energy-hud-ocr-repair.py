#!/usr/bin/env python3
"""v0.97: Repair 50-Energy purchase gate when HUD OCR fragments the balance.

Only use an observed energy ratio from the HUD (or explicitly labeled Energy
line); never infer low energy from an empty inventory and never bypass gold
consent, verified price/quantity, or session spending limits.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8")
start=s.index(" private fun energyTotal(text:Text,w:Int,h:Int):Int?{")
end=s.index("\n private fun purchaseDialog(",start)
replacement=r''' private fun energyTotal(text:Text,w:Int,h:Int):Int?{
  if(w<=0||h<=0)return null
  // The game's energy label and ratio may be separate OCR elements,
  // and recent displays omit the colon or insert spaces around '/'.
  val all=text.text.lowercase(java.util.Locale.ROOT)
   .replace(",","").replace(Regex("""\s+""")," ")
  val labeled=Regex("""\benergy\s*:?\s*(\d{1,5})\s*/\s*100\b""")
   .findAll(all).mapNotNull{it.groupValues[1].toIntOrNull()}
   .filter{it in 0..50000}.distinct().toList()
  if(labeled.size==1)return labeled[0]
  if(labeled.size>1)return null

  // Read only the top-screen energy HUD. Never accept a ratio from the
  // inventory, troop dialog, mission counts or purchase confirmation.
  // Unity/Android scaling moves the HUD, hence the slightly wider band.
  val hud=mutableListOf<Pair<Int,String>>()
  for(block in text.textBlocks)for(line in block.lines){
   val b=line.boundingBox?:continue
   val x=b.centerX()/w.toFloat()
   val y=b.centerY()/h.toFloat()
   if(x in .18f.. .85f && y in .050f.. .195f)
    hud.add(Pair(b.left,line.text))
  }
  val raw=hud.sortedBy{it.first}.joinToString(" "){it.second}
   .lowercase(java.util.Locale.ROOT)
   .replace(",","").replace(Regex("""\s+"""),"")
  val values=Regex("""(?<!\d)(\d{1,5})/100(?!\d)""")
   .findAll(raw).mapNotNull{it.groupValues[1].toIntOrNull()}
   .filter{it in 0..50000}.distinct().toList()
  return values.singleOrNull()
 }'''
s=s[:start]+replacement+s[end:]
assert s.count("Energy balance unreadable; automatic purchase refused.")==1
assert "remaining>=s.minimumEnergyRequired" in s
assert "confirmationTapSent" in s
p.write_text(s,encoding="utf-8")
print("v0.97: recognize fragmented Energy HUD OCR without bypassing payment safeguards")
