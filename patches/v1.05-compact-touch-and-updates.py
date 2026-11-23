"""v1.05 compact touch controls and in-game developer update entry.

UI and update routing only. No changes to troop presets, energy spending,
gameplay timing, bot step logic, or update signing requirements.
"""
from pathlib import Path
import sys

root=Path(sys.argv[1])/"app/src/main/java/com/styxy/bot"
activity=root/"MainActivity.kt"
panel=root/"TeachPanel.kt"
service=root/"OneAttackService.kt"
overlay=root/"TouchProtectionOverlay.kt"
updater=root/"OwnerDevUpdater.kt"

def once(src,old,new,label):
    n=src.count(old)
    assert n==1,f"v1.05 {label}: expected 1 anchor, found {n}"
    return src.replace(old,new,1)

a=activity.read_text(encoding="utf-8")
p=panel.read_text(encoding="utf-8")
s=service.read_text(encoding="utf-8")
o=overlay.read_text(encoding="utf-8")
u=updater.read_text(encoding="utf-8")

# Remove the opaque, lower-right UNLOCK button entirely. The existing
# translucent overlay keeps its gesture-aware behavior and does not draw in
# screenshot-based detection areas.
unlock_start='   val unlock=Button(service).apply {'
unlock_end='   val lp=WindowManager.LayoutParams('
assert o.count(unlock_start)==1 and o.count(unlock_end)==1
start=o.index(unlock_start)
end=o.index(unlock_end,start)
assert 0<end-start<1100,"Unexpected unlock block"
o=o[:start]+o[end:]
o=once(o,"import android.widget.Button\n","","remove Button dependency")
o=once(o,"import android.widget.Toast\n","import android.widget.Toast\n","retain failure feedback")
# Keep safety: an opt-in touch guard can always be removed from the floating
# checkbox or by pressing STOP, even when automation has already stopped.

s=once(s,
  " private val touchProtection by lazy{TouchProtectionOverlay(this)}",
  """ private val touchProtection by lazy{TouchProtectionOverlay(this)}
 /** User-controlled emergency release. Does not change saved preferences. */
 fun releaseTouchShield(){touchProtection.stop()}""",
  "service unlock API")

old='''   val touchProtectionCheck=android.widget.CheckBox(service).apply {
    text="Touch protection during bot runs"
    textSize=12f
    isChecked=service.getSharedPreferences("styxy_touch_protection",Context.MODE_PRIVATE)
     .getBoolean("enabled",false)
    setOnCheckedChangeListener { _,on ->
     service.getSharedPreferences("styxy_touch_protection",Context.MODE_PRIVATE)
      .edit().putBoolean("enabled",on).apply()
    }
   }
   root.addView(touchProtectionCheck)'''
new='''   // Keep these controls on ONE row. The checkbox doubles as UNLOCK:
   // unchecking removes a live shield immediately, without another overlay.
   val touchActions=LinearLayout(service).apply{
    orientation=LinearLayout.HORIZONTAL
    gravity=Gravity.CENTER_VERTICAL
   }
   val touchProtectionCheck=android.widget.CheckBox(service).apply {
    text="Touch protection"
    textSize=12f
    setTextColor(Color.WHITE)
    buttonTintList=android.content.res.ColorStateList.valueOf(Color.CYAN)
    isSingleLine=true
    minHeight=0;minimumHeight=0
    setPadding(0,0,0,0)
    isChecked=service.getSharedPreferences("styxy_touch_protection",Context.MODE_PRIVATE)
     .getBoolean("enabled",false)
    setOnCheckedChangeListener { _,on ->
     service.getSharedPreferences("styxy_touch_protection",Context.MODE_PRIVATE)
      .edit().putBoolean("enabled",on).apply()
     if(!on)(service as? OneAttackService)?.releaseTouchShield()
    }
   }
   touchActions.addView(touchProtectionCheck,LinearLayout.LayoutParams(0,dp(38),1f))
   val checkUpdates=Button(service).apply{
    text="UPDATE";isAllCaps=false;textSize=11f
    minWidth=0;minimumWidth=0;minHeight=0;minimumHeight=0
    setPadding(1,0,1,0)
    contentDescription="Check for STYXYBOT app updates"
    setOnClickListener {
     // Installer needs the foreground Activity; stop the bot and remove
     // its shield first so Android's confirmation is never blocked.
     stopSequence()
     val intent=android.content.Intent(service,MainActivity::class.java).apply{
      addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK or
       android.content.Intent.FLAG_ACTIVITY_CLEAR_TOP or
       android.content.Intent.FLAG_ACTIVITY_SINGLE_TOP)
      putExtra("styxy_open_updates_from_float",true)
     }
     service.startActivity(intent)
    }
   }
   BetaChrome.button(checkUpdates,BetaChrome.Role.SECONDARY,true)
   touchActions.addView(checkUpdates,LinearLayout.LayoutParams(dp(72),dp(38)))
   root.addView(touchActions)'''
