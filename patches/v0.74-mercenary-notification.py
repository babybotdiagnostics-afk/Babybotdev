"""v0.74: notify when game explicitly reports zero remaining Mercenaries."""
from pathlib import Path
import sys
service,manifest=map(Path,sys.argv[1:])
s=service.read_text(encoding="utf-8")
old='''        finishTaught("200 Mercenaries already completed today "+
         "(game reports zero remaining). AUTO-FINISH stopped.")'''
new='''        notifyMercenaryDailyCap()
        finishTaught("200 Mercenaries already completed today "+
         "(game reports zero remaining). AUTO-FINISH stopped.")'''
assert s.count(old)==1
s=s.replace(old,new)
anchor=''' private fun handleMercEnergyScreen('''
assert s.count(anchor)==1
helper=''' private var mercDailyCapNotified=false
 private fun notifyMercenaryDailyCap(){
  if(mercDailyCapNotified)return
  mercDailyCapNotified=true
  try{
   val manager=service.getSystemService(android.content.Context.NOTIFICATION_SERVICE)
    as android.app.NotificationManager
   val channelId="styxy_mercenary_complete"
   if(android.os.Build.VERSION.SDK_INT>=26){
    manager.createNotificationChannel(android.app.NotificationChannel(
     channelId,"Mercenary completion",android.app.NotificationManager.IMPORTANCE_DEFAULT))
   }
   val notification=android.app.Notification.Builder(service,channelId)
    .setSmallIcon(android.R.drawable.stat_notify_more)
    .setContentTitle("STYXYBOT: Mercenaries complete")
    .setContentText("Today's remaining kills: 0. Auto-Finish stopped.")
    .setAutoCancel(true).build()
   manager.notify(200,notification)
  }catch(_:Exception){
   report("Daily cap reached; Android notification unavailable.")
  }
 }
'''
s=s.replace(anchor,helper+anchor)
service.write_text(s,encoding="utf-8")
m=manifest.read_text(encoding="utf-8")
permission='<uses-permission android:name="android.permission.POST_NOTIFICATIONS" />'
if permission not in m:
 assert '<application' in m
 m=m.replace('<application',permission+'\n    <application',1)
manifest.write_text(m,encoding="utf-8")
print("v0.74: once-per-service-session notification on game-confirmed zero remaining")
