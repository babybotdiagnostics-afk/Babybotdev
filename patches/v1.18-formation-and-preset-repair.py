"""Restore the Raid-specific preset row and final formation recognition."""
from pathlib import Path
import sys
root = Path(sys.argv[1]) / "app/src/main/java/com/styxy/bot"

# The raid formation can shift the numbered row on Pixel and other layouts.
# Existing Mercenary and Season Farming callers retain the original scan.
preset = root / "GamePresetRow.kt"
p = preset.read_text()
a = p.index(" private fun locate(frame:Bitmap,number:Int):Row? {")
b = p.index(" fun target(frame:Bitmap,number:Int):Target? {", a)
p = p[:a] + ''' private fun locate(frame:Bitmap,number:Int,raidLayout:Boolean):Row? {
  if(frame.width<400||frame.height<750||number !in 1..10)return null
  for(scanPass in 0..(if(raidLayout)1 else 0)) {
   var best:Row?=null
   var bestScore=-1.0
   for(layout in layouts) {
    if(number>layout.xs.size)continue
    val low=if(scanPass==0)layout.start
     else (layout.start-.070f).coerceAtLeast(.18f)
    val high=if(scanPass==0)layout.end
     else (layout.end+.100f).coerceAtMost(.54f)
    val scans=if(scanPass==0)32 else 105
    for(step in 0..scans) {
     val y=frame.height*(low+(high-low)*step/scans.toFloat())
     val scores=layout.xs.map{rim(frame,it*frame.width,y,layout.radius)}
     // Wide fallback requires stronger ring evidence because more UI
     // rows are searched. Never infer off-screen presets 7-10.
     val threshold=(if(layout.xs.size==6)43.0 else 58.0)+
      (if(scanPass==0)0.0 else 12.0)
     val contiguous=scores.takeWhile{it>threshold}.size
     if(contiguous<maxOf(if(raidLayout)3 else 2,number))continue
     val score=contiguous*1000.0+scores.take(contiguous).sum()
     if(score>bestScore){bestScore=score;best=Row(layout,y)}
    }
   }
   if(best!=null)return best
  }
  return null
 }
''' + p[b:]
p = p.replace("fun target(frame:Bitmap,number:Int)",
              "fun target(frame:Bitmap,number:Int,raidLayout:Boolean=false)")
p = p.replace("fun selected(frame:Bitmap,number:Int)",
              "fun selected(frame:Bitmap,number:Int,raidLayout:Boolean=false)")
assert p.count("locate(frame,number)") == 2 and p.count("target(frame,number)") == 0
p = p.replace("locate(frame,number)", "locate(frame,number,raidLayout)")
p = p.replace("target(frame,number)", "target(frame,number,raidLayout)")
preset.write_text(p)

# Raiding final stage: the target-specific words are absent from the
# formation, so use visually verified formation chrome and locate the
# green final rectangle. The pre-existing two-frame guard still applies.
optical = root / "RaidOpticalTargets.kt"
o = optical.read_text()
marker = "  try {\n   reader.process(InputImage.fromBitmap(frame, 0))"
assert o.count(marker)==1  # locate(); readMarchSlots() scans its own HUD crop
o = o.replace(marker, '''  if(stage==6) {
   val finish=locateFinalRaidAction(frame)
   if(finish!=null){done(finish);return}
  }
''' + marker,1)
marker = " private fun decide(frame: Bitmap, recognized: Text, stage: Int): Hit? {"
assert o.count(marker)==1
new = ''' /**
  * Last formation action is a broad GREEN bottom button. Earlier OCR
  * demanded the name Dune Destroyer on this entirely different screen.
  * Require the independent Raid-formation visual proof (and no Battle
  * Details header), then locate the button pixels rather than guessing.
  * Returns a non-fast hit, so two distinct screenshots must agree.
  */
 private fun locateFinalRaidAction(frame:Bitmap):Hit? {
  if(locateRaidFormationBack(frame)==null)return null
  val w=frame.width;val h=frame.height
  val left=(w*.54f).toInt()
  val right=(w*.97f).toInt()
  val top=(h*.90f).toInt()
  val bottom=(h*.989f).toInt()
  val dx=(w/260).coerceAtLeast(2)
  val dy=(h/500).coerceAtLeast(2)
  data class Band(val y:Int,val x0:Int,val x1:Int)
  val rows=ArrayList<Band>()
  for(y in top until bottom step dy) {
   var first=-1;var last=-1;var good=0
   for(x in left until right step dx) {
    if(green(frame.getPixel(x,y))) {
     if(first<0)first=x
     last=x
     good++
    }
   }
   if(first>=0 && good*dx>=w*.16f && last-first>=w*.15f)
    rows.add(Band(y,first,last))
  }
  if(rows.size<4)return null
  val groups=ArrayList<MutableList<Band>>()
  for(row in rows) {
   if(groups.isEmpty()||row.y-groups.last().last().y>dy*2)
    groups.add(mutableListOf(row))
   else groups.last().add(row)
  }
  val candidates=groups.filter {
   it.size>=4 && it.last().y-it.first().y>=h*.009f
  }
  if(candidates.size!=1)return null
  val group=candidates.first()
  val middle=group[group.size/2]
  val nx=(middle.x0+middle.x1)*.5f/w
  val ny=(group.first().y+group.last().y)*.5f/h
  if(nx !in .57f.. .95f || ny !in .90f.. .989f)return null
  return Hit(nx,ny,"Green Raid button on verified troop formation")
 }

'''
o = o.replace(marker,new+marker,1)
old = '''   6 -> if (!hasDune) null else
     select(frame,items,"Send raid from troop composer",.87f,.99f,true,
            predicate={it=="raid"})?.copy(fastVerified=true)'''
replacement = '''   6 -> if (locateRaidFormationBack(frame)==null) null else
     select(frame,items,"Send raid from troop composer",.87f,.99f,true,
            predicate={it=="raid"})'''
assert o.count(old)==1
o=o.replace(old,replacement,1)
assert "locateFinalRaidAction(frame)" in o
optical.write_text(o)
print("Restored Raid preset recognition and the verified final Raid action.")
