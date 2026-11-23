"""v0.50: repair Mercenary preset regression shown in 20921.mp4.

After v0.49, the live detector searched for a six-item row at 26-29%
height. The user's actual Attack screen has ten numbered presets at
approximately 35.6% height, so optical mode always aborts at step 4/5.

The new row detector is copied in by the workflow. Keep refusal to tap
an unrecognized row, and never use the old unrelated portrait template.
Restore positive confirmation by a successful tap to the verified numbered
icon, with a verified green Attack composer after the tap. The game's
preset highlight is not consistently persistent on the supplied screen.
"""
from pathlib import Path
import sys

verifier = Path(sys.argv[1])
s = verifier.read_text(encoding="utf-8")

def once(old,new,label):
    global s
    n=s.count(old)
    if n!=1:
        raise AssertionError(f"v0.50 {label}: expected one anchor, found {n}")
    s=s.replace(old,new)

once(
    "val presetEvidence=selected",
    """// v0.50: stage 3 locates the actual numbered preset icon in two
    // screenshots, then Android confirms delivery of that exact touch.
    // Some valid presets never show a persistent distinct halo, so a
    // halo-only gate freezes every subsequent March on those accounts.
    // Still require the numbered row and green Attack screen to be visible.
    val verifiedRow=GamePresetRow.target(frame,preset)!=null
    val presetEvidence=selected ||
     (verifiedRow && (formationChanged || presetGestureDelivered))""",
    "confirm verified numbered-icon tap"
)
once(
    '''else if(presetGestureDelivered&&!selected)
       "preset tap delivered but correct icon NOT highlighted; refusing to attack"''',
    '''else if(presetGestureDelivered&&!selected)
       "Numbered preset "+preset+" tap delivered; verifying green Attack screen"''',
    "do not misdiagnose legitimate no-halo selection"
)

assert "val verifiedRow=GamePresetRow.target(frame,preset)!=null" in s
assert "(verifiedRow && (formationChanged || presetGestureDelivered))" in s
verifier.write_text(s,encoding="utf-8")
print("v0.50: restored live ten-preset row and verified gesture/composer gate")
