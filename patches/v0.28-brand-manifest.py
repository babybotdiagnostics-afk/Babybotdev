from pathlib import Path
import re,sys
p=Path(sys.argv[1]); s=p.read_text(encoding="utf-8")
match=re.search(r'<application\b[^>]*>',s)
if not match: raise ValueError("Android application element missing")
tag=match.group()
replacements={
 "android:label":'android:label="S̸͟͞T̸͟͞Y̸͟͞X͟͞YBOT Beta"',
 "android:icon":'android:icon="@drawable/styxy_beta_icon"',
 "android:roundIcon":'android:roundIcon="@drawable/styxy_beta_icon"'
}
for attr,value in replacements.items():
 pattern=re.compile(r'\b'+re.escape(attr)+r'="[^"]*"')
 if pattern.search(tag): tag=pattern.sub(lambda _:value,tag,count=1)
 else: tag=tag[:-1]+' '+value+'>'
s=s[:match.start()]+tag+s[match.end():]
p.write_text(s,encoding="utf-8")
