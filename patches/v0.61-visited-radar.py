"""Keep all radar-pin fragments from reopening already handled mission markers."""
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8")
old="if(dx*dx+dy*dy < Math.pow(w*.052,2))"
new="if(dx*dx+dy*dy < Math.pow(w*.073,2))"
assert s.count(old)==1,"expected one visited pin distance guard"
s=s.replace(old,new)
p.write_text(s,encoding="utf-8")
print("v0.61: suppress visited pieces of same radar marker for full session")
