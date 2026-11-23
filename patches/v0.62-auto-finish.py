"""v0.62: one-touch Mercenary AUTO-FINISH to 200, with event-driven cooldown.

This is separate from START ATTACKS / manual 1, 100, 200, Custom runs.
Detect a real countdown when Search Target is blocked in EITHER saved-tap
or optical mode; never tap during cooldown, resume normal verification,
and stop on 200 confirmed rounds or an explicit daily-cap notice.
No change to Fast/Turbo/Conservative pacing or gold purchase allowances.
"""
from pathlib import Path
import sys

service,panel=map(Path,sys.argv[1:3])
s=service.read_text(encoding="utf-8")
p=panel.read_text(encoding="utf-8")

def one(src,old,new,label):
    found=src.count(old)
    if found!=1:
        raise AssertionError(f"v0.62 {label}: expected 1 anchor, got {found}")
    return src.replace(old,new)

# Auto-Finish is a one-shot button; it never overwrites the player's
# separate persistent choice of 1 / 100 / 200 / Custom.
p=one(p,
'''  mercFold.addView(runButton)
  // Separate purchase opt-in for mercenaries''',
'''  mercFold.addView(runButton)
  val autoFinishButton=Button(service).apply{
   text="▶ AUTO-FINISH · 200 MERCS"
   textSize=12f
   isAllCaps=false
   contentDescription="Start Mercenary Auto-Finish, targeting 200 confirmed attacks"
   setOnClickListener{
    if(isStopped||tapInFlight)return@setOnClickListener
    speedPrefs.edit().putBoolean("auto_finish_once",true).apply()
    close()
    runSequence()
   }
  }
  BetaChrome.button(autoFinishButton,BetaChrome.Role.PRIMARY)
  mercFold.addView(autoFinishButton)
  mercFold.addView(BetaChrome.caption(service,
   "Auto-Finish: keep attacking, wait for the actual cooldown, then resume "+
   "toward 200. STOP anytime. Uses your current speed, preset and gold limit."))
  // Separate purchase opt-in for mercenaries''',
'Auto-Finish button immediately below regular START')

s=one(s,
 ''' private var mercCooldownUntil=0L
 private var mercCooldownScans=0L''',
 ''' private var mercCooldownUntil=0L
 private var mercCooldownScans=0L
 private var mercAutoFinish=false
 private var mercCooldownSeen=false
 private var mercCooldownCycles=0''',
 'run status and cooldown state')

s=one(s,
 '''  completedRounds=0
  mercRestSeconds=''',
 '''  completedRounds=0
  mercCooldownSeen=false
  mercCooldownCycles=0
  mercRestSeconds=''',
 'new run resets timer state')

s=one(s,
 '''  requestedRounds=runPrefs.getInt("round_count",1).coerceIn(1,1000)''',
 '''  mercAutoFinish=runPrefs.getBoolean("auto_finish_once",false)
  if(mercAutoFinish)runPrefs.edit().remove("auto_finish_once").apply()
  requestedRounds=if(mercAutoFinish)200
   else runPrefs.getInt("round_count",1).coerceIn(1,1000)''',
 'one shot target without touching existing preference')

s=one(s,
 '''  report("Round 1/"+requestedRounds+" | Preset "+desiredPreset+''',
 '''  report((if(mercAutoFinish)"AUTO-FINISH: " else "")+
   "Round 1/"+requestedRounds+" | Preset "+desiredPreset+''',
 'run status')

s=one(s,
 '''  if(completedRounds>=requestedRounds){
   finishTaught("Completed "+completedRounds+"/"+requestedRounds+
    " rounds; each March returned to the map. Ready to STOP or Close.")''',
 '''  if(completedRounds>=requestedRounds){
   finishTaught((if(mercAutoFinish)
    "AUTO-FINISH complete: " else "Completed ")+
    completedRounds+"/"+requestedRounds+
    " confirmed rounds, with "+mercCooldownCycles+
    " countdown(s) observed. No more attacks.")''',
 'auto finish success')

s=one(s,
 '''  // Nothing from the prior run may be reused to authorize another touch.
  stage=0''',
 '''  if(mercAutoFinish && completedRounds==100)
   report("AUTO-FINISH: 100/200 confirmed. Watching for the game's "+
    "countdown; no fixed break duration or extra taps.")
  // Nothing from the prior run may be reused to authorize another touch.
  stage=0''',
 '100 round progress marker')

s=one(s,
 '''  if(stage==1 && mercCooldownUntil>now){''',
 '''  if(stage in 0..1 && mercCooldownUntil>now){''',
 'time hold valid from world map or target search')

s=one(s,
 '''  if(stage==1 && mercCooldownUntil>0L && now>=mercCooldownUntil){''',
 '''  if(stage in 0..1 && mercCooldownUntil>0L && now>=mercCooldownUntil){''',
 'resume in stage 0 or 1')

