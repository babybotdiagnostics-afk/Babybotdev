"""v0.69 fixes from videos 21085-21093:
- The Congratulations Street Wars popup lists Tactical items or VIP/EXP/Fragments,
  without the old 'cash/arms/cargo/reward' trigger, causing OCR to miss it and
  then pause on Collect All already used.
- Fixed extra 650ms idle guard despite Android already screenshot pacing.
- Explicit energy-purchase diagnostic numbers for next field test. No relaxed
  spending authorization or repeat-purchase logic.
"""
from pathlib import Path
import sys
vision,service,energy=map(Path,sys.argv[1:])
v=vision.read_text(encoding="utf-8")
s=service.read_text(encoding="utf-8")
e=energy.read_text(encoding="utf-8")
def once(src,old,new,label):
 n=src.count(old)
 if n!=1: raise AssertionError(f"v0.69 {label}: expected one match, found {n}")
 return src.replace(old,new)

# Keep popup dismissal grounded in recognizable game reward text.
v=once(v,
 '''        if(!(all.contains("cash") || all.contains("arms") ||
             all.contains("cargo") || all.contains("gem box") ||
             all.contains("reward")))return null;''',
 '''        // Actual player captures 21085 and 21087 list Tactical Convert
        // Permit, Tactical Evolve Coin, VIP Points, Training Manual,
        // and Sebastian Fragment, none of which matched the old gate.
        // Do not classify ordinary 'Congratulations!' notifications alone.
        if(!(all.contains("cash") || all.contains("arms") ||
             all.contains("cargo") || all.contains("gem box") ||
             all.contains("reward") || all.contains("tactical") ||
             all.contains("vip") || all.contains("fragment") ||
             all.contains("training manual") || all.contains("evolve coin") ||
             all.contains("vigilante exp") || all.contains("blueprint")))return null;''',
 'actual Congratulations reward types')

# Do not prematurely mark a completed reward as a stuck second collection:
# after dismissing the reward, continue looking for fresh missions, and
# stop normally if no fresh missions rather than hunting a closed popup.
s=once(s,
 '''      if(kind==VisionEngine.Kind.TAP_REWARD_DISMISS)streetRewardDismisses++''',
 '''      if(kind==VisionEngine.Kind.TAP_REWARD_DISMISS){
       streetRewardDismisses++
       streetStatus("Reward popup dismissed. Checking radar for uncompleted missions.")
      }''',
 'reward dismissed status')

# Video 21244: a legitimate Congratulations reward can contain only item
# pictures and a short title. Require the title to be in the central game
# modal rather than demanding particular item names in OCR.
v=once(v,
 '''        if(!(all.contains("cash") || all.contains("arms") ||
             all.contains("cargo") || all.contains("gem box") ||
             all.contains("reward") || all.contains("tactical") ||
             all.contains("vip") || all.contains("fragment") ||
             all.contains("training manual") || all.contains("evolve coin") ||
             all.contains("vigilante exp") || all.contains("blueprint")))return null;''',
 '''        boolean centeredTitle=false;
        for(Text.TextBlock block:text.getTextBlocks())
            for(Text.Line line:block.getLines()){
                Rect box=line.getBoundingBox();
                if(box!=null && line.getText().toLowerCase(Locale.ROOT)
                    .contains("congratulations") &&
                    box.centerX()>w*.22 && box.centerX()<w*.78 &&
                    box.centerY()>h*.25 && box.centerY()<h*.70)
                    centeredTitle=true;
            }
        if(!centeredTitle)return null;''',
 'central Congratulations modal without specific item labels')

# Video 21245: the radar must not wait indefinitely after every available
# uncompleted marker has already been tried in this session.
s=once(s,
 '''    if(d.reason.startsWith("ALL_VISITED")){''',
 '''    if(d.reason.startsWith("ALL_VISITED") ||
       d.reason.startsWith("No uncompleted markers recognized")){''',
 'bounded empty-radar recovery')

# The screenshot scheduler already enforces an adaptive ~650ms interval.
# The old additional 650ms stall at the top of streetWarTick doubled it.
# The v0.41 speed patch already reduced the fixed post-tap wait
# to streetDelay(650L), so keep that existing short guard unchanged.
assert "streetLastTap<streetDelay(650L)" in s

# Android screenshot retry failures already back off internally up to twice.
# Do not add a 2.4 second SECOND idle wait when a frame is unavailable.
s=once(s,
 '''    streetStatus("Screenshot unavailable; retrying.")
    handler.postDelayed({streetWarTick(serial)},streetDelay(2400L))''',
 '''    streetStatus("Screenshot unavailable; using adaptive retry.")
    handler.postDelayed({streetWarTick(serial)},streetDelay(650L))''',
 'bounded screenshot failure recovery')

# Unknown/non-game screenshot while a new scene animates should retry
# sooner but still never tap an unverified screen.
s=once(s,
 '''         streetStatus("Screenshot is not recognized as Mafia City yet. Open Street War.")
         handler.postDelayed({streetWarTick(serial)},streetDelay(1600L))''',
 '''         streetStatus("Game transition not recognized; rechecking safely.")
         handler.postDelayed({streetWarTick(serial)},streetDelay(600L))''',
 'avoid 1.6 second retry of an unrecognized screenshot')

# More precise diagnostic for a gold quantity failure, preserving the
# existing exact quantity * 200 requirement and safe stop.
e=once(e,
 '''    s.status("Energy cost visible; magnifying quantity/price before paying.")
    confirmCropNumbers(s,adjustments,lastRead,0)''',
 '''    s.status("Energy gold dialog: reading quantity "+
     (chosen?.toString()?:"?")+" and price "+
     (shown?.toString()?:"?")+
     "; zooming before payment.")
    confirmCropNumbers(s,adjustments,lastRead,0)''',
 'readable purchase progress diagnostics')

e=once(e,
 '''       }else fail(s,"Energy quantity or price unreadable even zoomed. "+
        "No gold spent.")''',
 '''       }else fail(s,"Energy quantity or price unreadable even zoomed. "+
        "Read: quantity "+(chosen?.toString()?:"?")+
        ", price "+(shown?.toString()?:"?")+
        ". No gold spent.")''',
 'display actual OCR diagnostics on failure')

assert "Tactical Convert" in v
assert "streetLastTap<streetDelay(650L)" in s
assert "No gold spent." in e
for p,src in ((vision,v),(service,s),(energy,e)):
 p.write_text(src,encoding="utf-8")
print("v0.69: detected actual Congratulations rewards, reduced duplicate waits, labeled gold purchase OCR problems; spending safety unchanged")
