"""v0.95: Attach passive diagnostics AFTER all gameplay patches.
Never adjust the action state machine, delays, purchases, presets, or gestures.
"""
from pathlib import Path
import sys

root=Path(sys.argv[1])
src=root/"app/src/main/java/com/styxy/bot"
activity=src/"MainActivity.kt"
service=src/"OneAttackService.kt"
energy=src/"EnergyRecovery.kt"
manifest=root/"app/src/main/AndroidManifest.xml"

def once(data, old, new, label):
    count=data.count(old)
    assert count==1, f"diagnostics {label}: expected 1 anchor, found {count}"
    return data.replace(old,new,1)

a=activity.read_text()
s=service.read_text()
e=energy.read_text()
m=manifest.read_text()

s=once(s,
 ' private fun report(message:String){',
 ''' private fun report(message:String){
  StyxyDiagnostics.status(this,if(streetEnabled && !taughtRun)"Street Wars" else "Mercenary",
   message,"Expected validated automation progress",message)''',
 "non-blocking progress recorder")
s=once(s,
 ' private fun abortTaught(reason:String){',
 ''' private fun abortTaught(reason:String){
  StyxyDiagnostics.failure(this,"Mercenary","MERCENARY_ABORT",
   "Complete verified attack sequence without modifying troop counts",reason)''',
 "mercenary abort evidence")
if '      override fun onFailure(errorCode:Int){' in s:
 s=once(s,
 '      override fun onFailure(errorCode:Int){',
 '''      override fun onFailure(errorCode:Int){
       StyxyDiagnostics.failure(this@OneAttackService,"Screen Capture",
        "ANDROID_SCREENSHOT_"+errorCode,"Available screenshot for screen verification",
        "Android screenshot callback error "+errorCode,false)''',
 "screenshot failure callback")

e=once(e,
 ' private fun fail(s:Session,reason:String){',
 ''' private fun fail(s:Session,reason:String){
  StyxyDiagnostics.failure(service,"Energy","ENERGY_VERIFY_BLOCKED",
   "Verified energy state and permitted purchase conditions",reason)''',
 "energy verification failure")

# Add a single advanced-panel entry, not a second floating controller.
ui='''  val diagnosticsButton=Button(this).apply {
   text="Report Problem"
   isAllCaps=false
   contentDescription="Report a STYXYBOT problem"
   setOnClickListener { reportStyxyProblem() }
  }
  // Keep this launcher entry visible in both DEV and FRIEND, including when
  // the floating automation controller is paused or activation is pending.
  BetaChrome.button(diagnosticsButton,BetaChrome.Role.SECONDARY)
  val diagnosticsIndex=root.indexOfChild(accessibilitySetup)
  check(diagnosticsIndex>=0){"Accessibility Settings control missing"}
  root.addView(diagnosticsButton,diagnosticsIndex+1)
'''
# Insert inside the existing onCreate, in the existing Advanced tools.
a=once(a,'  setContentView(root)',
 ui+'''  setContentView(root)
  root.post {
   if(intent?.getBooleanExtra("styxy_report_problem",false)==true){
    intent?.removeExtra("styxy_report_problem")
    reportStyxyProblem()
   }
  }''',"advanced diagnostics button")
