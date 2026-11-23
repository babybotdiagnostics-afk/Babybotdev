"""Inject Street Wars mode into the EXISTING STYXYBOT AccessibilityService.

This does not create a second app, service or signing key.
Fails rather than silently patching an unknown revision.
"""
from pathlib import Path
import sys

service = Path(sys.argv[1])
activity = Path(sys.argv[2])
gradle = Path(sys.argv[3])
manifest = Path(sys.argv[4])

s = service.read_text(encoding="utf-8")
def change(old, new):
    global s
    count = s.count(old)
    if count != 1:
        raise AssertionError(f"Service marker count expected 1 got {count}: {old[:90]}")
    s = s.replace(old, new)

change(
    'import android.graphics.Rect\n',
    'import android.graphics.Rect\n'
    'import com.google.mlkit.vision.common.InputImage\n'
    'import com.google.mlkit.vision.text.TextRecognition\n'
    'import com.google.mlkit.vision.text.latin.TextRecognizerOptions\n'
)
change(
    ' private val speedNames=listOf("Slow","Average","Fast","Turbo")',
    ''' private val streetVision=VisionEngine()
 private val streetReader by lazy {
  TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS)
 }
 private var streetPanel:StreetWarsOverlay?=null
 private var streetEnabled=false
 private var streetPaused=true
 private var streetBusy=false
 private var streetSerial=0
 private var streetHits=0
 private var streetUnknown=0
 private var streetActions=0
 private var streetLastKind=""
 private var streetLastRect:Rect?=null
 private var streetLastTap=0L
 private var streetMarches:Int?=null
 private var streetMarchReadAt=0L
 private var streetVisualVerifiedAt=0L
 // If Street War opened before reading the city march HUD, permit at most
 // ONE trial march. Never start a second without a real march reading.
 private var streetUnverifiedMarchUsed=false
 private var streetBatches=0
 private var streetBatchLimit=1
 private var streetBatchQuantity=1
 private var streetAutoBuy=false
 private val speedNames=listOf("Slow","Average","Fast","Turbo")'''
)
change('  const val SHOW_PANEL="com.styxy.bot.SHOW_TEACH_PANEL"',
    '   const val SHOW_STREET_WARS="com.styxy.bot.SHOW_STREET_WARS"\n'
    '   const val SHOW_PANEL="com.styxy.bot.SHOW_TEACH_PANEL"')
change('    ARM->arm(4)',
    '     ARM->{stopStreetWars("Switched to mercenary mode");arm(4)}')
change('    ARM_SEQUENCE->arm(0)',
    '     ARM_SEQUENCE->{stopStreetWars("Switched to mercenary mode");arm(0)}')
change('    STOP->stopAndKeepController()',
    '     STOP->{stopStreetWars("STOP pressed");stopAndKeepController()}')
change('    SHOW_PANEL->{halt("Switched to manual controller");teachPanel=createTeachPanel();teachPanel?.open()}',
    '     SHOW_PANEL->{stopStreetWars("Switched to mercenary controls");halt("Switched to manual controller");teachPanel=createTeachPanel();teachPanel?.open()}')
change('    SHOW_MARCH_MONITOR->openMarchMonitor()',
    '     SHOW_MARCH_MONITOR->openMarchMonitor()\n'
    '     SHOW_STREET_WARS->openStreetWars()')
change('   addAction(SHOW_PANEL);addAction(SHOW_MARCH_MONITOR)',
    '    addAction(SHOW_PANEL);addAction(SHOW_MARCH_MONITOR);addAction(SHOW_STREET_WARS)')
change(' override fun onInterrupt(){halt("Accessibility interrupted")}',
    '  override fun onInterrupt(){stopStreetWars("Accessibility interrupted");halt("Accessibility interrupted")}')
change('  closeMarchMonitor()\n  try{unregisterReceiver(receiver)}',
    '    closeMarchMonitor()\n   closeStreetWars()\n   try{unregisterReceiver(receiver)}')
change('  executor.shutdownNow()\n  super.onDestroy()',
    '   executor.shutdownNow()\n   try{streetReader.close()}catch(_:Exception){}\n   super.onDestroy()')
# The monitor never competes for a screenshot while Street Wars is scanning.
change('  if(taughtRun||enabled||pending||screenCheckPending){',
    '   if(taughtRun||enabled||streetEnabled||pending||screenCheckPending){')

