"""v1.13: Recover the Mercenary Go -> troop composer transition seen in 21962.mp4.

At round 17 the first red Go gesture completed, but the Dune Bruiser Go
dialog remained on screen. The state machine advanced to step 4 and exhausted
its unfamiliar-screen counter while the same valid Go control was still visible.

Only optical Mercenary mode is affected. Two independent, visually verified
target-popup frames must agree after the transition grace period. Re-enter the
existing stage-3 Go detector exactly once; never tap cached coordinates, skip
troop/preset checks, retry final March, or alter Street Wars or purchases.
"""
from pathlib import Path
import sys

service = Path(sys.argv[1])
s = service.read_text(encoding="utf-8")

def once(old, new, why):
    global s
    count = s.count(old)
    assert count == 1, f"v1.13 {why}: expected one anchor, found {count}"
    s = s.replace(old, new, 1)

once(
    " private var visualMisses=0\n",
    " private var visualMisses=0\n"
    " private var mercGoRetryCount=0\n"
    " private var mercGoPopupStable=0\n",
    "per-round recovery counters"
)

# Add this only to the Mercenary taughtStep loop, not to Street Wars
# or the after-March popup checker.
begin = s.index(" private fun taughtStep(current:Int){")
end = s.index(" private fun deliverTaughtTap(current:Int){", begin)
body = s[begin:end]
assert body.count("  if(stage !in 0..4){") == 1
body = body.replace(
    "  if(stage !in 0..4){",
    """  // Every new round passes stage 0/1. A stage-2 Go retry stays in
  // the same round and cannot reset its one-retry allowance.
  if(stage<=1){
   mercGoRetryCount=0
   mercGoPopupStable=0
  }
  if(stage !in 0..4){""",
    1
)
anchor = "    StaminaPopupDetector.State.NONE->{"
assert body.count(anchor) == 1
recovery = """
     // A completed Android gesture means the touch was delivered, NOT that
     // Mafia City navigated. In the supplied video the red Dune Bruiser Go
     // modal is STILL visible at stage 3 (UI step 4 of 5). Recover only
     // after two separate verified screenshots and a transition grace time.
     if(stage==3 && useAdaptiveTapFinder &&
        SystemClock.elapsedRealtime()-stageStartedAt>=1100L &&
        !StepScreenVerifier.troopComposerReady(frame)){
      val sameGoPopup=try{
       StepScreenVerifier.check(frame,2,null,desiredPreset).ready
      }catch(_:Exception){false}
      mercGoPopupStable=if(sameGoPopup)mercGoPopupStable+1 else 0
      if(mercGoPopupStable>=2){
       frame.recycle()
       mercGoPopupStable=0
       stableVisualHits=0
       trackedX=-1f
       trackedY=-1f
       visualTapStep=-1
       if(mercGoRetryCount>=1){
        abortTaught("Mercenary target Go remained visible after one " +
         "verified retry. Stopped without repeating or guessing a tap.")
       }else{
        mercGoRetryCount++
        stage=2
        stageStartedAt=SystemClock.elapsedRealtime()
        report("Mercenary Go dialog persisted after delivered touch. " +
         "Rechecking the live red Go button once (2 matching screenshots).")
        handler.postDelayed({taughtStep(current)},mercPace(180L))
       }
       return@screenshotFrame
      }
     }else if(stage==3){
      mercGoPopupStable=0
     }
"""
body = body.replace(anchor, anchor + recovery, 1)
s = s[:begin] + body + s[end:]

assert s.count("Mercenary Go dialog persisted after delivered touch.") == 1
assert "if(stage==3 && useAdaptiveTapFinder &&" in s
assert "mercGoPopupStable>=2" in s
assert "mercGoRetryCount>=1" in s
assert "stage=2" in body
assert "StepScreenVerifier.check(frame,2,null,desiredPreset).ready" in body
assert "if(stage<=1)" in body
assert "private fun deliverTaughtTap" in s
service.write_text(s, encoding="utf-8")
print("v1.13 Mercenary Go-transition single retry installed; no other mode changed")
