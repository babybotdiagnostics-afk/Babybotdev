"""v0.72: recognize the observed owned-item Tips confirmation.

The actual screen reads "Boss, do you want to use the 50 Energy item?"
with a green OK button centered at normalized (.50, .591).
Do not confuse this with the paid gold confirmation.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text(encoding="utf-8")
old='''   val correct=t.contains("50 energy") &&
       t.contains("use") && t.contains("using this") &&
       t.contains("currently") && !t.contains("spend") &&
       !t.contains("gold")'''
new='''   val correct=t.contains("50 energy") &&
       t.contains("do you want to use") &&
       t.contains("item") && t.contains("tips") &&
       !t.contains("buy") && !t.contains("spend") &&
       !t.contains("gold")'''
assert s.count(old)==1, "owned item OCR anchor changed"
s=s.replace(old,new)
old2='''   val y=(frame.height*.589f).toInt()'''
assert s.count(old2)==1
s=s.replace(old2,'''   val y=(frame.height*.591f).toInt()''')
p.write_text(s,encoding="utf-8")
print("v0.72: owned 50 Energy Tips confirmation matches observed game text")
