"""v1.09: Semi-Auto Street Wars must observe the radar and a real user-opened
mission card before pressing Go. Fixes false-Go navigation to the mansion
reported in 21859.mp4 and diagnostic report 1793682520903.

Fail closed on unrecognized city/overlay screens. Do not alter full-auto
Street Wars, Mercenaries, purchasing, licensing, or APK signing.
"""
from pathlib import Path
import sys

root=Path(sys.argv[1])
service=root/"app/src/main/java/com/styxy/bot/OneAttackService.kt"
s=service.read_text(encoding="utf-8")

def once(old,new,label):
    global s
    n=s.count(old)
    assert n==1, f"v1.09 {label}: expected one anchor, found {n}"
    s=s.replace(old,new,1)

once(
 " private var streetSemiAuto=false",
 """ private var streetSemiRadarObserved=false
 private var streetSemiCardVerified=false
 private var streetSemiMenuVerified=false
 private var streetSemiGoTarget:Rect?=null
 private var streetSemiAuto=false""",
 "add proof-of-radar and proof-of-card state")

once(
 """  streetSemiAuto=semi
  streetSemiAwaitManual=true""",
 """  streetSemiAuto=semi
  streetSemiRadarObserved=false
  streetSemiCardVerified=false
  streetSemiMenuVerified=false
  streetSemiGoTarget=null
  streetSemiAwaitManual=true""",
 "reset proof on every new session")

# Passively observe real radar frames. Do not skip OCR: mission submenus
# appear over the radar and still need their own text recognition.
anchor="   if(!streetSemiAuto && StreetWarRadarScreen.isRadar(frame) &&"
replacement="""   if(streetSemiAuto && StreetWarRadarScreen.isRadar(frame)){
    streetSemiRadarObserved=true
   }
"""+anchor
once(anchor,replacement,"observe radar without swallowing mission submenu")

# A city's random Go label, red panels, and green icons do NOT prove a
# user-selected Street Missions card. Require the game's unique OCR label
# AND the visually matched green card Go in the same screenshot.
anchor="""         val decision=streetVision.decide(ocr,frame,true,count)"""
replacement="""         if(streetSemiAuto){
          val cardText=ocr.text.lowercase(java.util.Locale.ROOT)
          val titleEvidence=cardText.contains("street missions") ||
           cardText.contains("assistance tasks") ||
           (cardText.contains("mission type") &&
            cardText.contains("potential reward"))
          val verifiedGo=if(streetSemiRadarObserved && titleEvidence)
           StreetWarMissionCard.goTarget(frame) else null
          streetSemiMenuVerified=streetSemiRadarObserved &&
           StreetWarRadarScreen.isRadar(frame) &&
           verifiedGo==null &&
           (cardText.contains("recruit crew") ||
            cardText.contains("protection fees") ||
            cardText.contains("street trading") ||
            cardText.contains("eliminate street") ||
            cardText.contains("assistance tasks"))
          streetSemiCardVerified=streetSemiAwaitManual &&
           verifiedGo!=null
          streetSemiGoTarget=if(streetSemiCardVerified)
           Rect(verifiedGo!!) else null
          // A successful city launcher isn't enough: only a positively
          // observed plain radar can re-arm the next manual selection.
          if(streetSemiRadarObserved &&
             StreetWarRadarScreen.isRadar(frame) &&
             !titleEvidence && !streetSemiMenuVerified &&
             !streetSemiCardVerified){
           streetSemiAwaitManual=true
           streetSemiMissionChosen=false
           streetSemiGoTarget=null
          }
          if(!streetSemiRadarObserved){
           streetSemiTrace("RADAR_REQUIRED",
            "Open the Street War radar first. No city navigation.")
          }else if(streetSemiCardVerified){
           streetSemiTrace("MANUAL_CARD_CONFIRMED",
            "Your selected mission card and its Go button are visible.")
          }
         }
"""+anchor
once(anchor,replacement,"verify selected card and actual Go rectangle")

# Intercept ALL actions before either the old semi gate or the shared
# two-frame gesture verifier can tap something on the wrong screen.
anchor="""  if(streetSemiAuto){
   // Radar pin selection and reward collection always belong to the user."""
