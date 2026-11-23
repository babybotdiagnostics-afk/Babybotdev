"""v0.86: recover after a paid Energy popup closes into a verified map,
even if the Energy detector reports UNKNOWN. Allow at most two checked
Back actions through layered inventory pages; no blind gold taps.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text(encoding="utf-8")
old='''   val onMap=if(state==EnergyScreenDetector.State.NOT_ENERGY)
    try{StepScreenVerifier.mapReady(frame)}catch(_:Exception){false}
    else false'''
new='''   val onMap=try{StepScreenVerifier.mapReady(frame)}
    catch(_:Exception){false}'''
assert s.count(old)==1,"map verification anchor mismatch"
s=s.replace(old,new)
old='''   if(state==EnergyScreenDetector.State.NOT_ENERGY){
    // A modal overlay is NOT the energy inventory's departure.'''
new='''   if(state==EnergyScreenDetector.State.NOT_ENERGY ||
      (state==EnergyScreenDetector.State.UNKNOWN && onMap)){
    // A positively verified map overrides ambiguous Energy classification.
    // A modal overlay is NOT the energy inventory's departure.'''
assert s.count(old)==1,"post-energy map transition anchor mismatch"
s=s.replace(old,new)
# v0.59 already increased the allowed Back count to 2.
assert "backs>=2" in s, "Existing two-step exit guard missing"
p.write_text(s,encoding="utf-8")
print("v0.86: map reconciliation plus at most two checked inventory exits")
