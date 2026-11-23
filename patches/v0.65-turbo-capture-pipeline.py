"""v0.65: remove real Turbo bottlenecks identified in screen recordings 21014/21015.

The UI had already recognized Search Target with 97% confidence but required
another full Android screenshot. Requesting frames every ~65ms also triggered
Samsung/Android screenshot rate limits and *another* ~1s UI retry. This patch:
- respects an adaptive minimum screenshot cadence (Mercenary only);
- retries Android error 3 internally instead of adding a second outer delay;
- permits one-screen navigation for verified high-confidence optical stages;
- recognizes a visible world map as successful march return in Turbo.
Preset, March, gold purchase and all popup verifications remain unchanged.
Conservative and Street War speed values are unchanged.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8")
def once(old,new,label):
 global s
 n=s.count(old)
 if n!=1: raise AssertionError(f"v0.65 {label}: expected 1 anchor, found {n}")
 s=s.replace(old,new)

once(
 ' private fun screenshotFrame(callback:(Bitmap?)->Unit){',
 ' private fun screenshotFrame(retries:Int=0,callback:(Bitmap?)->Unit){',
 'internal screenshot retry signature'
)
once(
 '  val screenshotInterval=maxOf(baseScreenshotInterval,learnedScreenshotMinMs)',
 '''  // The previous Turbo branch requested ~65ms screenshots; Android
  // rejected them, forcing expensive full-loop retries. Respect an
  // empirically conservative floor only DURING Mercenary runs.
  val screenshotInterval=maxOf(baseScreenshotInterval,learnedScreenshotMinMs,
   if(taughtRun)650L else 0L)''',
 'avoid repeated Android screenshots faster than accepted cadence'
)
once(
 '''        val prior=maxOf(learnedScreenshotMinMs,
         when(taughtSpeed){0->572L;1->420L;2->284L;else->192L})
        learnedScreenshotMinMs=(prior*1.35).toLong()
         .coerceIn(650L,1500L)''',
 '''        val prior=maxOf(learnedScreenshotMinMs,650L)
        learnedScreenshotMinMs=(prior+120L).coerceIn(650L,1500L)''',
 'gradual Android screenshot backoff'
)
once(
 '''       report("Screenshot unavailable (Android "+errorCode+"). "+
        (if(errorCode==3)"Adaptive screenshot interval "+
          learnedScreenshotMinMs+"ms."
         else "Retrying..."))
       callback(null)''',
 '''       // Android error 3 means the next frame was requested too soon.
       // Retry inside the SAME screenshot request: the outer Mercenary
       // state machine must not add its separate 1080ms null-frame delay.
       if(errorCode==3 && taughtRun && retries<2){
        screenshotFrame(retries+1,callback)
        return
       }
       report("Screenshot unavailable (Android "+errorCode+"). "+
        (if(errorCode==3)"Adaptive screenshot interval "+
          learnedScreenshotMinMs+"ms."
         else "Retrying..."))
       callback(null)''',
 'retries handled within one live frame request'
)
once(
 'if(stableVisualHits>=requiredHits){',
 '''// A strong, independently screen-verified live navigation target
     // needs no redundant second screenshot on Turbo. Other controls
     // retain their existing multi-frame verification.
     val hitsNeeded=if(taughtSpeed==3 && !mercConservative &&
        expectedStep in 0..2 && hit.confidence>=.965)1 else requiredHits
     if(stableVisualHits>=hitsNeeded){''',
 'skip redundant optical confirmation for high confidence navigation'
)

once(
 '''      if(mapReturnStable>=2){
       report("March returned to visible map; confirming round.")''',
 '''      if(mapReturnStable>=
         (if(taughtSpeed==3 && !mercConservative)1 else 2)){
       report("March returned to visible map; confirming round.")''',
 'avoid redundant visual map return screenshots'
)
# Kotlin trailing lambdas require the callback to remain the final argument.
once('EnergyRecovery(this,{callback->screenshotFrame(callback)})',
     'EnergyRecovery(this,{callback->screenshotFrame(callback=callback)})',
     'EnergyRecovery callback explicitly named')
assert "if(taughtRun)650L else 0L" in s
assert "screenshotFrame(retries+1,callback)" in s
assert "hit.confidence>=.965" in s
assert "taughtSpeed==3 && !mercConservative)1 else 2" in s
assert "mapReturnStable" in s and "marchAttempts" in s
p.write_text(s,encoding="utf-8")
print("v0.65 Turbo: adaptive Android capture, internal error-3 retry, single-frame high confidence navigation; no changes to spending/march/preset gates")