replacement="""  if(streetSemiAuto){
   if(!streetSemiRadarObserved && !streetSemiMissionChosen){
    streetHits=0;streetLastRect=null;streetLastKind=""
    streetStatus("SEMI-AUTO: open Street War radar manually; no city taps.")
    handler.postDelayed({streetWarTick(serial)},streetDelay(850L))
    return
   }
   val confirmedFirstGo=streetSemiAwaitManual &&
    streetSemiCardVerified && streetSemiGoTarget!=null
   val confirmedSecondGo=streetSemiMissionChosen &&
    !streetSemiAwaitManual &&
    d.reason.startsWith("Recognized mission destination")
   if(d.kind==VisionEngine.Kind.TAP_GO &&
      !confirmedFirstGo && !confirmedSecondGo){
    streetHits=0;streetLastRect=null;streetLastKind=""
    streetSemiTrace("REJECT_UNVERIFIED_GO",
     "Ignored Go without a newly verified user-selected mission card.")
    streetStatus("SEMI-AUTO: waiting for an actual mission card, not a city Go.")
    handler.postDelayed({streetWarTick(serial)},streetDelay(750L))
    return
   }
   if(streetSemiAwaitManual && d.kind==VisionEngine.Kind.TAP_MENU &&
      !streetSemiMenuVerified){
    // A menu is never proof of a manual pin when the bot is on the city
    // or on a stale/unrecognized radar. User can choose the whole mission.
    streetHits=0;streetLastRect=null;streetLastKind=""
    streetStatus("SEMI-AUTO: select a mission on the radar manually.")
    handler.postDelayed({streetWarTick(serial)},streetDelay(800L))
    return
   }
   // Radar pin selection and reward collection always belong to the user."""
once(anchor,replacement,"fail closed before every unverified semi-auto action")

# Keep the visually confirmed Go rectangle before changing semi-auto phase.
# Later routing guards mutate the phase flag, so capture first and pass it
# into the existing streetTap call rather than guessing a different OCR Go.
anchor="""  if(streetSemiAuto &&
     (d.kind==VisionEngine.Kind.TAP_MENU ||
      d.kind==VisionEngine.Kind.TAP_GO ||
      d.kind==VisionEngine.Kind.TAP_ATTACK ||
      d.kind==VisionEngine.Kind.TAP_ASSIST)){"""
replacement="""  val selectedSemiGo=if(streetSemiAuto &&
   d.kind==VisionEngine.Kind.TAP_GO && streetSemiAwaitManual)
   streetSemiGoTarget else null
"""+anchor
once(anchor,replacement,"cache actual mission Go before changing phase")
once("  streetTap(r,d.kind,serial,w,h)",
     "  streetTap(selectedSemiGo?:r,d.kind,serial,w,h)",
     "never use unrelated city Go rectangle")

# A radar submenu row is a navigational step, not a completed mission.
# It must not turn off the initial mission-card requirement.
once("  if(streetSemiAuto &&\n     (d.kind==VisionEngine.Kind.TAP_MENU ||\n      d.kind==VisionEngine.Kind.TAP_GO ||\n      d.kind==VisionEngine.Kind.TAP_ATTACK ||\n      d.kind==VisionEngine.Kind.TAP_ASSIST)){","  if(streetSemiAuto &&\n     (d.kind==VisionEngine.Kind.TAP_GO ||\n      d.kind==VisionEngine.Kind.TAP_ATTACK ||\n      d.kind==VisionEngine.Kind.TAP_ASSIST)){","do not mark menu as a dispatched mission")

# After a successful Go, forget this card so it cannot be tapped a second
# time when the game is transitioning to the mansion or city view.
anchor="""   streetSemiMissionChosen=true
   streetSemiAwaitManual=false
   streetSemiTrace("MISSION_ACTION_"+d.kind.name,"""
replacement="""   streetSemiMissionChosen=true
   streetSemiAwaitManual=false
   if(d.kind==VisionEngine.Kind.TAP_GO){
    streetSemiCardVerified=false
    streetSemiGoTarget=null
   }
   streetSemiTrace("MISSION_ACTION_"+d.kind.name,"""
once(anchor,replacement,"invalidate Go proof after dispatch")

# The old code assumed pressing the city launcher meant radar had reopened.
# Only the next positively recognized radar frame can reset the manual gate.
anchor="""      streetSemiAwaitManual=true
      streetSemiTrace("RADAR_REOPENED",
       "Returning to user-controlled radar mission selection")"""
replacement="""      streetSemiTrace("RADAR_REOPEN_REQUESTED",
       "Waiting for verified radar before accepting another mission")"""
once(anchor,replacement,"verify radar rather than trusting launch tap")

assert "streetSemiRadarObserved=false" in s
assert "StreetWarMissionCard.goTarget(frame)" in s
assert "Ignored Go without a newly verified user-selected mission card." in s
assert "d.kind==VisionEngine.Kind.TAP_PIN ||" in s
assert "d.kind==VisionEngine.Kind.TAP_COLLECT ||" in s
service.write_text(s,encoding="utf-8")
print("v1.09: semi-auto won't tap city Go or leave radar without a verified manual mission")
