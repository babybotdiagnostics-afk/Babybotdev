"""Mercenary-only optical tuning, bounds-based taps and passive trace."""
from pathlib import Path
import sys
root=Path(sys.argv[1]); src=root/"app/src/main/java/com/styxy/bot"
finder=src/"AdaptiveTapFinder.kt"; f=finder.read_text()
assert f.count("data class Hit(val x:Float,val y:Float,val confidence:Double,val margin:Double)")==1
f=f.replace("data class Hit(val x:Float,val y:Float,val confidence:Double,val margin:Double)","data class Hit(val x:Float,val y:Float,val confidence:Double,val margin:Double, val bounds:android.graphics.Rect?=null)")
f=f.replace("val limits=when(step){","val limits=when(step){")
needle="    val sampleGridX=10"
assert f.count(needle)==1
f=f.replace(needle,"""    val tuning=MercenaryOpticalTuning.read(context)
    // Expand or contract the default stage band about its center.
    val cx=(limits[0]+limits[1])/2f
    val cy=(limits[2]+limits[3])/2f
    val halfX=(limits[1]-limits[0])*tuning.area/200f
    val halfY=(limits[3]-limits[2])*tuning.area/200f
    limits[0]=(cx-halfX).coerceIn(0f,1f)
    limits[1]=(cx+halfX).coerceIn(0f,1f)
    limits[2]=(cy-halfY).coerceIn(0f,1f)
    limits[3]=(cy+halfY).coerceIn(0f,1f)
"""+needle)
assert f.count("if(bestScore<.84 || bestScore-secondScore<.016)return null")==1
f=f.replace("if(bestScore<.84 || bestScore-secondScore<.016)return null","if(bestScore<tuning.confidence/100.0 || bestScore-secondScore<.016)return null")
f=f.replace("bestScore,bestScore-secondScore)","bestScore,bestScore-secondScore,android.graphics.Rect(\n      (bestX*scaleX).toInt(),(bestY*scaleY).toInt(),\n      ((bestX+bestW)*scaleX).toInt(),((bestY+bestH)*scaleY).toInt()))")
finder.write_text(f)
auto=src/"AutoMercenaryTargets.kt"; a=auto.read_text()
assert a.count("val description: String)")==1
a=a.replace("val description: String)","val description: String, val bounds:android.graphics.Rect?=null)")
a=a.replace("return Hit(centerX,centerY,(.87+min(.10,bestScore/2000.0)),label)","""return Hit(centerX,centerY,(.87+min(.10,bestScore/2000.0)),label,
   android.graphics.Rect(sx+winner.left*step,sy+winner.top*step,
    min(screenW,sx+(winner.right+1)*step),min(screenH,sy+(winner.bottom+1)*step)))""")
# Map search and preset do not have measured button bounds: retain their existing tap behavior.
# Apply search-area tuning to live color-component zones too.
a=a.replace("fun locate(frame:Bitmap,stage:Int,presetNumber:Int):Hit?{",
 """fun locate(frame:Bitmap,stage:Int,presetNumber:Int,area:Int=100):Hit?{""")
a=a.replace("  minAspectRatio:Float=1.25f\n ):Hit? {",
 """  minAspectRatio:Float=1.25f,
  area:Int=100
 ):Hit? {""")
# Expand or contract the live component search region, never exceeding the frame.
a=a.replace("  val sx=max(1,(screenW*x0).toInt().coerceIn(0,screenW-1))",
 """  val factor=area.coerceIn(60,180)/100f
  val mx=(x0+x1)/2f;val my=(y0+y1)/2f
  val ax0=(mx-(x1-x0)*factor/2f).coerceIn(0f,1f)
  val ax1=(mx+(x1-x0)*factor/2f).coerceIn(0f,1f)
  val ay0=(my-(y1-y0)*factor/2f).coerceIn(0f,1f)
  val ay1=(my+(y1-y0)*factor/2f).coerceIn(0f,1f)
  val sx=max(1,(screenW*ax0).toInt().coerceIn(0,screenW-1))""")
a=a.replace("(screenH*y0).toInt()","(screenH*ay0).toInt()").replace("(screenW*x1).toInt()","(screenW*ax1).toInt()").replace("(screenH*y1).toInt()","(screenH*ay1).toInt()")
a=a.replace('''      "Mercenary search: green button")''',
 '''      "Mercenary search: green button",area=area)''')
a=a.replace("minWidthFraction=.27f,minHeightFraction=.013f,minAspectRatio=2.3f)",
            "minWidthFraction=.27f,minHeightFraction=.013f,minAspectRatio=2.3f,area=area)")
a=a.replace('''      "Troop composer: green March button",.085f)''',
 '''      "Troop composer: green March button",.085f,area=area)''')
