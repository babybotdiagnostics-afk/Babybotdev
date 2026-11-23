"""Build-time guards for both six-slot farms and ten-slot mercenary presets.

These are source-level regression checks, not proof of in-game recognition.
"""
from pathlib import Path

s = Path("v0.50/GamePresetRow.kt").read_text(encoding="utf-8")
assert "if(visible<8)" not in s, "Old fixed eight-preset requirement returned"
assert "number !in 1..10" in s, "Preset range validation missing"
assert "Layout(floatArrayOf(.237f,.324f,.411f,.499f,.587f,.675f),.264f,.296f,.037f)" in s, "Six-slot farm layout missing"
assert "Layout(columns,.343f,.371f,.031f)" in s, "Ten-slot layout missing"
assert "if(number>layout.xs.size)continue" in s, "Must reject absent preset slots"
assert "scores.take(number).any{it<=threshold}" in s, "Must reject missing or locked preceding slots"
assert "scores.takeWhile{it>threshold}.size" in s, "Contiguous visible preset check missing"
assert "contiguous<maxOf(2,number)" in s, "Requested slot must be in the contiguous visible row"
assert "val row=locate(frame,number)?:return null" in s, "Never tap an unrecognized row"
assert "row.layout.xs[number-1]*frame.width" in s, "Target must use detected layout"
print("Preset regression guards passed: six- and ten-slot layouts; absent slots refused")
