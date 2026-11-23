"""v1.23 restore Mercenary speed after simultaneous-march feature.

The v1.19 gate put EVERY first healthy march-count reading through a fixed
2300ms sleep. This dominates Average/Fast/Turbo, hiding speed differences.
Keep two independent live stable counts and their existing screenshot cadence.
Only the first matching-count verification needs a prompt retry; unknown/full
march states still retain conservative 2300ms polling. No spending, troop
preset, STOP, raid, or Street Wars changes.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1])/"app/src/main/java/com/styxy/bot/OneAttackService.kt"
s=p.read_text(encoding="utf-8")
old='''        report("Mercenaries waiting: "+reason+". No march dispatched.")
        handler.postDelayed({taughtStep(current)},2300L)'''
new='''        report("Mercenaries waiting: "+reason+". No march dispatched.")
        // The Android screenshot manager already enforces a safe 350-650ms+
        // capture interval (and backs off further if Android rate-limits).
        // Do not add an unconditional 2.3s delay to EVERY healthy march.
        // Two separate, matching live screenshots remain compulsory.
        val nextMarchCountPoll=if(safe && mercCountStable<2)80L else 2300L
        handler.postDelayed({taughtStep(current)},nextMarchCountPoll)'''
assert s.count(old)==1, f"v1.23 march confirmation anchor count {s.count(old)}"
s=s.replace(old,new,1)
assert "mercCountStable>=2" in s
assert "occupied!!<mercMarchMaximum" in s
assert "if(stage==0 && mapReady && mercMarchMaximum<5 && !mercGatePassed)" in s
assert "else 2300L" in s
assert "screenshotInterval=maxOf(baseScreenshotInterval,learnedScreenshotMinMs" in s
assert "if(taughtRun && taughtSpeed==3 && !mercConservative)350L" in s
assert "finalPurchaseAmountsMatch" not in s or "mercGoldBudget" in s
p.write_text(s,encoding="utf-8")
print("v1.23: skip 2300ms wait on healthy first march count; preserve two-frame match, screenshot backoff and unavailable-march wait.")