methods=''' private fun reportStyxyProblem(){
  val note=android.widget.EditText(this).apply{
   hint="What happened? (optional)"
   minLines=2
   maxLines=4
   inputType=android.text.InputType.TYPE_CLASS_TEXT or
    android.text.InputType.TYPE_TEXT_FLAG_MULTI_LINE
  }
  android.app.AlertDialog.Builder(this)
   .setTitle("Report a problem")
   .setMessage("Add a short note if useful. A private ZIP is made on this device. Review it before sharing; no screenshots are included.")
   .setView(note)
   .setPositiveButton("Create report"){_,_ ->
    StyxyDiagnostics.export(this, note.text.toString()) { report ->
     if(report==null){
      android.widget.Toast.makeText(this,"Diagnostic ZIP could not be created",
       android.widget.Toast.LENGTH_LONG).show()
     }else{
      android.app.AlertDialog.Builder(this)
       .setTitle("Review private report")
       .setMessage("File: "+report.name+"\\nSize: "+(report.length()/1024)+
        " KB\\nIncludes app/build details, recent redacted events and your optional note. No screenshots. Open the ZIP in the receiving app to inspect every entry before sending.")
       .setPositiveButton("Choose where to share"){_,_ -> shareStyxyReport(report)}
       .setNegativeButton("Keep on device",null)
       .show()
     }
    }
   }
   .setNeutralButton("Saved reports"){_,_ -> reviewStyxyReports()}
   .setNegativeButton("Cancel",null).show()
 }
 private fun shareStyxyReport(file:java.io.File){
  try{
   val uri=androidx.core.content.FileProvider.getUriForFile(this,
    packageName+".styxy.diag",file)
   val intent=Intent(Intent.ACTION_SEND).apply{
    type="application/zip"
    putExtra(Intent.EXTRA_STREAM,uri)
    addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
   }
   startActivity(Intent.createChooser(intent,"Share STYXYBOT diagnostics privately"))
  }catch(e:Exception){
   android.widget.Toast.makeText(this,"Cannot share report: "+(e.message?:"Unknown"),
    android.widget.Toast.LENGTH_LONG).show()
  }
 }
 private fun reviewStyxyReports(){
  val files=StyxyDiagnostics.recent(this)
  if(files.isEmpty()){
   android.app.AlertDialog.Builder(this).setTitle("Saved diagnostic reports")
    .setMessage("No saved ZIP reports yet. Tap Send Diagnostics to create one.")
    .setPositiveButton("OK",null).show()
   return
  }
  val fmt=java.text.SimpleDateFormat("yyyy-MM-dd HH:mm",java.util.Locale.US)
  val labels=files.map { fmt.format(java.util.Date(it.lastModified()))+
   " · "+(it.length()/1024)+" KB" }.toTypedArray()
  android.app.AlertDialog.Builder(this).setTitle("Saved private reports")
   .setItems(labels){_,index -> shareStyxyReport(files[index])}
   .setNegativeButton("Close",null).show()
 }
'''
# MainActivity may have many inner declarations: safe insertion near class start.
a=once(a,'class MainActivity : Activity() {',
 'class MainActivity : Activity() {\n'+methods,"report sharing methods")

# FileProvider requires AndroidX core, added by isolated workflow step.
provider='''    <provider
        android:name="androidx.core.content.FileProvider"
        android:authorities="${applicationId}.styxy.diag"
        android:exported="false"
        android:grantUriPermissions="true">
        <meta-data android:name="android.support.FILE_PROVIDER_PATHS"
            android:resource="@xml/styxy_diag_share_paths" />
    </provider>
'''
m=once(m,'</application>',provider+'</application>',"private FileProvider")

for path,code in ((activity,a),(service,s),(energy,e),(manifest,m)):
    path.write_text(code,encoding="utf-8")
(src/"DiagnosticPolicy.kt").write_bytes(Path("diagnostics/DiagnosticPolicy.kt").read_bytes())
(src/"StyxyDiagnostics.kt").write_bytes(Path("diagnostics/StyxyDiagnostics.kt").read_bytes())
(src/"DiagnosticArchive.kt").write_bytes(Path("diagnostics/DiagnosticArchive.kt").read_bytes())
xml=root/"app/src/main/res/xml/styxy_diag_share_paths.xml"
xml.parent.mkdir(parents=True,exist_ok=True)
xml.write_text('''<?xml version="1.0" encoding="utf-8"?>
<paths xmlns:android="http://schemas.android.com/apk/res/android">
    <files-path name="private_styxy_reports" path="styxy_diagnostics/" />
</paths>
''',encoding="utf-8")
assert "private fun mercPace" in s and "quantityKeypadRecoveryAttempts" in s
assert "mercGoldBudget" in s and "LicenseAccess.allowed" in s
assert a.count('text="Report Problem"') == 1
print("Diagnostics injected after v0.94; gameplay state, timings and purchases untouched.")
