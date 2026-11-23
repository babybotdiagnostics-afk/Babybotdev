"""v1.08: prevent a visible, playable Street Missions card from being
classified as VIP-locked due to unrelated OCR. Applied after v1.07.
Does not change paid shortcuts, Energy, troop presets, marching limits,
Mercenaries, licensing, or application update infrastructure.
"""
from pathlib import Path
import sys

root=Path(sys.argv[1])
vision=root/"app/src/main/java/com/styxy/bot/VisionEngine.java"
s=vision.read_text(encoding="utf-8")
old='''        if(all.contains("vip required") || all.contains("requires vip level")) {'''
new='''        // A normal Street Missions/Assistance Tasks card has priority over
        // stray VIP words elsewhere in Unity's OCR output. The screenshot
        // must independently show a real mission card (or its OCR text)
        // before considering the green Go. A genuinely restricted mission
        // with no usable Go remains unknown/paused, never paid-completed.
        if((all.contains("vip required") || all.contains("requires vip level"))
            && !mission) {'''
assert s.count(old)==1, f"VIP gate changed, found {s.count(old)}"
s=s.replace(old,new,1)
assert "StreetWarMissionCard.visible(frame)" in s, "Visual card recognition missing"
assert "StreetWarMissionCard.goTarget(frame)" in s, "Verified Go target missing"
assert 'Purchase dialog: no automated action' in s, "Purchase safety changed"
assert 'Kind.TAP_BACK' in s and 'Kind.TAP_GO' in s
vision.write_text(s,encoding="utf-8")
print("v1.08: valid Street Missions / Assistance Tasks card takes priority over stray VIP text")
