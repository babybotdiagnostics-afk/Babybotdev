"""v0.44 increase Mercenary action cadence 30%, without changing Street War
or weakening visual, march-slot, foreground or safety checks.

30% higher scheduled rate means shorter waits by 1/1.30 = 10/13;
simply cutting 30% from timings would mean ~43% higher rate.
"""
from pathlib import Path
import re
import sys

service=Path(sys.argv[1])
panel=Path(sys.argv[2])
s=service.read_text(encoding="utf-8")
ui=panel.read_text(encoding="utf-8")

def once(src,old,new,name):
    n=src.count(old)
    if n!=1:
        raise AssertionError(f"v0.44 {name}: expected exactly 1 anchor, found {n}: {old[:110]}")
    return src.replace(old,new)

s=once(s," private var taughtSpeed=1",
""" private var taughtSpeed=1
 // Increase speed for EVERY Mercenary preset by 30% in scheduled action rate.
 // 10/13 duration scaling is exact; never shorten gesture dwell or wait-for-march.
 private fun mercPace(delayMs:Long):Long =
  (delayMs*10L/13L).coerceAtLeast(10L)""","merc pacing helper")

# The accessibility screenshot scheduler is shared by Street War. Scale only
# its Mercenary branch; let the adaptive Android screenshot throttle win.
s=once(s,
"""   } else when(taughtSpeed){
   0->572L;1->420L;2->284L;else->192L
  }""",
"""   } else mercPace(when(taughtSpeed){
   0->572L;1->420L;2->284L;else->192L
  })""","Mercenary screenshot pacing")

# Adjust the entire taught Mercenary mode, not the unrelated Street War mode
# and not the legacy single-attack/test function or the five-slot wait.
start=s.index(" private fun armTaught(){")
end=s.index(" private fun diagnose(",start)
part=s[start:end]
speed_expr=re.compile(r'when\(taughtSpeed\)\{[^{}]*\}')
count=0
def pace_expr(m):
    global count
    count+=1
    return "mercPace("+m.group(0)+")"
# screenshotFrame() is a shared Merc/Street War scheduler and already has
# a separately scaled Merc-only branch above. Do not double-scale it or
# reduce Android's adaptive failure backoff.
shot_start=part.index(" private fun screenshotFrame(")
shot_end=part.index(" private fun finishTaught(",shot_start)
part=(speed_expr.sub(pace_expr,part[:shot_start])
      +part[shot_start:shot_end]
      +speed_expr.sub(pace_expr,part[shot_end:]))
if count<10 or count>20:
    raise AssertionError(f"v0.44 unexpected number of Mercenary speed expressions: {count}")

# The main physical tap loop has TWO human-like waits not in a when-expression.
part=once(part,
"""       handler.postDelayed({taughtStep(current)},betweenSteps)""",
"""       handler.postDelayed({taughtStep(current)},mercPace(betweenSteps))""",
"post-touch cadence")
part=once(part,"""  },leadIn)""","""  },mercPace(leadIn))""","pre-touch cadence")
# Deliberately DO NOT accelerate the gesture's 58-150ms finger-on-screen dwell:
# very short Android gestures can be dropped. We are speeding the idle waits.
assert "val dwell=if(taughtSpeed==3)" in part
assert "handler.postDelayed({taughtStep(current)},3000L)" in part
s=s[:start]+part+s[end:]

ui=once(ui,
"""  val speedLabel=BetaChrome.caption(service,"Mercenary speed")""",
"""  val speedLabel=BetaChrome.caption(service,
   "Mercenary speed · action timing ~30% faster")""","speed control label")

assert "mercPace(when(taughtSpeed){0->480L" in s
assert "mercPace(when(taughtSpeed){0->720L" in s
assert "mercPace(betweenSteps)" in s
assert "mercPace(leadIn)" in s
assert "else mercPace(when(taughtSpeed){" in s
assert "3000L" in s and "slotWaiting" in s
service.write_text(s,encoding="utf-8")
panel.write_text(ui,encoding="utf-8")
print(f"v0.44 applied: 30% Mercenary pacing speedup across all 4 modes ({count} speed-dependent waits), safety and march-slot waits unchanged")