auto.write_text(a)
panel=src/"TeachPanel.kt"; p=panel.read_text()
anchor="  opticalTools.addView(samplesStatus)"
assert p.count(anchor)==1
p=p.replace(anchor,anchor+"""
  val opticalPrefs=service.getSharedPreferences("styxy_merc_optical",Context.MODE_PRIVATE)
  fun opticalSlider(label:String,key:String,initial:Int,low:Int,high:Int){
   val value=TextView(service).apply{setTextColor(Color.CYAN);textSize=11f}
   val bar=android.widget.SeekBar(service).apply{
    max=high-low
    progress=opticalPrefs.getInt(key,initial).coerceIn(low,high)-low
   }
   fun show(){value.text=label+": "+(bar.progress+low)+(if(key=="area")"%" else "% match")}
   show()
   bar.setOnSeekBarChangeListener(object:android.widget.SeekBar.OnSeekBarChangeListener{
    override fun onProgressChanged(v:android.widget.SeekBar?,progress:Int,fromUser:Boolean){
     if(fromUser){opticalPrefs.edit().putInt(key,progress+low).apply();show()}
    }
    override fun onStartTrackingTouch(v:android.widget.SeekBar?){}
    override fun onStopTrackingTouch(v:android.widget.SeekBar?){}
   })
   opticalTools.addView(value);opticalTools.addView(bar)
  }
  opticalSlider("Search area","area",100,60,180)
  opticalSlider("Recognition confidence","confidence",84,72,96)
""")
panel.write_text(p)
service=src/"OneAttackService.kt"; s=service.read_text()
old="""AdaptiveTapFinder.Hit(live.x,live.y,live.confidence,.10)"""
assert s.count(old)==1
s=s.replace(old,"AdaptiveTapFinder.Hit(live.x,live.y,live.confidence,.10,live.bounds)")
s=s.replace("AutoMercenaryTargets.locate(frame,expectedStep,desiredPreset)","AutoMercenaryTargets.locate(frame,expectedStep,desiredPreset,MercenaryOpticalTuning.read(this).area)")
old=" private var visualTapY=-1f"
assert s.count(old)==1
s=s.replace(old,old+"\n private var visualTapBounds:android.graphics.Rect?=null")
old="""    visualMisses=0
    // A recognized map button"""
assert s.count(old)==1
s=s.replace(old,"""    val opticalSettings=MercenaryOpticalTuning.read(this)
    if(hit.confidence<opticalSettings.confidence/100.0){
     visualMisses++
     stableVisualHits=0
     MercenaryOpticalTuning.trace(this,"reject stage="+expectedStep+" confidence="+hit.confidence+
      " required="+opticalSettings.confidence+" frame="+frameWidth+"x"+frameHeight)
     handler.postDelayed({taughtStep(current)},mercPace(200L))
     return@post
    }
    visualMisses=0
    // A recognized map button""")
old="""     visualTapY=y
     stableVisualHits=0"""
assert s.count(old)==1
s=s.replace(old,"""     visualTapY=y
     visualTapBounds=hit.bounds
     MercenaryOpticalTuning.trace(this,"accept stage="+expectedStep+" frame="+frameWidth+"x"+frameHeight+
      " confidence="+hit.confidence+" margin="+hit.margin+" bounds="+hit.bounds)
     stableVisualHits=0""")
old="""  val tapX=x+(rng.nextDouble(-1.0,1.0)*jitterLimit).toFloat()
  val tapY=y+(rng.nextDouble(-1.0,1.0)*jitterLimit).toFloat()"""
assert s.count(old)==1
s=s.replace(old,"""  // Only randomize across a rectangle measured from the CURRENT screenshot.
  // A center-only detector retains the existing small jitter until bounds exist.
  val safePoint=if(useAdaptiveTapFinder && visualTapStep==stage)
   visualTapBounds?.let{SafeButtonTap.choose(it)} else null
  val tapX=safePoint?.x?.toFloat() ?:
   x+(rng.nextDouble(-1.0,1.0)*jitterLimit).toFloat()
  val tapY=safePoint?.y?.toFloat() ?:
   y+(rng.nextDouble(-1.0,1.0)*jitterLimit).toFloat()
  if(useAdaptiveTapFinder)
   MercenaryOpticalTuning.trace(this,"tap stage="+stage+" point="+tapX+","+tapY+
    " measuredBounds="+visualTapBounds+" matched="+(safePoint!=null))""")
service.write_text(s)
diag=src/"StyxyDiagnostics.kt"; d=diag.read_text()
anchor='  entries["README.txt"]='
assert d.count(anchor)==1
d=d.replace(anchor,'''  val mercTrace=File(context.filesDir,"merc-optical-trace.log")
  if(mercTrace.exists()) entries["merc_optical_trace.log"]=
   mercTrace.readText(Charsets.UTF_8).takeLast(512000)
'''+anchor)
diag.write_text(d)
print("Mercenary trace added to manual diagnostic ZIP")
print("v1.14 mercenary optical tuning, safe bounds and trace installed")
