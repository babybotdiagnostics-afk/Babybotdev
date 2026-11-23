from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
def change(old,new):
 global s
 assert s.count(old)==1, "Expected exactly one source location: "+old[:80]
 s=s.replace(old,new)
change(' private var presetTemplate: Bitmap? = null', ' private var presetTemplate: Bitmap? = null\n private var presetUnselected: Bitmap? = null')
change(' private fun presetImageFile() = java.io.File(filesDir, "preset_selected_ring.png")', ' private fun presetImageFile() = java.io.File(filesDir, "preset_selected_ring.png")\n private fun unselectedImageFile() = java.io.File(filesDir, "preset_unselected_ring.png")')
change('  try { presetTemplate=BitmapFactory.decodeFile(presetImageFile().absolutePath) } catch (_: Exception) { }','  try { presetTemplate=BitmapFactory.decodeFile(presetImageFile().absolutePath) } catch (_: Exception) { }\n  try { presetUnselected=BitmapFactory.decodeFile(unselectedImageFile().absolutePath) } catch (_: Exception) { }')
change('  return presetTemplate != null && presetCalibratedFor == number','  return presetTemplate != null && presetCalibratedFor == number')
change('    val reference = presetTemplate\n    if(!presetReady() || reference == null) {', '    val reference = presetTemplate\n    val unselectedReference = presetUnselected\n    if(!presetReady() || reference == null || unselectedReference == null) {')
change('status.text="DRY RUN · Preset $preset not calibrated. Select its glowing ring and draw a tight sample box while selected."', 'status.text="DRY RUN · Preset $preset needs BOTH selected and unselected reference images."')
change('     val similarity=try { ringSimilarity(frame,reference) } catch (_:Exception) { 0.0 }','     val similarity=try { ringSimilarity(frame,reference) } catch (_:Exception) { 0.0 }\n     val other=try { ringSimilarity(frame,unselectedReference) } catch (_:Exception) { 0.0 }')
change('      consecutivePresetMatches = if (similarity >= 0.93) consecutivePresetMatches + 1 else 0\n      val percent = "%.0f".format(similarity*100)\n      status.text = if(consecutivePresetMatches >= 2)\n       "DRY RUN · Preset $preset visually matched ($percent%, 2+ frames). Verify troops manually."\n       else "DRY RUN · Preset $preset NOT verified ($percent%). Need 93% on two frames."',
'''      // Relative score compensates for screen changes outside the small selection ring.
      val advantage = similarity - other
      consecutivePresetMatches = if(advantage >= 0.035) consecutivePresetMatches + 1 else 0
      val margin = "%.1f".format(advantage*100)
      status.text = if(consecutivePresetMatches >= 2)
       "DRY RUN · Preset $preset ring matches SELECTED (+$margin pts, 2 frames). Confirm troops manually."
       else "DRY RUN · Preset $preset NOT verified (selected advantage $margin pts). No actions sent."''')
change('status.text = if (presetReady()) "Saved selected-ring reference ready for comparison" else "Select the preset in game, then draw tightly around its glowing gold ring."',
'''status.text = if (presetReady() && presetUnselected != null)
      "Two preset references ready. Dry run compares selected vs unselected."
      else if (presetReady()) "Selected ring saved. Change game to another preset, then tap CAPTURE UNSELECTED."
      else "Select your preset in game, then draw tightly around the glowing ring."''')
change('     presetTemplate=sample\n     presetCalibratedFor', '     presetTemplate=sample\n     presetUnselected=null\n     unselectedImageFile().delete()\n     presetCalibratedFor')
change('     status.text="Saved highlighted ring reference for Preset $presetCalibratedFor"', '     status.text="Selected ring saved. Switch to ANOTHER preset in game, then tap CAPTURE UNSELECTED."')
change('     presetTemplate=null\n     presetCalibratedFor=0','     presetTemplate=null\n     presetUnselected=null\n     unselectedImageFile().delete()\n     presetCalibratedFor=0')
change('  val dryRunButton = Button(this).apply {',
'''  val captureUnselected = Button(this).apply {
   text="CAPTURE UNSELECTED PRESET"
   setOnClickListener {
    if (!presetReady() || presetArea == null) {
     status.text="First select your preset in the game and draw around its glowing selection ring."
    } else {
     val current=preview.regionBitmap(presetArea!!)
     if(current == null) status.text="No screenshot available. Start capture and show the attack screen."
     else try {
      java.io.FileOutputStream(unselectedImageFile()).use { check(current.compress(Bitmap.CompressFormat.PNG,100,it)) }
      val selected=presetTemplate!!
      val scaled=Bitmap.createScaledBitmap(current,selected.width,selected.height,false)
      val diff=ringSimilarityFromTwo(scaled,selected)
      scaled.recycle()
      if(diff < 0.035) {
       unselectedImageFile().delete()
       status.text="The two samples are too similar. Select a DIFFERENT preset and try again."
      } else {
       presetUnselected=current
       status.text="Unselected ring saved. Difference "+ "%.1f".format(diff*100)+" pts. Compare in dry run."
      }
     } catch(e:Exception) { status.text="Could not save unselected sample: "+e.message }
    }
   }
  }
  val dryRunButton = Button(this).apply {''')
change('  root.addView(dryRunButton);root.addView(nextStep);root.addView(clear);root.addView(stop)',
'  root.addView(captureUnselected);root.addView(dryRunButton);root.addView(nextStep);root.addView(clear);root.addView(stop)')
change(' fun setFrame(b:Bitmap){frame=b;invalidate()}',
''' fun setFrame(b:Bitmap){frame=b;invalidate()}
 fun regionBitmap(r:RectF):Bitmap? {
  val b=frame ?: return null
  val area=toFrameRect(r,b) ?: return null
  return Bitmap.createBitmap(b,area.left,area.top,area.width(),area.height())
 }''')
change(' private fun ringSimilarity(frame: Bitmap, template: Bitmap): Double {',
''' private fun ringSimilarityFromTwo(a:Bitmap,b:Bitmap):Double {
  var total=0.0;var count=0
  for(y in 0 until b.height step 2) for(x in 0 until b.width step 2) {
   val u=a.getPixel(x,y); val v=b.getPixel(x,y)
   total += (kotlin.math.abs(Color.red(u)-Color.red(v))+
    kotlin.math.abs(Color.green(u)-Color.green(v))+
    kotlin.math.abs(Color.blue(u)-Color.blue(v)))/765.0
   count++
  }
  return if(count>0) total/count else 0.0
 }
 private fun ringSimilarity(frame: Bitmap, template: Bitmap): Double {''')
s=s.replace('STYXY BOT · V0.11','STYXY BOT · V0.12')
p.write_text(s)