s=one(s,
 '''  if(now-mercCooldownScans<1200L){
   frame.recycle()''',
 '''  val inspectedStage=stage
  if(inspectedStage !in 0..1){
   frame.recycle()
   handler.postDelayed({taughtStep(current)},mercPace(300L))
   return
  }
  if(now-mercCooldownScans<1200L){
   frame.recycle()''',
 'stage-sensitive timer inspect')

s=one(s,
 '''      if(enabled&&taughtRun&&current==token&&stage==1){
       val warning=GameGuard.warning(ocr.text)''',
 '''      if(enabled&&taughtRun&&current==token&&stage==inspectedStage){
       val warning=GameGuard.warning(ocr.text)''',
 'allow stage0 cooldown recognition')

s=one(s,
 '''       val result=MercenaryCooldown.inspect(ocr.text,completedRounds)
       when{''',
 '''       val result=MercenaryCooldown.inspect(
        ocr.text,completedRounds,inspectedStage==1)
       when{''',
 'expected search context')

s=one(s,
 '''        result.waitMs!=null->{
         val duration=(result.waitMs+1600L).coerceAtMost(86400000L)
         mercCooldownUntil=SystemClock.elapsedRealtime()+duration''',
 '''        result.waitMs!=null->{
         val duration=(result.waitMs+1600L).coerceAtMost(86400000L)
         if(!mercCooldownSeen){
          mercCooldownSeen=true
          mercCooldownCycles++
         }
         mercCooldownUntil=SystemClock.elapsedRealtime()+duration''',
 'record actual cooldown, no guessed pause')

s=one(s,
 '''         report("Mercenary Search cooldown detected: "+''',
 '''         report((if(mercAutoFinish)"AUTO-FINISH " else "")+
          "Mercenary countdown detected: "+''',
 'countdown status')

s=one(s,
 '''   mercCooldownUntil=0L
   stageStartedAt=now
   report("Mercenary countdown finished. Checking Search Target again.")''',
 '''   mercCooldownUntil=0L
   mercCooldownSeen=false
   stageStartedAt=now
   report((if(mercAutoFinish)"AUTO-FINISH: " else "")+
    "Countdown finished. Verifying the game's next control before resuming.")''',
 'recheck normal screen after countdown')

# Optical state checker previously skipped cooldown OCR and instead
# repeated an unready screenshot until aborting.
s=one(s,
 '''      if(!verdict.ready){
       mercUnreadyFrames++
       stableVisualHits=0
       if(stage!=1 && mercUnreadyFrames>=3 &&''',
 '''      if(!verdict.ready){
       mercUnreadyFrames++
       stableVisualHits=0
       if(stage==1 ||
          (stage==0 && mercAutoFinish && completedRounds>=100)){
        inspectMercCooldown(frame,current)
        return@screenshotFrame
       }
       if(stage!=1 && mercUnreadyFrames>=3 &&''',
 'optical cooldown when expected screen is blocked')

# Saved positions: also consider cooldown overlay on map after first 100
# if the world map itself cannot be verified.
s=one(s,
 '''     if(stage==1 && !verdict.ready){
      stableVisualHits=0
      inspectMercCooldown(frame,current)
      return@screenshotFrame
     }''',
 '''     if(!verdict.ready &&
        (stage==1 ||
         (stage==0 && mercAutoFinish && completedRounds>=100))){
      stableVisualHits=0
      inspectMercCooldown(frame,current)
      return@screenshotFrame
     }''',
 'saved-target and post100 map cooldown')

# Optical target locator occasionally sees a Search page but no live Search
# button. After four misses, OCR its next frame instead of failing at ten.
s=one(s,
 '''     if(visualMisses>=10){
      abortTaught("Optical mode could not locate "+names[stage]+''',
 '''      if(stage==1 && visualMisses==4){
       screenshotFrame{timerFrame->
        if(!enabled||!taughtRun||current!=token||stage!=1){
         timerFrame?.recycle()
         return@screenshotFrame
        }
        if(timerFrame!=null)inspectMercCooldown(timerFrame,current)
        else handler.postDelayed({taughtStep(current)},mercPace(900L))
       }
       return@post
      }
      if(visualMisses>=10){
       abortTaught("Optical mode could not locate "+names[stage]+''',
 'optical missing search button timer cross-check')

assert 'text="▶ AUTO-FINISH · 200 MERCS"' in p
assert 'MercenaryCooldown.inspect(' in s
assert 'visualMisses==4' in s
assert 'mercAutoFinish=runPrefs.getBoolean' in s
service.write_text(s,encoding="utf-8")
panel.write_text(p,encoding="utf-8")
print("v0.62: one-tap AUTO-FINISH 200, session progress, optical and saved-mode cooldown detection")
