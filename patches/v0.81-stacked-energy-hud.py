"""v0.81: HUD OCR must allow stacked Energy >999 after bulk purchases.
Previous verification permitted only 1-3 digits and 0-100 Energy, so any
40-can purchase (>2000 Energy) could NEVER verify from its zoomed HUD.
Still requires exact /100 HUD format and energy >= before + 50*quantity.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text(encoding="utf-8")
old='''      val values=Regex("""(?<!\\d)(\\d{1,3})/100(?!\\d)""")
       .findAll(compact).mapNotNull{
        it.groupValues[1].toIntOrNull()
       }.filter{it in 0..100}.toList()'''
new='''      val values=Regex("""(?<!\\d)(\\d{1,5})/100(?!\\d)""")
       .findAll(compact).mapNotNull{
        it.groupValues[1].toIntOrNull()
       }.filter{it in 0..50000}.toList()'''
assert s.count(old)==1, "Zoomed Energy HUD OCR anchor changed"
p.write_text(s.replace(old,new),encoding="utf-8")
print("v0.81: stacked Energy HUD supports up to five digits after bulk purchase")
