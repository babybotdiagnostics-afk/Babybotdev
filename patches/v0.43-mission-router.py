"""v0.43 stateful post-pin mission routing.
Uses OCR to choose the user's actual radial sub-mission instead of repeatedly
tapping the radar below it. Safe timeouts, no blind presses.
"""
from pathlib import Path
import sys

p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8")

def once(old,new):
 global s
 n=s.count(old)
 if n!=1: raise AssertionError("v0.43 anchor expected 1, found %s: %s"%(n,old[:110]))
 s=s.replace(old,new)

once(' private var streetCollectionAttempted=false',
''' private var streetCollectionAttempted=false
 private var streetPinUiUntil=0L
 private var streetMenuTappedAt=0L
 private var streetMenuRetries=0''')
once('  streetCollectionAttempted=false\n  streetRewardDismisses=0',
'''  streetCollectionAttempted=false
  streetPinUiUntil=0L
  streetMenuTappedAt=0L
  streetMenuRetries=0
  streetRewardDismisses=0''')
# OCR is REQUIRED for a few seconds after selecting any radar pin.
# Otherwise the old optimized radar-only path ignored the mission choices.
once('   if(StreetWarRadarScreen.isRadar(frame)){',
'''   if(StreetWarRadarScreen.isRadar(frame) &&
      SystemClock.elapsedRealtime()>=streetPinUiUntil){''')
# Explicitly recognize modal titles shown in the two user videos.
once('    t.contains("mafia leader") ||',
'''    t.contains("mafia leader") ||
    t.contains("dark neighborhood") ||
    t.contains("irs agent") ||
    t.contains("assistance tasks") ||
    t.contains("street trading") ||''')
# If a radial menu was opened, selecting another radar pin is never useful.
once('''        val decision=streetVision.decide(ocr,frame,true,count)
        streetHandleDecision(decision,serial,frame.width,frame.height)''',
'''         val decision=streetVision.decide(ocr,frame,true,count)
         if(SystemClock.elapsedRealtime()<streetPinUiUntil &&
            decision.kind==VisionEngine.Kind.TAP_PIN){
          streetMenuRetries++
          if(streetMenuRetries==1 || streetMenuRetries%3==0)
           streetStatus("Waiting for sub-mission menu or card; "+
            "not selecting another radar pin.")
          handler.postDelayed({streetWarTick(serial)},streetDelay(750L))
         }else{
          if(decision.kind==VisionEngine.Kind.TAP_MENU ||
             decision.kind==VisionEngine.Kind.TAP_GO){
           streetMenuRetries=0
          }
          streetHandleDecision(decision,serial,frame.width,frame.height)
         }''')
# A menu selection itself is not an attack. Never increase march count here.
once('''     if(kind==VisionEngine.Kind.TAP_PIN)streetVision.recordPinTap(r)
      if(kind==VisionEngine.Kind.TAP_COLLECT){''',
'''     if(kind==VisionEngine.Kind.TAP_PIN){
      streetVision.recordPinTap(r)
      streetPinUiUntil=SystemClock.elapsedRealtime()+9500L
      streetMenuRetries=0
     }
     if(kind==VisionEngine.Kind.TAP_MENU){
      streetMenuTappedAt=SystemClock.elapsedRealtime()
      streetPinUiUntil=SystemClock.elapsedRealtime()+8500L
      streetVision.recordMenuSelection()
     }
     if(kind==VisionEngine.Kind.TAP_GO ||
        kind==VisionEngine.Kind.TAP_REOPEN ||
        kind==VisionEngine.Kind.TAP_REWARD_DISMISS){
      streetPinUiUntil=0L
     }
      if(kind==VisionEngine.Kind.TAP_COLLECT){''')
# Avoid re-tapping a contextual menu row during its transition animation.
once('''  streetUnknown=0
   if(d.kind==VisionEngine.Kind.TAP_COLLECT && streetCollectionAttempted){''',
'''  streetUnknown=0
  if(d.kind==VisionEngine.Kind.TAP_MENU &&
     SystemClock.elapsedRealtime()-streetMenuTappedAt<1500L){
   streetStatus("Mission row selected. Waiting for details.")
   handler.postDelayed({streetWarTick(serial)},streetDelay(1000L))
   return
  }
   if(d.kind==VisionEngine.Kind.TAP_COLLECT && streetCollectionAttempted){''')
assert 'streetPinUiUntil=SystemClock.elapsedRealtime()+9500L' in s
assert 'decision.kind==VisionEngine.Kind.TAP_MENU' in s
assert 'streetPinUiUntil' in s
p.write_text(s,encoding="utf-8")
print("v0.43 stateful OCR mission menu routing installed")
