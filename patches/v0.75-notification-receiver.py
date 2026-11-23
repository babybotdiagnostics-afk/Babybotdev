"""v0.75 fix notification code receiver: this is the AccessibilityService."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text(encoding="utf-8")
old="service.getSystemService(android.content.Context.NOTIFICATION_SERVICE)"
new="this.getSystemService(android.content.Context.NOTIFICATION_SERVICE)"
assert s.count(old)==1
s=s.replace(old,new)
old="android.app.Notification.Builder(service,channelId)"
new="android.app.Notification.Builder(this,channelId)"
assert s.count(old)==1
s=s.replace(old,new)
p.write_text(s,encoding="utf-8")
