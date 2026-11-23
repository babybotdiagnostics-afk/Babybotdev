"""v0.63: Increase the scheduled action rate of ALL Mercenary speed modes
by another 50% relative to v0.62, including Conservative.

A 1.5x ACTION RATE means delay * 2/3, not delay * 1/2.
Keep screenshot rate-limit backoff, march-slot waits, visual confirmations,
touch dwell and energy purchase limits untouched.
"""
from pathlib import Path
import sys

service = Path(sys.argv[1])
source = service.read_text(encoding="utf-8")
old = ''' private fun mercPace(delayMs:Long):Long =
  (if(mercConservative) delayMs*8L/13L
   else delayMs*20L/39L).coerceAtLeast(10L)'''
new = ''' private fun mercPace(delayMs:Long):Long =
  (if(mercConservative) delayMs*16L/39L
   else delayMs*40L/117L).coerceAtLeast(10L)'''
assert source.count(old) == 1, "v0.63: Mercenary pace anchor missing or duplicated"
assert "mercPace(leadIn)" in source and "mercPace(betweenSteps)" in source
assert "else mercPace(when(taughtSpeed)" in source
assert "handler.postDelayed({taughtStep(current)},3000L)" in source
service.write_text(source.replace(old, new), encoding="utf-8")
print("v0.63: +50% scheduled Mercenary rate in every mode, including Conservative")
