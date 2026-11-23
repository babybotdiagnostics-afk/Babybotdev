"""Normalize legacy Android-code tags and CI-run tags before owner update selection."""
from pathlib import Path
import shutil
import sys
root=Path(sys.argv[1])/'app/src/main/java/com/styxy/bot'
p=root/'OwnerDevUpdater.kt'
s=p.read_text()
def once(old,new):
 global s
 assert s.count(old)==1, f'Owner updater anchor changed: {old[:90]}'
 s=s.replace(old,new,1)
once('    var found:JSONObject?=null','    var found:JSONObject?=null\n    var foundVersionCode=0L')
once('''      val n=r.optString("tag_name").removePrefix("owner-dev-").toIntOrNull()?:continue
      if(found==null || n>(found!!.optString("tag_name").removePrefix("owner-dev-").toIntOrNull()?:0)) found=r''',
'''      val releaseTag=r.optString("tag_name")
      if(OwnerReleaseVersion.isNewer(releaseTag,foundVersionCode)){
       found=r
       foundVersionCode=OwnerReleaseVersion.versionCode(releaseTag)!!
      }''')
once('    val number=tag.removePrefix("owner-dev-").toLongOrNull()?:throw IllegalStateException("Invalid release tag")','    val candidateVersionCode=OwnerReleaseVersion.versionCode(tag)?:throw IllegalStateException("Invalid release tag")')
once('''    // Release tags contain the CI run number (owner-dev-689), whereas
    // Gradle writes versionCode=100000+run_number (100689).
    val candidateVersionCode=100000L+number''','    // Selection and comparison both use the normalized Android versionCode.')
once('.setTitle("Developer update $number")','.setTitle("Developer update $candidateVersionCode")')
assert 'if(candidateVersionCode<=installed)' in s
assert 'if(downloadedVersionCode<=installedVersionCode)' in s
assert 'if(downloadedVersionCode!=expectedVersionCode)' in s
assert 'listOf("STYXYBOT-OWNER-DEV.apk","app-debug.apk")' in s
p.write_text(s)
shutil.copy2('updater/OwnerReleaseVersion.kt',root/'OwnerReleaseVersion.kt')
print('v1.25: legacy owner-dev-100674 is Android 100674, not 200674; APK version preflight retained')