methods = r'''
 /** Street Wars shares the original service, capture pipeline and signer. */
 private fun openStreetWars(){
  halt("Street Wars controls opened. Mercenary mode stopped.")
  if(streetPanel?.visible==true){
   streetPanel?.update("Ready. Open Street War in Mafia City, then START.")
   return
  }
  streetPanel=StreetWarsOverlay(this,
   {startStreetWars()},
   {pauseStreetWars()},
   {stopStreetWars("Stopped; no further taps")},
   {closeStreetWars()})
  streetPanel?.show()
  streetPanel?.update("Open Street War in Mafia City, then START.")
 }

 private fun startStreetWars(){
  halt("Street Wars auto mode active; mercenary mode stopped.")
  if(streetPanel?.visible!=true)openStreetWars()
  streetEnabled=true
  streetPaused=false
  streetBusy=false
  streetSerial++
  streetHits=0
  streetUnknown=0
  streetActions=0
  streetLastKind=""
  streetLastRect=null
  streetLastTap=0L
  streetMarches=null
  streetMarchReadAt=0L
  streetVisualVerifiedAt=0L
  streetUnverifiedMarchUsed=false
  val purchaseSettings=getSharedPreferences("styxy_street_energy",Context.MODE_PRIVATE)
  streetAutoBuy=purchaseSettings.getBoolean("auto_buy",false)
  streetBatchQuantity=purchaseSettings.getInt("batch_quantity",1).coerceIn(1,40)
  streetBatchLimit=purchaseSettings.getInt("max_batches",1).coerceIn(1,10)
  streetBatches=0
  streetPanel?.update("AUTO active. Energy auto-buy: "+
   if(streetAutoBuy)"ON, "+streetBatchQuantity+" cans, "+
    streetBatchLimit+" batch(es) max." else "OFF.")
  val serial=streetSerial
  handler.postDelayed({streetWarTick(serial)},900L)
 }

 private fun pauseStreetWars(){
  streetPaused=true
  energyRecovery.cancel()
  streetSerial++ // cancel all scheduled actions, callbacks and gesture delays
  streetBusy=false
  streetPanel?.update("PAUSED. Tap START to resume.")
 }
 private fun stopStreetWars(reason:String){
  streetEnabled=false
  streetPaused=true
  energyRecovery.cancel()
  streetSerial++
  streetBusy=false
  streetPanel?.update(reason)
 }
 private fun closeStreetWars(){
  stopStreetWars("Street Wars closed")
  streetPanel?.close()
  streetPanel=null
 }

 /** Screenshot evidence is stronger than the Unity Accessibility root.
  * Samsung's Game Tools overlay can report the launcher even when Mafia City
  * is visibly running. Never tap solely because an old window event said game.
  */
 private fun streetVisualGame(ocrText:String):Boolean{
  val t=ocrText.lowercase()
  return (t.contains("street war") &&
           (t.contains("complete all")||t.contains("collect all")||
            t.contains("street missions"))) ||
    // Title alone is a better gate when the small Go/Get button has OCR
    // misses. VisionEngine then separately verifies its live green button.
    t.contains("street missions") ||
    t.contains("neighborhood bar") ||
    t.contains("mafia leader") ||
    t.contains("street forces") ||
    (t.contains("quick select") && t.contains("attack")) ||
    (t.contains("assistance") && t.contains("reinforce")) ||
    (t.contains("assistance task") && t.contains("go")) ||
    (t.contains("svip") && (t.contains("vigilantes")||t.contains("clan"))) ||
    (t.contains("vigilantes") && t.contains("daily") && t.contains("clan"))
 }
 private fun streetWarTick(serial:Int){
  if(!streetEnabled||streetPaused||serial!=streetSerial)return
  if(streetActions>=80){
   pauseStreetWars()
   streetPanel?.update("80-action safety limit reached; paused.")
   return
  }
  // Do not trust the Accessibility root alone: some fullscreen games do
  // not expose a stable root when Samsung's overlays are running.
  if(streetBusy)return
  if(SystemClock.elapsedRealtime()-streetLastTap<650L){
   handler.postDelayed({streetWarTick(serial)},300L)
   return
  }
  streetBusy=true
  screenshotFrame{frame->
   if(!streetEnabled||streetPaused||serial!=streetSerial){
    frame?.recycle();streetBusy=false;return@screenshotFrame
   }
   if(frame==null){
    streetBusy=false
    streetPanel?.update("Screenshot unavailable; retrying.")
    handler.postDelayed({streetWarTick(serial)},2400L)
    return@screenshotFrame
   }

   // The SAME safe 50-Energy path is used by Mercenary attacks. Handle
   // this BEFORE Street Wars OCR, which doesn't recognize inventory screens.
   // The orange Buy & Use button never gets tapped automatically.
   val energy=try{EnergyScreenDetector.detect(frame)}
    catch(_:Exception){EnergyScreenDetector.Result(
     EnergyScreenDetector.State.NOT_ENERGY,"Energy detection error")}
   if(energy.state!=EnergyScreenDetector.State.NOT_ENERGY){
    frame.recycle()
    streetBusy=false
    if(!energyRecovery.isHandling){
     if(energy.state==EnergyScreenDetector.State.EMPTY_50 &&
        streetAutoBuy && streetBatches>=streetBatchLimit){
      pauseStreetWars()
      streetPanel?.update("Energy purchase limit reached ("+
       streetBatchLimit+" batch(es)). No more gold spent.")
      return@screenshotFrame
     }
     energyRecovery.begin(
     first=energy,
     active={streetEnabled&&!streetPaused&&serial==streetSerial},
     status={streetPanel?.update(it)},
     resume={returnedMap->
      streetPanel?.update("50 Energy used. Resuming Street Wars "+
       (if(returnedMap)"from world map." else "from previous screen."))
      handler.postDelayed({streetWarTick(serial)},360L)
     },
     blocked={why->
      pauseStreetWars()
      streetPanel?.update(why)
     },
     allowPurchase=streetAutoBuy,
     purchaseQuantity=streetBatchQuantity,
     recordPurchase={count->
      streetBatches++
      streetPanel?.update("Gold purchase attempted: "+count+
       " cans, "+(count*200)+" gold. Batch "+streetBatches+
       "/"+streetBatchLimit+".")
     }
    )
    }
    return@screenshotFrame
   }

   // Reuse STYXYBOT's already trained march-list recognition.
   val mapReady=try{StepScreenVerifier.mapReady(frame)}catch(_:Exception){false}
   if(mapReady){
    val slot=try{MarchSlotDetector.detect(frame)}catch(_:Exception){null}
    when(slot?.state){
     MarchSlotDetector.State.FULL->streetMarches=5
     MarchSlotDetector.State.EMPTY->streetMarches=0
     // AVAILABLE indicates <5 used; conservatively allocate only one
     // additional march until the next reliable map reading.
     MarchSlotDetector.State.AVAILABLE->streetMarches=4
     else->{}
    }
    if(slot?.state==MarchSlotDetector.State.FULL ||
       slot?.state==MarchSlotDetector.State.AVAILABLE ||
       slot?.state==MarchSlotDetector.State.EMPTY){
     streetMarchReadAt=SystemClock.elapsedRealtime()
    }
   }
   // Verified radar needs visual pin detection, not expensive OCR.
   if(StreetWarRadarScreen.isRadar(frame)){
    try{
     streetVisualVerifiedAt=SystemClock.elapsedRealtime()
     streetVision.preferPin(
      if(streetLastKind==VisionEngine.Kind.TAP_PIN.name)
       streetLastRect else null)
     val decision=streetVision.decideVerifiedRadar(frame,true)
     streetHandleDecision(decision,serial,frame.width,frame.height)
    }finally{frame.recycle();streetBusy=false}
    return@screenshotFrame
   }
   // Accessibility screenshots include our own overlay. Without removing it
   // first OCR reads STYXY's "purchase" warning as a *game purchase modal*.
   // Keep the real screenshot for image detection; black out just the STYXY
   // overlay on a separate copy used by the OCR engine.
   var ocrFrame:Bitmap?=null
   try{
    val cleaned=frame.copy(Bitmap.Config.ARGB_8888,true)
    ocrFrame=cleaned
    streetPanel?.screenBounds()?.let{bounds->
     val left=bounds.left.coerceIn(0,cleaned.width)
     val top=bounds.top.coerceIn(0,cleaned.height)
     val right=bounds.right.coerceIn(left,cleaned.width)
     val bottom=bounds.bottom.coerceIn(top,cleaned.height)
     android.graphics.Canvas(cleaned).drawRect(
      left.toFloat(),top.toFloat(),right.toFloat(),bottom.toFloat(),
      android.graphics.Paint().apply{color=android.graphics.Color.BLACK})
    }
    streetReader.process(InputImage.fromBitmap(cleaned,0))
     .addOnSuccessListener{ocr->
      try{
       if(streetEnabled&&!streetPaused&&serial==streetSerial){
        // Samsung/Unity often omit all city UI text from Accessibility.
        // The learned Street War launcher image is an additional way to
        // confirm this is the game's home/city screen.
        if(!streetVisualGame(ocr.text) &&
           !StreetWarRadarScreen.isRadar(frame) &&
           !streetVision.hasVisualCityIcon(frame)){
         streetVisualVerifiedAt=0L
         streetHits=0;streetLastRect=null
         streetPanel?.update("Screenshot is not recognized as Mafia City yet. Open Street War.")
         handler.postDelayed({streetWarTick(serial)},1600L)
         return@addOnSuccessListener
        }
        streetVisualVerifiedAt=SystemClock.elapsedRealtime()
        val number=streetVision.readUsedMarches(ocr,frame.width,frame.height)
        if(number!=null){
         streetMarches=number
         streetUnverifiedMarchUsed=false
         streetMarchReadAt=SystemClock.elapsedRealtime()
        }
        var count=if(SystemClock.elapsedRealtime()-streetMarchReadAt<45000L)
         streetMarches else null
        // A user may START directly inside Street Wars, without a prior
        // 0/5 HUD reading. Allow one confirmed formation/Assistance march
        // only, then require a real count before any more Attack taps.
        val screen=ocr.text.lowercase()
        val isFormation=screen.contains("quick select") &&
         screen.contains("attack")
        val isAssistance=screen.contains("reinforce") &&
         screen.contains("supply") && screen.contains("assistance")
        if(count==null&&!streetUnverifiedMarchUsed &&
           (isFormation||isAssistance))count=4
        // Keep the initial visual target locked across screenshots. The
        // colored pins animate and their scores/order otherwise change,
        // causing endless 'Verifying' without a single actual tap.
        streetVision.preferPin(
         if(streetLastKind==VisionEngine.Kind.TAP_PIN.name)
          streetLastRect else null)
        val decision=streetVision.decide(ocr,frame,true,count)
        streetHandleDecision(decision,serial,frame.width,frame.height)
       }
      }finally{ocrFrame?.recycle();frame.recycle();streetBusy=false}
     }
     .addOnFailureListener{error->
      ocrFrame?.recycle()
      frame.recycle()
      streetBusy=false
      streetPanel?.update("Text recognition error; retrying.")
      if(streetEnabled&&!streetPaused&&serial==streetSerial)
       handler.postDelayed({streetWarTick(serial)},2000L)
     }
   }catch(error:Exception){
    ocrFrame?.recycle()
    frame.recycle()
    streetBusy=false
    streetPanel?.update("Recognition failed; paused.")
    pauseStreetWars()
   }
  }
 }

 private fun streetHandleDecision(d:VisionEngine.Decision,serial:Int,w:Int,h:Int){
  if(!streetEnabled||streetPaused||serial!=streetSerial)return
  when(d.kind){
   VisionEngine.Kind.HOLD->{
    streetHits=0
    streetLastRect=null
    streetLastKind=""
    streetPanel?.update(d.reason)
    handler.postDelayed({streetWarTick(serial)},1100L)
    return
   }
   VisionEngine.Kind.UNKNOWN->{
    streetUnknown++
    streetHits=0;streetLastRect=null
    streetLastKind=""
    streetPanel?.update(d.reason+" ("+streetUnknown+"/8)")
    if(streetUnknown>=8){
     pauseStreetWars()
     streetPanel?.update("Paused at unfamiliar screen: "+d.reason)
    }else handler.postDelayed({streetWarTick(serial)},1500L)
    return
   }
   else->{}
  }
  streetUnknown=0
  val r=d.target?:run{
   pauseStreetWars();streetPanel?.update("No verified tap target.");return
  }
  val previous=streetLastRect
  if(d.kind.name==streetLastKind && previous!=null &&
   kotlin.math.abs(previous.centerX()-r.centerX())<32 &&
   kotlin.math.abs(previous.centerY()-r.centerY())<32){
   streetHits++
  }else streetHits=1
  streetLastKind=d.kind.name
  streetLastRect=Rect(r)
  if(streetHits<2){
   streetPanel?.update("Pin/action found. Verifying location: "+d.reason)
   handler.postDelayed({streetWarTick(serial)},
    if(d.kind==VisionEngine.Kind.TAP_PIN)260L else 420L)
   return
  }
  streetHits=0
  streetLastRect=null
  streetPanel?.update("Confirmed: "+d.reason+". Tapping now.")
  streetTap(r,d.kind,serial,w,h)
 }

 private fun streetTap(r:Rect,kind:VisionEngine.Kind,serial:Int,w:Int,h:Int){
  if(r.width()<4||r.height()<4){
   pauseStreetWars();streetPanel?.update("Target too small; paused");return
  }
  val random=ThreadLocalRandom.current()
  val tx=r.left+r.width()*(0.33+random.nextDouble()*0.34)
  val ty=r.top+r.height()*(0.33+random.nextDouble()*0.34)
  val display=android.graphics.Point()
  @Suppress("DEPRECATION")
  (getSystemService(WINDOW_SERVICE) as android.view.WindowManager).defaultDisplay.getRealSize(display)
  val x=tx.toFloat()*display.x/w
  val y=ty.toFloat()*display.y/h
  if(x<0||y<0||x>=display.x||y>=display.y){
   pauseStreetWars();streetPanel?.update("Tap outside game area; paused");return
  }
  val delay=random.nextLong(110L,270L)
  val duration=random.nextLong(60L,105L)
  val path=Path().apply{moveTo(x,y)}
  val gesture=GestureDescription.Builder().addStroke(
   GestureDescription.StrokeDescription(path,0,duration)).build()
  handler.postDelayed({
   if(!streetEnabled||streetPaused||serial!=streetSerial||
      SystemClock.elapsedRealtime()-streetVisualVerifiedAt>2400L)return@postDelayed
   val sent=dispatchGesture(gesture,object:GestureResultCallback(){
    override fun onCompleted(gestureDescription:GestureDescription?){
     if(!streetEnabled||streetPaused||serial!=streetSerial)return
     streetActions++
     streetLastTap=SystemClock.elapsedRealtime()
     if(kind==VisionEngine.Kind.TAP_PIN)streetVision.recordPinTap(r)
     if(kind==VisionEngine.Kind.TAP_ATTACK||
        kind==VisionEngine.Kind.TAP_ASSIST){
      if(streetMarches==null){
       streetUnverifiedMarchUsed=true
       streetMarches=5
      }else streetMarches=(streetMarches!!+1).coerceAtMost(5)
      streetMarchReadAt=SystemClock.elapsedRealtime()
     }
     streetPanel?.update("Step "+streetActions+": "+kind.name+". Checking result.")
     // Screen-specific waits: formation attack needs longer for animation.
     val nextDelay=when(kind){
      VisionEngine.Kind.TAP_PIN->random.nextLong(650L,950L)
      VisionEngine.Kind.TAP_ATTACK->random.nextLong(1250L,1750L)
      VisionEngine.Kind.TAP_REOPEN->random.nextLong(650L,1050L)
      else->random.nextLong(800L,1250L)
     }
     handler.postDelayed({streetWarTick(serial)},nextDelay)
    }
    override fun onCancelled(gestureDescription:GestureDescription?){
     if(serial==streetSerial){
      pauseStreetWars();streetPanel?.update("Gesture cancelled; paused.")
     }
    }
   },handler)
   if(!sent&&serial==streetSerial){
    pauseStreetWars();streetPanel?.update("Tap rejected; paused.")
   }
  },delay)
 }
'''
change(' private fun isGamePackage(pkg:String?):Boolean =',methods+'\n private fun isGamePackage(pkg:String?):Boolean =')
service.write_text(s,encoding="utf-8")

