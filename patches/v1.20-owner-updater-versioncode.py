"""v1.20: compare owner-dev release run numbers with actual Android versionCode.

The private GitHub release uses a tag such as owner-dev-689, while
the app's Android versionCode is 100000 + run_number (100689).
Comparing 689 to 100674 incorrectly reports an older install current.

Only the owner developer updater is changed, not the FRIEND updater,
licensing checks, Android signing, energy safety, or gameplay logic.
"""
from pathlib import Path
import sys
src=Path(sys.argv[1])/"app/src/main/java/com/styxy/bot"
p=src/"OwnerDevUpdater.kt"
s=p.read_text(encoding="utf-8")
old='''    if(number<=installed){tell(a,"Already up to date (installed build $installed, latest private release $number).");return@Thread}'''
new='''    // Release tags contain the CI run number (owner-dev-689), whereas
    // Gradle writes versionCode=100000+run_number (100689).
    val candidateVersionCode=100000L+number
    if(candidateVersionCode<=installed){
     tell(a,"Already up to date (installed build $installed, latest private release $candidateVersionCode).")
     return@Thread
    }'''
assert s.count(old)==1, "Owner updater version comparison anchor moved"
s=s.replace(old,new,1)
old='''      .setMessage("Download this private APK and request Android installation? Your app data will be preserved when the signing identity matches.")'''
new='''      .setMessage("Android build $candidateVersionCode is newer than installed $installed. Download this private APK and request Android installation? Your app data will be preserved when the signing identity matches.")'''
assert s.count(old)==1, "Owner updater confirmation anchor moved"
s=s.replace(old,new,1)
assert 'listOf("STYXYBOT-OWNER-DEV.apk","app-debug.apk")' in s, "Existing real asset fallback must remain intact"
assert 'if(number<=installed)' not in s
p.write_text(s,encoding="utf-8")
print("v1.20: owner-dev-689 correctly compares as Android versionCode 100689, not 689.")
