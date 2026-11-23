"""v0.79: trust positively verified game screens over ambiguous Energy detector.
The detector's UNKNOWN means insufficient visual evidence, not a proven
open inventory. Map/Search/Composer checks are independent positive evidence.
No payment logic is modified and no unverified screen gets a tap.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8")
old='''   if(energyState==EnergyScreenDetector.State.USE_50 ||
      energyState==EnergyScreenDetector.State.EMPTY_50 ||
      energyState==EnergyScreenDetector.State.UNKNOWN){'''
new='''   if(!map && !search && !composer &&
      (energyState==EnergyScreenDetector.State.USE_50 ||
       energyState==EnergyScreenDetector.State.EMPTY_50 ||
       energyState==EnergyScreenDetector.State.UNKNOWN)){'''
assert s.count(old)==1, "Post-energy screen reconciliation anchor missing"
s=s.replace(old,new)
p.write_text(s,encoding="utf-8")
print("v0.79: positive map/search/composer verification takes priority; no blind taps")
