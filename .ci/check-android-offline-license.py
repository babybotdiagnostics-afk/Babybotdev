#!/usr/bin/env python3
"""Android emulator regression: valid Ed25519 signature, wrong device ID."""
import re,subprocess,time,xml.etree.ElementTree as ET
from pathlib import Path
APK="dist/app-debug.apk"
PKG="com.styxy.bot.friendbeta"
TOKEN=Path(".ci/wrong-device-signed-license-test.txt").read_text().strip()
def adb(*args):
    return subprocess.check_output(["adb",*args],text=True)
def screen(name):
    adb("shell","uiautomator","dump",f"/sdcard/{name}.xml")
    return list(ET.fromstring(adb("shell","cat",f"/sdcard/{name}.xml")).iter())
def tap(node):
    b=[int(x) for x in re.findall(r"\d+",node.attrib.get("bounds",""))]
    assert len(b)==4,b
    adb("shell","input","tap",str((b[0]+b[2])//2),str((b[1]+b[3])//2))
def text(nodes,label):
    labels=[n.attrib.get("text","") for n in nodes]
    assert any(label in s for s in labels),f"Expected {label}: {labels[-25:]}"
def main():
    assert len(TOKEN)>250
    print(adb("install","-r",APK))
    adb("shell","pm","grant",PKG,"android.permission.POST_NOTIFICATIONS")
    adb("shell","monkey","-p",PKG,"-c","android.intent.category.LAUNCHER","1")
    time.sleep(6)
    n=screen("friend-license-start")
    text(n,"LICENSE KEY ID: 8QDkmeaYPf")
    text(n,"Signed device license required")
    edits=[a for a in n if a.attrib.get("class")=="android.widget.EditText"]
    assert len(edits)==1
    tap(edits[0])
    # Sending 386 password characters in one shell input often delivers
    # only the first handful on Android emulators. Enter small chunks.
    for start in range(0,len(TOKEN),10):
        adb("shell","input","text",TOKEN[start:start+10])
        time.sleep(0.13)
    adb("shell","input","keyevent","KEYCODE_BACK")
    time.sleep(1)
    n=screen("friend-license-entered")
    buttons=[a for a in n if a.attrib.get("text")=="ACTIVATE THIS DEVICE"]
    assert len(buttons)==1
    tap(buttons[0])
    time.sleep(7)
    n=screen("friend-license-result")
    text(n,"License belongs to another phone")
    print("PASS: Signed license accepted cryptographically; wrong Device ID rejected.")
if __name__=="__main__":main()
