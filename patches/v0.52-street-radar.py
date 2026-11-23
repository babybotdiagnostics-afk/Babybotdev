"""v0.52 Street War session routing and duplicate-mission isolation.
Applied after v0.50 Street Wars and v0.51 Mercenary fixes.

Video 20931.mp4 shows repeated radar visits, as well as distinct missions
of the same type and level being mislabeled as already dispatched.
Radar-icon history is now held for a whole START session by VisionEngine.
This patch resets that history on START and binds mission identity to its
last selected radar pin, not only type + level.
"""
from pathlib import Path
import sys

p=Path(sys.argv[1])
vision=Path(sys.argv[2]) if len(sys.argv)>2 else p.with_name("VisionEngine.java")
s=p.read_text(encoding="utf-8")
v=vision.read_text(encoding="utf-8")

def once(old,new,label):
 global s
 n=s.count(old)
 if n!=1:raise AssertionError(f"v0.52 {label}: expected one anchor, found {n}")
 s=s.replace(old,new)

once(
 " private var streetDuplicateBackAt=0L",
 """ private var streetDuplicateBackAt=0L
 // Distinguish two missions of the same type and level at different pins.
 private var streetLastPinKey="unknown"
 private var streetAllVisitedScans=0""",
 "street pin identity state"
)
once(
 "  streetActions=0\n  streetCollectionAttempted=false",
 """  streetActions=0
  // Old pins must stay excluded throughout one START session, but not
  // permanently across later manually restarted sessions.
  streetVision.resetVisitedPins()
  streetLastPinKey="unknown"
  streetAllVisitedScans=0
  streetCollectionAttempted=false""",
 "reset at new START only"
)
once(
 '  return "$type|$level"',
 '  return "$type|$level|$streetLastPinKey"',
 "avoid coalescing different missions of same type+level"
)
once(
 "      streetVision.recordPinTap(r)\n      streetCurrentMission=null",
 """      streetVision.recordPinTap(r)
      // Keep the radar position as part of the live mission identifier.
      // Snap to small cells to tolerate a few pixels of glowing-icon drift.
      streetLastPinKey=(r.centerX()*24/w).toString()+"-"+
       (r.centerY()*24/h).toString()
      streetCurrentMission=null""",
 "record visited radar position"
)
once(
 """   VisionEngine.Kind.HOLD->{
    streetHits=0""",
 """   VisionEngine.Kind.HOLD->{
    if(d.reason.startsWith("ALL_VISITED")){
     streetAllVisitedScans++
     if(streetAllVisitedScans>=3){
      pauseStreetWars()
      streetStatus("Every visible uncompleted pin was tried in this run. "+
       "Paused instead of revisiting completed/previously opened missions.")
      return
     }
    }else streetAllVisitedScans=0
    streetHits=0""",
 "finish when no fresh pins remain"
)
assert "streetVision.resetVisitedPins()" in s
assert 'return "$type|$level|$streetLastPinKey"' in s
assert 'd.reason.startsWith("ALL_VISITED")' in s
# v0.43 temporarily shortens cooldown to 5.5 seconds; override only
# AFTER its own anchored transformation has run. Keep each pin excluded
# until an explicit new Street War START calls resetVisitedPins().
old_cooldown='            recentlyTapped.removeIf(t -> now-t.at > 5500);'
if v.count(old_cooldown)!=1:
 raise AssertionError("v0.52 VisionEngine: expected post-v0.43 cooldown")
v=v.replace(old_cooldown,'''            // No time-based expiration during a running Street War session.
            // Already-handled pins can safely be retried only on next START.''')
assert 'public void resetVisitedPins()' in v
assert 'ALL_VISITED:' in v
p.write_text(s,encoding="utf-8")
vision.write_text(v,encoding="utf-8")
print("v0.52: Street Wars per-session pin memory + safe all-visited stop")
