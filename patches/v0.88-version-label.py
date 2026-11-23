"""v0.88: app header displays the actual build versionName.
Previous static BETA 0.28 caption persisted through v0.87 and
misled testers about which APK was installed.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text(encoding="utf-8")
old='''  title.text="BETA 0.28  •  PRIVATE TEST BUILD"'''
new='''  title.text="BETA "+BuildConfig.VERSION_NAME+"  •  PRIVATE TEST BUILD"'''
assert s.count(old)==1, "Missing stale beta version caption"
p.write_text(s.replace(old,new),encoding="utf-8")
print("v0.88: render installed versionName in main screen header")
