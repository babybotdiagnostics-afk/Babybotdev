"""v0.76: recognize comma-formatted gold cost in primary OCR as well as crop OCR."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text(encoding="utf-8")
old='''val numbers=Regex("""(?<!\\d)\\d{1,5}(?!\\d)""").findAll(raw)
   .mapNotNull{it.value.toIntOrNull()}.toList()'''
new='''val numbers=Regex("""(?<!\\d)\\d{1,3}(?:,\\d{3})+|(?<!\\d)\\d{1,5}(?!\\d)""").findAll(raw)
   .mapNotNull{it.value.replace(",","").toIntOrNull()}.toList()'''
assert s.count(old)==1,s.count(old)
s=s.replace(old,new)
p.write_text(s,encoding="utf-8")
