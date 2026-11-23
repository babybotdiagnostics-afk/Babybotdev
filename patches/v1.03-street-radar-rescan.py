"""v1.03: restore small gold Street War radar mission detection.
Recordings 21618/21619: radar stays visible and bot stops after a second
Collect All decision. Avoid repeated Collect All and scan for eligible pins.
No changes to Mercenaries, presets, purchase policy, or update mechanisms.
"""
from pathlib import Path
import sys
service,radar=map(Path,sys.argv[1:3])
s=service.read_text(encoding="utf-8")
r=radar.read_text(encoding="utf-8")
old='''   if(d.kind==VisionEngine.Kind.TAP_COLLECT && streetCollectionAttempted){
    pauseStreetWars()
    streetStatus("Collect All already used this run; no new collectable "+
     "missions confirmed. Stopped rather than opening completed tasks.")
    return
   }'''
new='''   if(d.kind==VisionEngine.Kind.TAP_COLLECT && streetCollectionAttempted){
    // The Collect All button remains visible even after its reward is taken.
    // Never press it twice. Briefly rescan for actual uncompleted radar pins,
    // then stop rather than looping on an always-visible green button.
    streetAllVisitedScans++
    if(streetAllVisitedScans>=3){
     pauseStreetWars()
     streetStatus("No fresh eligible Street War pins verified after reward collection. "+
      "Stopped without pressing Collect All twice.")
    }else{
     streetStatus("Rewards already collected. Rechecking live radar mission pins "+
      streetAllVisitedScans+"/3.")
     handler.postDelayed({streetWarTick(serial)},streetDelay(650L))
    }
    return
   }'''
assert s.count(old)==1,"v1.03 duplicate collection guard not found"
s=s.replace(old,new,1)
# Small gold diamonds in actual phone video are below the 40-pixel reduced
# image area required by the legacy classifier. Still require a gold color,
# compact bounding box, radar-ellipse position, and 2-frame tap verification.
old='''? (area >= 40 && bw >= 8 && bw <= 37 && bh >= 9 && bh <= 36)'''
new='''? (area >= 20 && bw >= 5 && bw <= 37 && bh >= 6 && bh <= 36)'''
assert r.count(old)==1,"v1.03 gold detector threshold not found"
r=r.replace(old,new,1)
service.write_text(s,encoding="utf-8")
radar.write_text(r,encoding="utf-8")
print("v1.03: recognize smaller gold mission markers, bounded safe rescan instead of duplicate Collect All")
