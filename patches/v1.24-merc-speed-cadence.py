"""v1.24 gently accelerate Mercenary modes while retaining Android backoff.

After v1.23 removes an unnecessary 2.3s first-count hold, the shared
650ms screenshot floor still makes Average and Fast feel alike. Give
Average and Fast distinct moderate capture floors, and nudge Turbo
slightly. The existing screenshot request throttle, rate-limit recovery,
two-frame march count, preset/attack verification, STOP, purchase guards,
Street Wars, raids, and Conservative remain unchanged.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1])/"app/src/main/java/com/styxy/bot/OneAttackService.kt"
s=p.read_text(encoding="utf-8")
old='''  val screenshotInterval=maxOf(baseScreenshotInterval,learnedScreenshotMinMs,
   if(taughtRun && taughtSpeed==3 && !mercConservative)350L
   else if(taughtRun||streetEnabled)650L else 0L)'''
new='''  // Moderate Mercenary cadence improvements, without forcing screenshots
  // faster than Android allows: learnedScreenshotMinMs and retry backoff
  // continue to take precedence.
  val mercScreenshotFloor=if(taughtRun && !mercConservative)
   when(taughtSpeed){1->540L;2->480L;3->315L;else->650L}
   else 650L
  val screenshotInterval=maxOf(baseScreenshotInterval,learnedScreenshotMinMs,
   if(taughtRun)mercScreenshotFloor else if(streetEnabled)650L else 0L)'''
assert s.count(old)==1,"Screenshot schedule from v0.94 has moved"
s=s.replace(old,new,1)
assert "if(errorCode==3 && (taughtRun||streetEnabled) && retries<2)" in s
assert "if(taughtRun)mercScreenshotFloor else if(streetEnabled)650L" in s
assert "learnedScreenshotMinMs" in s
assert "mercCountStable>=2" in s
assert "mercMarchMaximum" in s
assert "nextMarchCountPoll=if(safe && mercCountStable<2)80L else 2300L" in s
assert "mercConservative" in s
p.write_text(s,encoding="utf-8")
print("v1.24: Average 540ms, Fast 480ms, Turbo 315ms screenshot floor; Adaptive backoff and screen/financial guards preserved.")
