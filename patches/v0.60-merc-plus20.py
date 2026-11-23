"""v0.60: +20% Mercenary action rate for Slow/Average/Fast/Turbo ONLY.

Conservative still uses exactly v0.58's prior 8/13 duration scaling.
Speed up scheduled delays by 5/6, not a flat 20% duration cut.
Existing checks, gesture dwell and march waits remain unchanged.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8")
old=''' private fun mercPace(delayMs:Long):Long =
  (delayMs*8L/13L).coerceAtLeast(10L)'''
new=''' private fun mercPace(delayMs:Long):Long =
  (if(mercConservative) delayMs*8L/13L
   else delayMs*20L/39L).coerceAtLeast(10L)'''
assert s.count(old)==1, "v0.60 Mercenary timing anchor changed"
s=s.replace(old,new)
assert "mercConservative" in s
p.write_text(s,encoding="utf-8")
print("v0.60: +20% scheduled Mercenary rate, unchanged Conservative rate")
