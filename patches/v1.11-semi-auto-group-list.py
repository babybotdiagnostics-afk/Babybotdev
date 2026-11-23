"""v1.11: In Semi-Auto, grouped radar markers belong to the human.
One tap can open a list of several Street War missions; the bot must
never choose a row from that list. Only resume when the manually chosen
mission has its own verified Street Missions/Assistance Tasks detail card.
Full-auto keeps its existing grouped-mission routing unchanged.
"""
from pathlib import Path
import sys

root=Path(sys.argv[1])
service=root/"app/src/main/java/com/styxy/bot/OneAttackService.kt"
s=service.read_text(encoding="utf-8")

def once(old,new,label):
    global s
    n=s.count(old)
    assert n==1, "v1.11 %s: expected exactly one anchor, found %d"%(label,n)
    s=s.replace(old,new,1)

# v1.06 exempted TAP_MENU from the manual radar gate. That was precisely
# the bug: grouped pins display a list while the radar is still visible.
once(
"""   val manualGate=streetSemiRadarWaiting &&
    d.kind!=VisionEngine.Kind.TAP_MENU""",
"""   // A grouped radar marker can open a selectable mission LIST.
   // Semi-Auto never chooses a list row. Wait for a real detail card.
   val manualGate=streetSemiRadarWaiting""",
"do not exempt list selections from manual waiting")

# v1.09's extra list verification accidentally permitted the automatic
# list selection once an OCR row was visible. A valid OCR read is NOT user
# authorization to select that row.
once(
"""   if(streetSemiAwaitManual && d.kind==VisionEngine.Kind.TAP_MENU &&
      !streetSemiMenuVerified){""",
"""   if(d.kind==VisionEngine.Kind.TAP_MENU){
    // Never select grouped mission rows in Semi-Auto, even when OCR
    // recognizes them perfectly. The user chooses their own mission.
    streetSemiTrace("WAIT_FOR_GROUP_CHOICE",
     "Grouped mission list: choose one manually; waiting for details.")""",
"prohibit every automatic grouped-list tap")

# A grouped menu can contain an "Assistance Tasks" row and text
# elsewhere; require proper detailed-card cues, rather than the row alone.
once(
"""          val titleEvidence=cardText.contains("street missions") ||
           cardText.contains("assistance tasks") ||
           (cardText.contains("mission type") &&
            cardText.contains("potential reward"))""",
"""          val hasDetailFields=cardText.contains("mission type") &&
           cardText.contains("potential reward")
          val assistanceDetails=cardText.contains("assistance tasks") &&
           (cardText.contains("potential reward") ||
            cardText.contains("remaining rewards"))
          val titleEvidence=cardText.contains("street missions") ||
           hasDetailFields || assistanceDetails""",
"list title alone is not proof of a mission detail card")

# Preserve the existing first-stage verified Go gate and grouped-list
# unmodified for fully automatic Street Wars.
assert 'val manualGate=streetSemiRadarWaiting' in s
assert 'if(d.kind==VisionEngine.Kind.TAP_MENU){' in s
assert '"WAIT_FOR_GROUP_CHOICE"' in s
assert 'val hasDetailFields=' in s
assert 'streetSemiCardVerified && streetSemiGoTarget!=null' in s
assert 'streetSemiSecondGoIssued' in s
assert 'd.kind==VisionEngine.Kind.TAP_PIN ||' in s
assert 'd.kind==VisionEngine.Kind.TAP_COLLECT ||' in s
service.write_text(s,encoding="utf-8")
print("v1.11: Semi-Auto grouped list stays manual; only verified detail cards trigger Go")
