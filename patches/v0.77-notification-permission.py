"""v0.77: request Android 13+ notification permission once on first launch.

The completion notification already uses POST_NOTIFICATIONS in the manifest,
but Android 13+ also requires a runtime grant. Never request repeatedly after
a denial; the user can change the permission in Android App Settings.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8")
old='''override fun onCreate(savedInstanceState: Bundle?) {
  super.onCreate(savedInstanceState)'''
new='''override fun onCreate(savedInstanceState: Bundle?) {
  super.onCreate(savedInstanceState)
  // Android 13+ blocks Mercenary completion notifications without this grant.
  if(android.os.Build.VERSION.SDK_INT>=33 &&
     checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS)!=
      android.content.pm.PackageManager.PERMISSION_GRANTED){
   val notifyPrefs=getSharedPreferences("styxy_notification_permission",MODE_PRIVATE)
   if(!notifyPrefs.getBoolean("requested_once",false)){
    notifyPrefs.edit().putBoolean("requested_once",true).apply()
    requestPermissions(arrayOf(android.Manifest.permission.POST_NOTIFICATIONS),2077)
   }
  }'''
assert s.count(old)==1,f"Expected one MainActivity onCreate, found {s.count(old)}"
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("v0.77: Android 13+ asks once for completion-notification permission")
