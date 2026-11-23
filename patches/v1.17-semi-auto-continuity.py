"""v1.17: Semi-Auto Street Wars mission continuity and responsive manual polling.

Reported from phone recordings 22428.mp4 and 30225.mp4.
A visually verified card may be readable even when ML Kit misses its heading.
More importantly, radar graphics behind a transition must not clear the
selected mission before a march gesture has completed.

Does not touch full-auto routing, Mercenaries, energy/gold consent,
presets, signing, licensing, or update publication.
"""
from pathlib import Path
import sys

root = Path(sys.argv[1])
service = root / "app/src/main/java/com/styxy/bot/OneAttackService.kt"
s = service.read_text(encoding="utf-8")

def once(old, new, label):
    global s
    count = s.count(old)
    assert count == 1, f"v1.17 {label}: expected one anchor, found {count}"
    s = s.replace(old, new, 1)

# A completed Attack/Assist touch can re-arm immediately on a real radar.
# If Go returns directly to radar with no march, require several stable bare
# radar frames and a grace period; do not claim the mission was completed.
once(
    " private var streetSemiAuto=false",
    " private var streetSemiReturningFromMarch=false\n private var streetSemiBareRadarHits=0\n private var streetSemiLastGoAt=0L\n private var streetSemiAuto=false",
    "march-return state"
)
once(
    "  streetSemiAuto=semi\n  streetSemiRadarObserved=false",
    "  streetSemiAuto=semi\n  streetSemiReturningFromMarch=false\n  streetSemiBareRadarHits=0\n  streetSemiLastGoAt=0L\n  streetSemiRadarObserved=false",
    "reset on new session"
)

# Preserve the existing visual-card geometry proof; let that strong proof
# substitute when the OCR header is missing, still requiring the user to
# have visited the radar and the actual live Go button to be detected.
once(
    """          val verifiedGo=if(streetSemiRadarObserved && titleEvidence)
           StreetWarMissionCard.goTarget(frame) else null""",
    """          val visualDetailCard=StreetWarMissionCard.visible(frame)
          val verifiedGo=if(streetSemiRadarObserved &&
           (titleEvidence || visualDetailCard))
           StreetWarMissionCard.goTarget(frame) else null""",
    "visually verified first-stage card fallback"
)

# Previous code threw away the selected mission whenever an image still
# resembled radar, including while a destination modal was loading.
# Require a completed march tap AND bare radar, or a stable multi-frame
# direct-radar return after Go with a grace period.
once(
    """          if(streetSemiRadarObserved &&
             StreetWarRadarScreen.isRadar(frame) &&
             !titleEvidence && !streetSemiMenuVerified &&
             !streetSemiCardVerified){""",
    """          val bareRadar=StreetWarRadarScreen.isRadar(frame) &&
           !visualDetailCard && !titleEvidence &&
           !streetSemiMenuVerified && !streetSemiCardVerified
          streetSemiBareRadarHits=if(bareRadar && streetSemiMissionChosen)
           (streetSemiBareRadarHits+1).coerceAtMost(4) else 0
          val unverifiedReturn=streetSemiMissionChosen &&
           streetSemiLastGoAt>0L &&
           SystemClock.elapsedRealtime()-streetSemiLastGoAt>=3500L &&
           streetSemiBareRadarHits>=3
          if(streetSemiRadarObserved && bareRadar &&
           (streetSemiReturningFromMarch || unverifiedReturn)){""",
    "do not drop mission during transitions"
)
once(
    """           streetSemiMissionChosen=false
           streetSemiSecondGoIssued=false
           streetSemiGoTarget=null""",
    """           val hadMarchTap=streetSemiReturningFromMarch
           streetSemiMissionChosen=false
           streetSemiSecondGoIssued=false
           streetSemiReturningFromMarch=false
           streetSemiBareRadarHits=0
           streetSemiLastGoAt=0L
           streetSemiGoTarget=null
           streetSemiTrace(
            if(hadMarchTap) "RADAR_READY_FOR_MANUAL_PICK"
             else "RADAR_RETURN_UNVERIFIED",
            if(hadMarchTap) "Attack/Assist tap submitted; radar ready for your next mission."
             else "Returned to radar after Go without a verified march; choose again.")""",
    "confirm radar before next mission"
)

# Count a completed first- or second-stage Go as a potential transition,
# not a completed mission. This is only used for the stable-radar fallback.
once(
    """     if(streetSemiAuto && kind==VisionEngine.Kind.TAP_REOPEN){""",
    """     if(streetSemiAuto && kind==VisionEngine.Kind.TAP_GO){
      streetSemiLastGoAt=SystemClock.elapsedRealtime()
      streetSemiBareRadarHits=0
     }
     if(streetSemiAuto && kind==VisionEngine.Kind.TAP_REOPEN){""",
    "remember completed Go transition"
)

# A completed Android gesture indicates a submitted touch, not necessarily
# that the game accepted a march. The next verified radar frame establishes
# the return to the mission picker.
once(
    """     if(streetSemiAuto && (kind==VisionEngine.Kind.TAP_ATTACK ||
       kind==VisionEngine.Kind.TAP_ASSIST)){
      streetSemiTrace("MARCH_SENT",
       "Automated march dispatched; returning to radar")
     }""",
    """     if(streetSemiAuto && (kind==VisionEngine.Kind.TAP_ATTACK ||
       kind==VisionEngine.Kind.TAP_ASSIST)){
      streetSemiReturningFromMarch=true
      streetSemiTrace("MARCH_TAP_SUBMITTED",
       "Attack/Assist gesture completed; verifying return to radar")
     }""",
    "mark completed Attack/Assist gesture"
)

# Waiting for the human to choose a pin needs fast observation, not a
# 950ms timeout plus screenshot/OCR overhead on every try. No taps are
# emitted by this polling path; normal two-frame tap verification remains.
once(
    'handler.postDelayed({streetWarTick(serial)},streetDelay(950L))',
    'handler.postDelayed({streetWarTick(serial)},streetDelay(300L))',
    "responsive manual radar observation"
)
once(
    """    streetStatus("SEMI-AUTO: waiting for an actual mission card, not a city Go.")
    handler.postDelayed({streetWarTick(serial)},streetDelay(750L))""",
    """    streetStatus("SEMI-AUTO: waiting for an actual mission card, not a city Go.")
    handler.postDelayed({streetWarTick(serial)},streetDelay(330L))""",
    "responsive first-Go rejection polling"
)

assert "streetSemiReturningFromMarch=true" in s
assert "streetSemiBareRadarHits>=3" in s
assert "RADAR_RETURN_UNVERIFIED" in s
assert "visualDetailCard=StreetWarMissionCard.visible(frame)" in s
assert 'd.kind==VisionEngine.Kind.TAP_PIN ||' in s
assert 'd.kind==VisionEngine.Kind.TAP_COLLECT ||' in s
assert "streetSemiSecondGoIssued" in s
service.write_text(s, encoding="utf-8")
print("v1.17: visual card fallback, guarded direct radar return, faster passive polling")