p=once(p,old,new,"single compact checkbox and update button")

# Existing main activity screen checkbox remains visually readable.
a=once(a,
      '   text="Block accidental game touches while bot runs"\n',
      '   text="Block accidental game touches while bot runs"\n   setTextColor(Color.WHITE)\n',
      "main settings checkbox color")

# Open the ALREADY EXISTING private developer updater from the floating window.
# FRIEND uses the ALREADY EXISTING public verified updater, and both require
# Android confirmation before installing. Handle activity reuse as well as
# first launch from a foreground game.
assert 'override fun onResume()' not in a and 'override fun onNewIntent(' not in a, "Lifecycle handlers changed"
shortcut=''' private fun openUpdateFromFloating(intent:Intent?){
  if(intent?.getBooleanExtra("styxy_open_updates_from_float",false)!=true)return
  intent.removeExtra("styxy_open_updates_from_float")
  window.decorView.post {
   if(isFinishing)return@post
   if(packageName=="com.styxy.bot") {
    OwnerDevUpdater.show(this)
   }else{
    PrivateUpdater.check(this){ message,release ->
     if(release==null){
      android.app.AlertDialog.Builder(this)
       .setTitle("STYXYBOT updates").setMessage(message)
       .setPositiveButton("OK",null).show()
     }else{
      android.app.AlertDialog.Builder(this)
       .setTitle("STYXYBOT update")
       .setMessage("Version "+release.version+
        " is available. Android will ask before installing.")
       .setNegativeButton("Later",null)
       .setPositiveButton("Download and install"){_,_->
        PrivateUpdater.install(this,release){result,_-> 
         android.widget.Toast.makeText(this,result,
          android.widget.Toast.LENGTH_LONG).show()
        }
       }.show()
     }
    }
   }
  }
 }
 override fun onResume(){
  super.onResume()
  openUpdateFromFloating(intent)
 }
 override fun onNewIntent(next:Intent){
  super.onNewIntent(next)
  setIntent(next)
  openUpdateFromFloating(next)
 }
'''
a=once(a,"class MainActivity : Activity() {",
  "class MainActivity : Activity() {\n"+shortcut,"foreground update handling")

# GitHub Release assets in this repository may use either asset name.
u=once(u,
 'if(assets.getJSONObject(i).optString("name")=="STYXYBOT-OWNER-DEV.apk") asset=assets.getJSONObject(i)',
 'if(assets.getJSONObject(i).optString("name") in listOf("STYXYBOT-OWNER-DEV.apk","app-debug.apk")) asset=assets.getJSONObject(i)',
 "real owner-dev release asset name")

for path,val in ((activity,a),(panel,p),(service,s),(overlay,o),(updater,u)):
    path.write_text(val,encoding="utf-8")
print("v1.05: no on-screen unlock button; compact readable Touch protection + UPDATE; foreground updater route; release asset fallback.")
