"""v0.42 Street War completed-pin, Collect All and reward-modal recovery.
Applied after v0.41; guard patch anchors so changes do not silently misapply.
"""
from pathlib import Path
import sys

p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8")

def once(old,new):
 global s
 n=s.count(old)
 if n!=1: raise AssertionError("v0.42 expected 1 anchor, found %d: %s"%(n,old[:110]))
 s=s.replace(old,new)

once(' private var streetActions=0',
''' private var streetActions=0
 private var streetCollectionAttempted=false
 private var streetRewardDismisses=0''')
once('  streetActions=0\n  streetLastKind=""',
'''  streetActions=0
  streetCollectionAttempted=false
  streetRewardDismisses=0
  streetLastKind=""''')
# The first scan uses cheap radar vision. If all remaining visible pins are
# completed, run OCR just for the verified Collect All button. No premature taps.
once('''   if(StreetWarRadarScreen.isRadar(frame)){
    try{
     streetVisualVerifiedAt=SystemClock.elapsedRealtime()
     streetVision.preferPin(
      if(streetLastKind==VisionEngine.Kind.TAP_PIN.name)
       streetLastRect else null)
     val decision=streetVision.decideVerifiedRadar(frame,true)
     streetHandleDecision(decision,serial,frame.width,frame.height)
    }finally{frame.recycle();streetBusy=false}
    return@screenshotFrame
   }''',
'''   if(StreetWarRadarScreen.isRadar(frame)){
    streetVisualVerifiedAt=SystemClock.elapsedRealtime()
    streetVision.preferPin(
     if(streetLastKind==VisionEngine.Kind.TAP_PIN.name)
      streetLastRect else null)
    val decision=streetVision.decideVerifiedRadar(frame,true)
    if(decision.kind==VisionEngine.Kind.HOLD &&
       decision.reason.startsWith("COLLECT_READY")){
     // Keep frame alive for text recognition and verify the LOWER free
     // Collect All button, never the similar upper Complete All button.
     streetStatus("Completed markers found; verifying Collect All.")
    }else{
     try{
      if(streetCollectionAttempted &&
         decision.kind==VisionEngine.Kind.HOLD &&
         decision.reason.startsWith("No uncompleted")){
       pauseStreetWars()
       streetStatus("Collect All completed. No more available missions.")
      }else streetHandleDecision(decision,serial,frame.width,frame.height)
     }finally{frame.recycle();streetBusy=false}
     return@screenshotFrame
    }
   }''')
once('''      try{
       if(streetEnabled&&!streetPaused&&serial==streetSerial){
        // Samsung/Unity often omit all city UI text from Accessibility.''',
'''      try{
       if(streetEnabled&&!streetPaused&&serial==streetSerial){
        // Reward popup from the user's 20847.mp4: otherwise the game is
         // misreported as unknown for the rest of the run.
         val reward=streetVision.rewardDecision(ocr,frame.width,frame.height)
         if(reward!=null){
          if(streetRewardDismisses>=4){
           pauseStreetWars()
           streetStatus("Reward popup would not close. Paused to avoid blind taps.")
          }else{
           streetVisualVerifiedAt=SystemClock.elapsedRealtime()
           streetHandleDecision(reward,serial,frame.width,frame.height)
          }
          return@addOnSuccessListener
         }
        // Samsung/Unity often omit all city UI text from Accessibility.''')
# Suppress accidental duplicate spending/collecting on a stuck page.
once('''  streetUnknown=0
  val r=d.target?:run{''',
'''  streetUnknown=0
   if(d.kind==VisionEngine.Kind.TAP_COLLECT && streetCollectionAttempted){
    pauseStreetWars()
    streetStatus("Collect All already pressed once. Paused to verify rewards.")
    return
   }
  val r=d.target?:run{''')
once('''     if(kind==VisionEngine.Kind.TAP_PIN)streetVision.recordPinTap(r)
     if(kind==VisionEngine.Kind.TAP_ATTACK||''',
'''     if(kind==VisionEngine.Kind.TAP_PIN)streetVision.recordPinTap(r)
      if(kind==VisionEngine.Kind.TAP_COLLECT){
       streetCollectionAttempted=true
       streetStatus("Collect All tapped. Checking reward result.")
      }
      if(kind==VisionEngine.Kind.TAP_REWARD_DISMISS)streetRewardDismisses++
     if(kind==VisionEngine.Kind.TAP_ATTACK||''')
# A successfully restored radar ends any consecutive popup dismiss loop.
once('    val decision=streetVision.decideVerifiedRadar(frame,true)',
     '    val decision=streetVision.decideVerifiedRadar(frame,true)\n'
     '    streetRewardDismisses=0')
# Do not report the generic UI error for completed radar:
# the radar OCR path is intentional when collecting rewards.
assert 'startsWith("COLLECT_READY")' in s
assert 'rewardDecision(ocr' in s
assert 'streetCollectionAttempted=true' in s
p.write_text(s,encoding="utf-8")
print("v0.42 patched: completed pin skipping, guarded Collect All and reward dismissal")
