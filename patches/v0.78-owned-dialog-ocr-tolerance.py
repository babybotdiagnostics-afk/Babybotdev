"""v0.78: tolerate OCR omissions in owned 50-Energy dialog while retaining safety guards."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text(encoding="utf-8")
old='''   val correct=t.contains("50 energy") &&
       t.contains("do you want to use") &&
       t.contains("item") && t.contains("tips") &&
       !t.contains("buy") && !t.contains("spend") &&
       !t.contains("gold")'''
new='''   // OCR may omit the small Tips title or the trailing word "item".
   // Require the specific 50-Energy use question and a green confirmation.
   val correct=t.contains("50 energy") &&
       (t.contains("do you want to use") ||
        (t.contains("boss") && t.contains("want to use"))) &&
       !t.contains("buy") && !t.contains("spend") &&
       !t.contains("gold")'''
assert s.count(old)==1
p.write_text(s.replace(old,new),encoding="utf-8")
