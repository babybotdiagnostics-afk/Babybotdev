"""v0.50: resolve stalled radar-pin routing and duplicate Street War Go presses.
Regression evidence: 20918, 20919, 20920 (2026-10-24).
Apply AFTER v0.49.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text(encoding="utf-8")
def change(old,new,label):
 global s
 n=s.count(old)
 if n!=1:raise AssertionError(f"v0.50 {label}: expected one anchor, found {n}")
 s=s.replace(old,new)

change("""   if(StreetWarRadarScreen.isRadar(frame) &&
      SystemClock.elapsedRealtime()>=streetPinUiUntil){""",
"""   if(StreetWarRadarScreen.isRadar(frame) &&
       !StreetWarMissionCard.visible(frame) &&
       SystemClock.elapsedRealtime()>=streetPinUiUntil){""","radar behind modal")
change("streetPinUiUntil=SystemClock.elapsedRealtime()+9500L",
       "streetPinUiUntil=SystemClock.elapsedRealtime()+2200L","pin dwell")
change("streetPinUiUntil=SystemClock.elapsedRealtime()+8500L",
       "streetPinUiUntil=SystemClock.elapsedRealtime()+1800L","menu dwell")

change(" private var streetDuplicateBackAt=0L",
""" private var streetDuplicateBackAt=0L
 private var streetCardGoAt=0L
 private var streetCardBackAttempts=0
 private var streetCardShown=false""","transaction state")
change("""      streetCurrentMission=null
      streetPinUiUntil""",
"""      streetCurrentMission=null
      streetCardGoAt=0L
      streetCardBackAttempts=0
      streetPinUiUntil""","new pin resets card")
change("""     if(kind==VisionEngine.Kind.TAP_MENU){
      streetMenuTappedAt""",
"""     if(kind==VisionEngine.Kind.TAP_MENU){
      streetCardGoAt=0L
      streetMenuTappedAt""","menu resets card")
change("""     if(kind==VisionEngine.Kind.TAP_GO ||
        kind==VisionEngine.Kind.TAP_REOPEN ||""",
"""     if(kind==VisionEngine.Kind.TAP_GO && streetCardShown){
      streetCardGoAt=SystemClock.elapsedRealtime()
     }
     if(kind==VisionEngine.Kind.TAP_GO ||
        kind==VisionEngine.Kind.TAP_REOPEN ||""","at-most-once Go")

change("""   if(StreetWarRadarScreen.isRadar(frame) &&""",
"""    // A live Street Missions card is drawn OVER the concentric radar.
    // Detect that card first; a completed Go cannot be resent blindly.
    streetCardShown=StreetWarMissionCard.visible(frame)
    if(!streetCardShown){
     streetCardGoAt=0L
     streetCardBackAttempts=0
    }else if(streetCardGoAt>0L){
     val elapsed=SystemClock.elapsedRealtime()-streetCardGoAt
     streetVisualVerifiedAt=SystemClock.elapsedRealtime()
     val fw=frame.width;val fh=frame.height
     frame.recycle();streetBusy=false
     if(elapsed<1700L){
      streetStatus("Go already sent; checking whether the mission card closes.")
      handler.postDelayed({streetWarTick(serial)},streetDelay(430L))
     }else streetSkipActiveMission(serial,fw,fh,
      "Go did not leave the mission card. Skipping, not pressing Go twice.")
     return@screenshotFrame
    }
    // Verified bare radar needs visual pin detection, not expensive OCR.
   if(StreetWarRadarScreen.isRadar(frame) &&""","visual card priority")

change("""  streetDuplicateBackAt=now
  streetStatus(reason)
  streetTap(Rect(0,0,40,40),VisionEngine.Kind.TAP_BACK,serial,w,h)""",
"""  streetDuplicateBackAt=now
  streetCardBackAttempts++
  if(streetCardBackAttempts>3){
   pauseStreetWars()
   streetStatus("Mission card cannot be closed safely. Paused for review.")
   return
  }
  streetStatus(reason)
  // Top-left Street War back arrow from the visible game screenshot.
  streetTap(Rect((w*.025f).toInt(),(h*.038f).toInt(),
   (w*.075f).toInt(),(h*.071f).toInt()),
   VisionEngine.Kind.TAP_BACK,serial,w,h)""","correct back target")

assert "StreetWarMissionCard.visible(frame)" in s
assert "streetCardBackAttempts>3" in s
assert "streetCardGoAt=SystemClock.elapsedRealtime()" in s
assert "SystemClock.elapsedRealtime()+9500L" not in s
p.write_text(s,encoding="utf-8")
print("v0.50: faster pin retry, modal awareness, one Go, correct bounded back")
