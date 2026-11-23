"""v0.84 add private update discovery and Android user-confirmed installer."""
from pathlib import Path
import sys
activity,manifest=map(Path,sys.argv[1:])
a=activity.read_text(encoding="utf-8")
m=manifest.read_text(encoding="utf-8")
old='''   licenseBox.addView(refreshButton)
   root.addView(licenseBox,0)'''
new='''   licenseBox.addView(refreshButton)
   val updateButton=Button(this).apply{
    text="CHECK FOR UPDATES"
    setOnClickListener{
     isEnabled=false
     licenseStatus.text="Checking STYXYBOT releases..."
     PrivateUpdater.check(this@MainActivity){message,release->
      isEnabled=true
      licenseStatus.text=message
      if(release!=null){
       android.app.AlertDialog.Builder(this@MainActivity)
        .setTitle("STYXYBOT update")
        .setMessage("Version "+release.version+
         " is available. The download will be verified before Android asks to install it.")
        .setNegativeButton("Later",null)
        .setPositiveButton("Download and install"){_,_->
         PrivateUpdater.install(this@MainActivity,release){answer,_->
          licenseStatus.text=answer
         }
        }.show()
      }
     }
    }
   }
   licenseBox.addView(updateButton)
   root.addView(licenseBox,0)'''
assert a.count(old)==1,"License panel UI anchor changed"
a=a.replace(old,new)
permission='<uses-permission android:name="android.permission.REQUEST_INSTALL_PACKAGES" />'
if permission not in m:
 assert m.count('<application')==1
 m=m.replace('<application',permission+'\n    <application',1)
receiver='''        <receiver android:name=".UpdateInstallReceiver"
            android:exported="false" />'''
assert m.count('</application>')==1
m=m.replace('</application>',receiver+'\n    </application>',1)
activity.write_text(a,encoding="utf-8")
manifest.write_text(m,encoding="utf-8")
print("v0.84: update button, verified package installer, manifest receiver")
