from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8")
needle=" private fun streetTap(r:Rect,kind:VisionEngine.Kind,serial:Int,w:Int,h:Int){"
assert s.count(needle)==2, "Expected outer Street War handler and one duplicate declaration"
first=s.index(needle)
second=s.index(needle,first+len(needle))
s=s[:second]+s[second:].replace(needle,"",1)
assert s.count(needle)==1
p.write_text(s,encoding="utf-8")
print("Removed duplicate nested declaration, preserving the existing tap handler")
