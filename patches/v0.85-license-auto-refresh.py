"""v0.85: automatically refresh a valid license periodically while either
automation is running. Refresh is asynchronous and never extends an old
offline certificate. A revoked license stops the next guarded game tick.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text(encoding="utf-8")
def once(old,new):
 global s
 assert s.count(old)==1,"Anchor missing: "+old[:80]
 s=s.replace(old,new)
once(''' @Volatile private var cachedUntilMs=0L''',
 ''' @Volatile private var cachedUntilMs=0L
 @Volatile private var nextRefreshAttemptMs=0L
 private fun opportunisticRefresh(ctx:Context,now:Long){
  if(now<nextRefreshAttemptMs)return
  nextRefreshAttemptMs=now+6L*60L*60L*1000L
  refresh(ctx){}
 }''')
once('''  if(now in 1 until cachedUntilMs)return true''',
 '''  if(now in 1 until cachedUntilMs){
   opportunisticRefresh(ctx,now)
   return true
  }''')
once('''   cachedUntilMs=minOf(now+30000L,expiry)
   true''',
 '''   cachedUntilMs=minOf(now+30000L,expiry)
   opportunisticRefresh(ctx,now)
   true''')
once('''    cachedUntilMs=0
    settings(context).edit().putString("cert",reply.toString()).apply()
    message(callback,if(allowed(context))''',
 '''    cachedUntilMs=0
    nextRefreshAttemptMs=System.currentTimeMillis()+6L*60L*60L*1000L
    settings(context).edit().putString("cert",reply.toString()).apply()
    message(callback,if(allowed(context))''')
p.write_text(s,encoding="utf-8")
print("v0.85: asynchronous 6h license refresh, original offline expiry retained")
