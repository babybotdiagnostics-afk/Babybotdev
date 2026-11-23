"""v0.55: restore verified ten-number Mercenary preset row; await actual
Mercenary Search cooldown without tapping until it expires. Street Wars and
both opt-in gold purchase paths stay unchanged.
"""
from pathlib import Path
import sys

p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8")

def once(old,new,label):
 global s
 n=s.count(old)
 if n!=1:raise AssertionError(f"v0.55 {label}: expected one anchor, got {n}")
 s=s.replace(old,new)

once(
 " private var completedRounds=0",
 """ private var completedRounds=0
 private var mercCooldownUntil=0L
 private var mercCooldownScans=0L""",
 "cooldown state")

once(
 """  completedRounds=0
  stableVisualHits=0""",
 """  completedRounds=0
  mercCooldownUntil=0L
  mercCooldownScans=0
  stableVisualHits=0""",
 "reset on RUN")

once(
 "  val sessionHours=if(requestedRounds>=100)12L else 4L",
 "  val sessionHours=if(requestedRounds>=200)24L else if(requestedRounds>=100)12L else 4L",
 "allow one long daily session")

once(
 """  if(!slotWaiting && now-stageStartedAt>45000L){""",
 """  if(stage==1 && mercCooldownUntil>now){
   val remaining=mercCooldownUntil-now
   report("Mercenary cooldown "+MercenaryCooldown.remaining(remaining)+
    " remaining. "+completedRounds+"/"+requestedRounds+
    " confirmed attacks; auto-resuming after the timer. STOP anytime.")
   handler.postDelayed({taughtStep(current)},remaining.coerceIn(1000L,30000L))
   return
  }
  if(stage==1 && mercCooldownUntil>0L && now>=mercCooldownUntil){
   mercCooldownUntil=0L
   stageStartedAt=now
   report("Mercenary countdown finished. Checking Search Target again.")
  }
  if(!slotWaiting && now-stageStartedAt>45000L){""",
 "wait without tapping or triggering 45-second timeout")

once(
 """     stableVisualHits=if(verdict.ready)stableVisualHits+1 else 0
     val confirmed=stableVisualHits>=requiredHits""",
 """     if(stage==1 && !verdict.ready){
      stableVisualHits=0
      inspectMercCooldown(frame,current)
      return@screenshotFrame
     }
     stableVisualHits=if(verdict.ready)stableVisualHits+1 else 0
     val confirmed=stableVisualHits>=requiredHits""",
 "recognize timer when Search Target cannot be pressed")

# The normal RUN mode never taps an unverified Search button. OCR is read
# only after that check fails and cannot itself authorize a touch.
helper=r'''
 private fun inspectMercCooldown(frame:Bitmap,current:Int){
  val now=SystemClock.elapsedRealtime()
  if(now-mercCooldownScans<1200L){
   frame.recycle()
   handler.postDelayed({taughtStep(current)},mercPace(900L))
   return
  }
  mercCooldownScans=now
  try{
   streetReader.process(InputImage.fromBitmap(frame,0))
    .addOnSuccessListener{ocr->
     try{
      if(enabled&&taughtRun&&current==token&&stage==1){
       val result=MercenaryCooldown.inspect(ocr.text,completedRounds)
       when{
        result.dailyComplete->finishTaught(
         "Mafia City reports its daily Mercenary limit reached. "+
         completedRounds+" confirmed attacks this run. Stopped.")
        result.waitMs!=null->{
         val duration=(result.waitMs+1600L).coerceAtMost(86400000L)
         mercCooldownUntil=SystemClock.elapsedRealtime()+duration
         stageStartedAt=SystemClock.elapsedRealtime()
         report("Mercenary Search cooldown detected: "+
          MercenaryCooldown.remaining(duration)+
          ". Waiting automatically, no taps. "+
          completedRounds+"/"+requestedRounds+" attacks completed.")
         handler.postDelayed({taughtStep(current)},
          duration.coerceIn(1000L,30000L))
        }
        else->{
         if(SystemClock.elapsedRealtime()-stageStartedAt>45000L){
          abortTaught("Search Target not ready after 45s; "+
           "could not verify a Mercenary countdown. No blind taps.")
         }else{
          report("Waiting for Search Target or a readable cooldown.")
          handler.postDelayed({taughtStep(current)},mercPace(1050L))
         }
        }
       }
      }
     }finally{frame.recycle()}
    }
    .addOnFailureListener{
     frame.recycle()
     if(enabled&&taughtRun&&current==token){
      report("Countdown text unreadable; retrying safely.")
      handler.postDelayed({taughtStep(current)},mercPace(1400L))
     }
    }
  }catch(_:Exception){
   frame.recycle()
   if(enabled&&taughtRun&&current==token)
    handler.postDelayed({taughtStep(current)},mercPace(1450L))
  }
 }
'''
once(" private fun taughtStep(current:Int){",
 helper+"\n private fun taughtStep(current:Int){",
 "new bounded OCR state handler")

assert "MercenaryCooldown.inspect(ocr.text,completedRounds)" in s
assert "mercCooldownUntil" in s
p.write_text(s,encoding="utf-8")
print("v0.55: preset detector supplied by workflow, Mercenary OCR countdown hold/resume")
