"""v1.22 guard owner DEV APK version before installing.

The GitHub release number is not the Android versionCode. Validate both
the installed app and the downloaded asset. Never submit a downgrade or
an incorrectly tagged APK to PackageInstaller. No FRIEND changes.
"""
from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/"app/src/main/java/com/styxy/bot/OwnerDevUpdater.kt"
s=p.read_text(encoding="utf-8")
def once(before,after,label):
 global s
 n=s.count(before)
 assert n==1, f"{label}: expected one anchor, got {n}"
 s=s.replace(before,after,1)
once('''      .setPositiveButton("Download"){_,_->download(a,t,id)}''',
 '''      .setPositiveButton("Download"){_,_->download(a,t,id,candidateVersionCode)}''',
 "pass selected release version to APK preflight")
once(''' private fun download(a:Activity,t:String,id:Long) {''',
 ''' private fun download(a:Activity,t:String,id:Long,expectedVersionCode:Long) {''',
 "receive selected version")
once('''    if(parsed.packageName!=a.packageName)throw IllegalStateException("Wrong APK package: ${parsed.packageName}")''',
 '''    if(parsed.packageName!=a.packageName)throw IllegalStateException("Wrong APK package: ${parsed.packageName}")
    // Inspect the downloaded APK, not merely the release tag. A cached or
    // mislabeled asset must never become an Android downgrade attempt.
    val downloadedVersionCode=if(Build.VERSION.SDK_INT>=28) parsed.longVersionCode
     else parsed.versionCode.toLong()
    val installedVersionCode=if(Build.VERSION.SDK_INT>=28)
     a.packageManager.getPackageInfo(a.packageName,0).longVersionCode
     else a.packageManager.getPackageInfo(a.packageName,0).versionCode.toLong()
    if(downloadedVersionCode!=expectedVersionCode)
     throw IllegalStateException("Release metadata mismatch. Expected Android build $expectedVersionCode, downloaded APK is $downloadedVersionCode. Installation canceled.")
    if(downloadedVersionCode<=installedVersionCode)
     throw IllegalStateException("Installed Android build $installedVersionCode is newer than or equal to the downloaded build $downloadedVersionCode. Downgrade blocked; no changes made.")''',
 "preflight package/installed versions")
once('''    tell(a,"Download complete. Follow Android's installation confirmation to update STYXYBOT.")''',
 '''    tell(a,"Verified developer build $expectedVersionCode; waiting for Android installation confirmation.")''',
 "report verified version")
assert "if(candidateVersionCode<=installed)" in s
assert "if(downloadedVersionCode<=installedVersionCode)" in s
assert "if(downloadedVersionCode!=expectedVersionCode)" in s
p.write_text(s,encoding="utf-8")
print("v1.22 owner DEV: verify actual APK version against release and installed app before installation.")
