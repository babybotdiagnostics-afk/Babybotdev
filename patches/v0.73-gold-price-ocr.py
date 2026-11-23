"""v0.73: recognize comma-formatted gold cost on the orange buy button.

Observed screenshot: 38 cans / 7,600 gold. The earlier OCR regex treated
7,600 as two numbers and the crop ended before the bottom of the button.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text(encoding="utf-8")
old='''val price=try{zoomCrop(frame,.32f,.585f,.70f,.638f)}'''
new='''val price=try{zoomCrop(frame,.30f,.600f,.71f,.650f)}'''
assert s.count(old)==1
s=s.replace(old,new)
old='''val shown=Regex("""\\b\\d{1,5}\\b""").findAll(b.text)
        .mapNotNull{it.value.toIntOrNull()}.toList()
        .distinct().singleOrNull()'''
new='''val shown=Regex("""(?<!\\d)\\d{1,3}(?:,\\d{3})+|(?<!\\d)\\d{1,5}(?!\\d)""")
        .findAll(b.text).mapNotNull{
         it.value.replace(",","").toIntOrNull()
        }.filter{it%200==0}.distinct().singleOrNull()'''
assert s.count(old)==1
s=s.replace(old,new)
p.write_text(s,encoding="utf-8")
print("v0.73: price OCR crop covers orange button and accepts 7,600 / 8,000")
