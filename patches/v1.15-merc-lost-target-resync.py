"""v1.15: Recover lost Mercenary target on a verified world map (stage 3 only).

Video evidence: 22353.mp4 and 22354.mp4. After the game's "target has
been lost" message, the world map returns while the bot is still waiting
for the troop composer. Never replay March or count a completed round.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8")

def once(old,new,label):
 global s
 assert s.count(old)==1, f"v1.15 {label}: expected 1 anchor, got {s.count(old)}"
 s=s.replace(old,new,1)

once(" private var mercGoRetryCount=0\n",
 " private var mercGoRetryCount=0\n"
 " private var mercLostMapStable=0\n"
 " private var mercLostMapRetries=0\n","map counters")
once("  completedRounds=0\n",
 "  completedRounds=0\n"
 "  mercLostMapStable=0\n"
 "  mercLostMapRetries=0\n","new run")
once("  completedRounds++\n",
 "  completedRounds++\n"
 "  mercLostMapStable=0\n"
 "  mercLostMapRetries=0\n","successful march")

begin=s.index(" private fun taughtStep(current:Int){")
end=s.index(" private fun deliverTaughtTap(current:Int){",begin)
body=s[begin:end]
anchor="    StaminaPopupDetector.State.NONE->{"
assert body.count(anchor)==1
recovery="""
     // Only at step 4/5, BEFORE a preset or March touch. Wait for the
     // completed Go transition and two consecutive live map screenshots.
     if(stage==3 && useAdaptiveTapFinder &&
        SystemClock.elapsedRealtime()-stageStartedAt>=1100L){
      val composer=try{StepScreenVerifier.troopComposerReady(frame)}
       catch(_:Exception){false}
      val target=try{StepScreenVerifier.check(frame,2,null,desiredPreset).ready}
       catch(_:Exception){false}
      val map=try{StepScreenVerifier.mapReady(frame)}
       catch(_:Exception){false}
      mercLostMapStable=if(map && !composer && !target)
       mercLostMapStable+1 else 0
      if(mercLostMapStable>=2){
       frame.recycle()
       mercLostMapStable=0
       if(mercLostMapRetries>=2){
        abortTaught("Mercenary target disappeared before troop setup " +
         "three times in one round; stopped to avoid a loop.")
       }else{
        mercLostMapRetries++
        stage=0
        stageStartedAt=SystemClock.elapsedRealtime()
        stableVisualHits=0
        mercUnreadyFrames=0
        visualMisses=0
        visualTapStep=-1
        visualTapBounds=null
        trackedX=-1f
        trackedY=-1f
        prePresetSignature=null
        presetGestureDeliveredAt=0L
        mercGoPopupStable=0
        MercenaryOpticalTuning.trace(this,"target-lost map resync " +
         mercLostMapRetries+"/2 round="+(completedRounds+1))
        report("Mercenary target disappeared before troop setup. " +
         "World map verified twice; retrying SAME round ("+
         mercLostMapRetries+"/2), no march sent.")
        handler.postDelayed({taughtStep(current)},mercPace(350L))
       }
       return@screenshotFrame
      }
     }else mercLostMapStable=0
"""
body=body.replace(anchor,anchor+recovery,1)
s=s[:begin]+body+s[end:]
assert s.count("World map verified twice; retrying SAME round")==1
assert s.count("mercLostMapRetries++")==1
assert "stage=0" in recovery
assert "completedRounds++" not in recovery
assert "deliverTaughtTap(" not in recovery
assert "dispatchGesture(" not in recovery
p.write_text(s,encoding="utf-8")
print("v1.15: recover verified lost-target map without a blind tap")
