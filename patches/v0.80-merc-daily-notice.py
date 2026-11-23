"""v0.80: report a verified 200-round completion and avoid duplicate
daily-cap notifications across app/service restarts in the same local day.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1]); s=p.read_text(encoding="utf-8")
def once(old,new):
 global s
 assert s.count(old)==1,(old[:75],s.count(old))
 s=s.replace(old,new)
once('''  if(completedRounds>=requestedRounds){
   finishTaught((if(mercAutoFinish)''',
 '''  if(completedRounds>=requestedRounds){
   if(completedRounds>=200)notifyMercenaryDailyCap()
   finishTaught((if(mercAutoFinish)''')
once('''  if(mercDailyCapNotified)return
  mercDailyCapNotified=true
  try{''',
 '''  if(mercDailyCapNotified)return
  val day=java.text.SimpleDateFormat("yyyy-MM-dd",java.util.Locale.US)
   .format(java.util.Date())
  val noticePrefs=getSharedPreferences("styxy_merc_notice",Context.MODE_PRIVATE)
  if(noticePrefs.getString("last_day",null)==day)return
  mercDailyCapNotified=true
  try{''')
once('''   manager.notify(200,notification)
  }catch(_:Exception){''',
 '''   manager.notify(200,notification)
   noticePrefs.edit().putString("last_day",day).apply()
  }catch(_:Exception){''')
p.write_text(s,encoding="utf-8")
print("v0.80: one notification on game-confirmed daily cap or 200 verified rounds")
