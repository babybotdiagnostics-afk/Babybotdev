"""v1.18: In Semi-Auto, a still-open mission Go is not a VIP lock.

The 30225 recording shows a playable Street Trading card, a completed
TAP_GO gesture, and then a "Skipping VIP-locked mission" backout with no
visible VIP denial. Make one *bounded* retry of the same visually verified
green Go, allowing the game time to transition. If it still does not move,
pause with diagnostics instead of silently skipping the player's choice.

Full-auto keeps its existing no-repeat-Go guard; this patch does not alter
energy/gold, march presets, licensing, or signing.
"""
from pathlib import Path
import sys
root=Path(sys.argv[1])
service=root/"app/src/main/java/com/styxy/bot/OneAttackService.kt"
s=service.read_text(encoding="utf-8")

def once(old,new,label):
    global s
    n=s.count(old)
    assert n==1, f"v1.18 {label}: expected one source anchor; found {n}"
    s=s.replace(old,new,1)

once(
    " private var streetSemiAuto=false",
    " private var streetSemiGoRetries=0\n private var streetSemiAuto=false",
    "per-mission retry counter"
)
once(
    "  streetSemiAuto=semi\n  streetSemiReturningFromMarch=false",
    "  streetSemiAuto=semi\n  streetSemiGoRetries=0\n  streetSemiReturningFromMarch=false",
    "new-session reset"
)
once(
    """           streetSemiSecondGoIssued=false
           streetSemiReturningFromMarch=false""",
    """           streetSemiSecondGoIssued=false
           streetSemiGoRetries=0
           streetSemiReturningFromMarch=false""",
    "reset retry only on positively observed return to radar"
)

old='''    }else if(streetCardGoAt>0L){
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
    }'''
new='''    }else if(streetCardGoAt>0L){
     val elapsed=SystemClock.elapsedRealtime()-streetCardGoAt
     streetVisualVerifiedAt=SystemClock.elapsedRealtime()
     val fw=frame.width;val fh=frame.height
     if(streetSemiAuto && streetSemiMissionChosen){
      if(elapsed<2200L){
       frame.recycle();streetBusy=false
       streetStatus("Go tap submitted; allowing mission screen to transition.")
       handler.postDelayed({streetWarTick(serial)},streetDelay(320L))
      }else if(streetSemiGoRetries<1){
       // The live card has NOT left. Verify its actual Go rectangle again;
       // do not reuse old coordinates or touch paid Quick Complete.
       val retryGo=StreetWarMissionCard.goTarget(frame)
       if(retryGo==null){
        frame.recycle();streetBusy=false
        pauseStreetWars()
        streetStatus("Mission Go no longer visually verified; paused safely.")
       }else{
        streetSemiGoRetries++
        streetCardGoAt=0L
        frame.recycle();streetBusy=false
        streetStatus("Go did not advance. Retrying the verified green Go once.")
        StyxyDiagnostics.status(this,"Street Wars Semi-Auto",
         "GO_RETRY_ONCE","Same live mission card after first gesture",
         "A fresh visually verified green Go is available")
        streetTap(retryGo,VisionEngine.Kind.TAP_GO,serial,fw,fh)
       }
      }else{
       frame.recycle();streetBusy=false
       StyxyDiagnostics.failure(this,"Street Wars Semi-Auto",
        "GO_NO_TRANSITION","Mission card closes after Go",
        "Still on a playable mission card after one verified retry",false)
       pauseStreetWars()
       streetStatus("Go did not advance after one retry. Paused; send Diagnostics.")
      }
      return@screenshotFrame
     }
     // Existing full-auto behavior stays untouched.
     frame.recycle();streetBusy=false
     if(elapsed<1700L){
      streetStatus("Go already sent; checking whether the mission card closes.")
      handler.postDelayed({streetWarTick(serial)},streetDelay(430L))
     }else streetSkipActiveMission(serial,fw,fh,
      "Go did not leave the mission card. Skipping, not pressing Go twice.")
     return@screenshotFrame
    }'''
once(old,new,"avoid false VIP skip; permit one safe semi-auto Go retry")

assert "streetSemiGoRetries++" in s
assert "GO_NO_TRANSITION" in s
assert 'streetSkipActiveMission(serial,fw,fh,' in s
assert 'd.kind==VisionEngine.Kind.TAP_COLLECT ||' in s
service.write_text(s,encoding="utf-8")
print("v1.18: one visually verified semi-auto Go retry, clear pause on persistent failure")