ui=activity.read_text(encoding="utf-8")
marker='  root.addView(teachPanelButton)\n  root.addView(accessibilitySetup)'
if ui.count(marker)!=1:
    raise AssertionError("MainActivity post-beta UI marker missing")
ui=ui.replace(marker,'''  root.addView(teachPanelButton)
  val streetWarsButton=Button(this).apply{
   text="STREET WARS  ·  OPEN CONTROLS"
   isAllCaps=false
   setOnClickListener{
    sendBroadcast(Intent(OneAttackService.SHOW_STREET_WARS).setPackage(packageName))
   }
  }
  BetaChrome.button(streetWarsButton,BetaChrome.Role.PRIMARY)
  root.addView(streetWarsButton)
  root.addView(accessibilitySetup)''')
activity.write_text(ui,encoding="utf-8")

g=gradle.read_text(encoding="utf-8")
if "com.google.mlkit:text-recognition" not in g:
    g += '\n// Street Wars: on-device button OCR; same STYXYBOT package and signer.\n'
    g += 'dependencies { implementation("com.google.mlkit:text-recognition:16.0.1") }\n'
gradle.write_text(g,encoding="utf-8")
# ML Kit introduces AndroidX dependencies. Keep the original project modernized
# while preserving the same app ID, Accessibility service, and debug signer.
properties=gradle.parent.parent / "gradle.properties"
current=properties.read_text(encoding="utf-8") if properties.exists() else ""
if "android.useAndroidX=true" not in current:
    current += "\nandroid.useAndroidX=true\n"
    properties.write_text(current,encoding="utf-8")


# No second AccessibilityService or separate launcher/applicationId.
m=manifest.read_text(encoding="utf-8")
assert 'OneAttackService' in m, "Existing service must be present"
assert m.count('OneAttackService')==1, "Expected one STYXYBOT accessibility service"
print("STYXYBOT v0.33 integration patch applied: one app, one service, Street Wars mode.")
