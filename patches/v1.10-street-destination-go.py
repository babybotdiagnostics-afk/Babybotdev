"""v1.10: Recognize real second-stage green/red Street War destination Go.
Evidence: report 1793684528377 and video 21865.mp4 (Dark Neighborhood,
IRS Agent). Do not mistake a second Go for an unrelated city action.
Fail closed unless OCR and visual geometry verify the SAME stage card.
Preserve human-picked radar missions, paid shortcuts, five-march gating,
Mercenaries, licensing, signing, and updater configuration.
"""
from pathlib import Path
import sys
root=Path(sys.argv[1])
src=root/"app/src/main/java/com/styxy/bot"
service=src/"OneAttackService.kt"
vision=src/"VisionEngine.java"
s=service.read_text(encoding="utf-8")
v=vision.read_text(encoding="utf-8")

def one(data,old,new,label):
    n=data.count(old)
    assert n==1, f"v1.10 {label}: expected one anchor, got {n}"
    return data.replace(old,new,1)

# The secondary card can visually resemble a Street Missions dialog.
# Check specific destination proof BEFORE the generic first-stage route.
v=one(v,
    '        if(mission) {',
    '''        Rect verifiedDestination =
            StreetWarDestinationCard.verifiedGo(frame,all);
        if(verifiedDestination!=null)
            return Decision.tap(Kind.TAP_GO,verifiedDestination,
                "Verified Street War destination card Go");
        if(mission) {''',
    "route distinct second-stage red/green Go before general mission")

# v1.09 guarded against city 'Go', but only knew the older OCR route.
# The new independent visual+OCR route must pass the same two-stage gate.
s=one(s,
    '''   val confirmedSecondGo=streetSemiMissionChosen &&
    !streetSemiAwaitManual &&
    d.reason.startsWith("Recognized mission destination")''',
    '''   val confirmedSecondGo=streetSemiMissionChosen &&
    !streetSemiAwaitManual &&
    (d.reason.startsWith("Recognized mission destination") ||
     d.reason.startsWith("Verified Street War destination card"))''',
    "admit specifically verified second-stage Go")

# Dispatch only once per stage. A screenshot while the city is animating
# must not spend energy on the same second Go again.
s=one(s, ' private var streetSemiAuto=false',
    ' private var streetSemiSecondGoIssued=false\n private var streetSemiAuto=false',
    "second-stage duplicate guard")
s=one(s,
    '''  streetSemiRadarObserved=false
  streetSemiCardVerified=false''',
    '''  streetSemiRadarObserved=false
  streetSemiSecondGoIssued=false
  streetSemiCardVerified=false''',
    "reset stage on manual session start")
s=one(s,
    '''           streetSemiMissionChosen=false
           streetSemiGoTarget=null''',
    '''           streetSemiMissionChosen=false
           streetSemiSecondGoIssued=false
           streetSemiGoTarget=null''',
    "reset stage only after verified radar return")

s=one(s,
    '''   if(d.kind==VisionEngine.Kind.TAP_GO &&
      !confirmedFirstGo && !confirmedSecondGo){''',
    '''   if(d.kind==VisionEngine.Kind.TAP_GO &&
      confirmedSecondGo && streetSemiSecondGoIssued){
    streetHits=0;streetLastRect=null;streetLastKind=""
    streetSemiTrace("SECOND_STAGE_TRANSITION",
     "Destination Go already dispatched; waiting for scene to change.")
    streetStatus("SEMI-AUTO: waiting for destination Go to finish.")
    handler.postDelayed({streetWarTick(serial)},streetDelay(750L))
    return
   }
   if(d.kind==VisionEngine.Kind.TAP_GO &&
      !confirmedFirstGo && !confirmedSecondGo){''',
    "never repeat second Go while game transitions")
s=one(s,
    '''  val selectedSemiGo=if(streetSemiAuto &&
   d.kind==VisionEngine.Kind.TAP_GO && streetSemiAwaitManual)''',
    '''  if(streetSemiAuto &&
     d.kind==VisionEngine.Kind.TAP_GO &&
     streetSemiMissionChosen && !streetSemiAwaitManual &&
     (d.reason.startsWith("Recognized mission destination") ||
      d.reason.startsWith("Verified Street War destination card"))){
    streetSemiSecondGoIssued=true
    streetSemiTrace("SECOND_STAGE_GO",
     "Verified destination button tapped; awaiting city/radar transition.")
  }
  val selectedSemiGo=if(streetSemiAuto &&
   d.kind==VisionEngine.Kind.TAP_GO && streetSemiAwaitManual)''',
    "record a single second-stage dispatch")

assert "Purchase dialog: no automated action" in v
assert 'd.kind==VisionEngine.Kind.TAP_PIN ||' in s
assert 'd.kind==VisionEngine.Kind.TAP_COLLECT ||' in s
assert 'streetSemiCardVerified && streetSemiGoTarget!=null' in s
assert "streetSemiSecondGoIssued" in s
assert "StreetWarDestinationCard.verifiedGo(frame,all)" in v
vision.write_text(v,encoding="utf-8")
service.write_text(s,encoding="utf-8")
print("v1.10: second-stage green/red Go verified by destination OCR and visual button; duplicates suppressed")
