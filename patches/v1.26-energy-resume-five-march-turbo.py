"""Keep the interrupted Street Wars march retryable and streamline five-march Turbo."""
from pathlib import Path
import sys

src = Path(sys.argv[1]) / "app/src/main/java/com/styxy/bot"


def replace_once(source, old, new):
    assert source.count(old) == 1, f"Unexpected source anchor: {old[:100]}"
    return source.replace(old, new, 1)


energy = src / "EnergyRecovery.kt"
s = energy.read_text()
s = replace_once(s, "  var pricePromptTapAttempts:Int=0",
    """  var pricePromptTapAttempts:Int=0,
  val isModeReturnScreen:(Bitmap)->Boolean,
  var closedPaidQuantityDialog:Boolean=false""")
s = replace_once(s, "  recordPurchase:(Int)->Unit={}",
    """  isModeReturnScreen:(Bitmap)->Boolean={false},
  recordPurchase:(Int)->Unit={}""")
s = replace_once(s, "   minimumEnergyRequired=minimumEnergyRequired.coerceIn(1,50))",
    """   minimumEnergyRequired=minimumEnergyRequired.coerceIn(1,50),
   isModeReturnScreen=isModeReturnScreen)""")
s = replace_once(s, " private fun read(s:Session,reason:String,next:(Text,Int,Int)->Unit){",
    """ private fun read(s:Session,reason:String,onUnavailable:(()->Unit)?=null,
  next:(Text,Int,Int)->Unit){
  fun unavailable(message:String){
   if(!active(s))return
   if(onUnavailable!=null)onUnavailable() else fail(s,message)
  }""")
s = replace_once(s,
    '   if(frame==null){fail(s,"Energy verification screenshot unavailable: "+reason);return@capture}',
    '   if(frame==null){unavailable("Energy verification screenshot unavailable: "+reason);return@capture}')
s = replace_once(s, '      fail(s,"Cannot read "+reason+"; no purchase confirmed.")',
    '      unavailable("Cannot read "+reason+"; no purchase confirmed.")')
s = replace_once(s, '    fail(s,"Unable to recognize "+reason)',
    '    unavailable("Unable to recognize "+reason)')
s = replace_once(s, '  tap(s,.49f,.599f,"Verified "+desired+" cans = "+s.price+',
    '  tap(s,.50f,if(s.pricePromptTapAttempts>1).595f else .603f,"Verified "+desired+" cans = "+s.price+')
s = replace_once(s,
    """   frame.recycle()
   if((map||search||target||composer) &&
      state!=EnergyScreenDetector.State.USE_50 &&
      state!=EnergyScreenDetector.State.EMPTY_50){""",
    """   val modeScreen=try{s.isModeReturnScreen(frame)}catch(_:Exception){false}
   val paymentDialog=finalPurchaseButtonsVisible(frame)||purchaseAmberVisible(frame)
   frame.recycle()
   if((map||search||target||composer||modeScreen) && !paymentDialog &&
      state==EnergyScreenDetector.State.NOT_ENERGY){""")
s = replace_once(s, '      else if(search)"search" else "map")+',
    '      else if(search)"search" else if(map)"map" else "Street Wars")+')
s = replace_once(s,
    """      val before=s.beforeEnergy
      val expected=(before?:0)+s.quantity*50
      if(before!=null && after!=null && after>=expected){""",
    "      if(after!=null && after>=s.minimumEnergyRequired){")
s = replace_once(s, '(after?.toString()?:"?")+"/100, expected "+expected+").")',
    '(after?.toString()?:"?")+"/100, need "+s.minimumEnergyRequired+").")')

start = s.index(" private fun checkPurchaseResult(")
end = s.index(" private fun confirmOwnedEnergy(", start)
s = s[:start] + """ private fun checkPurchaseResult(s:Session,attempt:Int=0){
  if(!active(s) || !s.confirmationTapSent)return
  fun retry(){
   if(attempt<4){
    s.status("Waiting for energy to update after Buy ("+(attempt+1)+"/4).")
    handler.postDelayed({checkPurchaseResult(s,attempt+1)},700L)
   }else verifyPaidEnergyHud(s)
  }
  // The exact amount and price were checked before the one final Buy.
  // Resume when the HUD has enough Energy for the interrupted action.
  read(s,"energy total after 50-Energy Buy & Use",onUnavailable={retry()}){text,w,h->
   val amount=energyTotal(text,w,h)
   if(amount==null || amount<s.minimumEnergyRequired ||
      text.text.contains("want to spend",ignoreCase=true)){
    retry()
    return@read
   }
   if(purchaseDialog(text)){
    // The quantity modal can remain over the inventory after payment.
    // Close that verified modal once, then wait for the inventory to appear.
    if(s.closedPaidQuantityDialog){
     retry()
    }else{
     s.closedPaidQuantityDialog=true
     s.status("Energy added. Closing the remaining quantity dialog.")
     if(service.performGlobalAction(AccessibilityService.GLOBAL_ACTION_BACK))
      handler.postDelayed({checkPurchaseResult(s,attempt)},650L)
     else fail(s,"Energy added, but Android Back was rejected. No repeat Buy.")
    }
    return@read
   }
   s.status(amount.toString()+" Energy available after Buy. Returning to the game.")
   leaveEnergy(s,0)
  }
 }

""" + s[end:]
s = replace_once(s,
    """   if(state==EnergyScreenDetector.State.NOT_ENERGY ||
      (state==EnergyScreenDetector.State.UNKNOWN && onMap)){""",
    """   if(s.confirmationTapSent && !onMap &&
      (finalPurchaseButtonsVisible(frame)||purchaseAmberVisible(frame))){
    frame.recycle()
    resumeAfterPaidBuy(s,"The Energy dialog still covers the game.")
    return@capture
   }
   if(state==EnergyScreenDetector.State.NOT_ENERGY ||
      (state==EnergyScreenDetector.State.UNKNOWN && onMap)){""")
s = replace_once(s,
    '  tap(s,.049f,.054f,"50 Energy applied; pressing the visible Back arrow."){',
    """  // The verified Energy inventory's arrow lies in the top left.
  val backY=if(s.confirmationTapSent).066f else .054f
  tap(s,.055f,backY,"50 Energy applied; pressing the visible Back arrow."){""")
energy.write_text(s)

service = src / "OneAttackService.kt"
s = service.read_text()
s = replace_once(s, " private var streetLastMissionDispatchAt=0L",
    """ private var streetLastMissionDispatchAt=0L
 private data class StreetMarchAttempt(
  val addedMission:String?, val marches:Int?, val readAt:Long,
  val usedUnverifiedMarch:Boolean, val previousDispatchAt:Long
 )
 private var streetPendingMarch:StreetMarchAttempt?=null""")
s = replace_once(s, "  streetActions=0\n  streetWantedGoAt=0L",
    "  streetActions=0\n  streetPendingMarch=null\n  streetWantedGoAt=0L")
s = replace_once(s,
    """   // this BEFORE Street Wars OCR, which doesn't recognize inventory screens.
   // The orange Buy & Use button never gets tapped automatically.""",
    """   // this BEFORE Street Wars OCR, which doesn't recognize inventory screens.
   // EnergyRecovery handles opted-in, verified purchases and resumes this run.""")
s = replace_once(s,
    """    if(!energyRecovery.isHandling){
     if(energy.state==EnergyScreenDetector.State.EMPTY_50 &&""",
    """    if(!energyRecovery.isHandling){
     if(energy.state==EnergyScreenDetector.State.EMPTY_50 ||
        energy.state==EnergyScreenDetector.State.USE_50){
      // An Energy interruption means this attempted march did not launch.
      // Undo only the bookkeeping added for that attempt.
      streetPendingMarch?.let{attempt->
       attempt.addedMission?.let{streetDispatchedMissions.remove(it)}
       streetMarches=attempt.marches
       streetMarchReadAt=attempt.readAt
       streetUnverifiedMarchUsed=attempt.usedUnverifiedMarch
       streetLastMissionDispatchAt=attempt.previousDispatchAt
       streetLastActionKey=""
       streetConsecutiveSameAction=0
       streetPendingMarch=null
      }
     }
     if(energy.state==EnergyScreenDetector.State.EMPTY_50 &&""")
s = replace_once(s, """     minimumEnergyRequired=5,
     recordPurchase={count->""",
    """     minimumEnergyRequired=5,
     isModeReturnScreen={frame->
      StreetWarRadarScreen.isRadar(frame)||StreetWarMissionCard.visible(frame)
     },
     recordPurchase={count->""")
s = replace_once(s,
    """   if(mapReady){
    val slot=try{MarchSlotDetector.detect(frame)}catch(_:Exception){null}""",
    """   if(mapReady){
    streetPendingMarch=null
    val slot=try{MarchSlotDetector.detect(frame)}catch(_:Exception){null}""")
s = replace_once(s,
    """   if(streetSemiAuto && StreetWarRadarScreen.isRadar(frame)){
    streetSemiRadarObserved=true
   }
   if(!streetSemiAuto && StreetWarRadarScreen.isRadar(frame) &&""",
    """   val radarVisible=StreetWarRadarScreen.isRadar(frame)
   if(radarVisible){
    streetPendingMarch=null
    if(streetSemiAuto)streetSemiRadarObserved=true
   }
   if(!streetSemiAuto && radarVisible &&""")
s = replace_once(s,
    """     if(kind==VisionEngine.Kind.TAP_ATTACK ||
        kind==VisionEngine.Kind.TAP_ASSIST){
      streetCurrentMission?.let{streetDispatchedMissions.add(it)}
      streetLastMissionDispatchAt=SystemClock.elapsedRealtime()
     }
     if(kind==VisionEngine.Kind.TAP_ATTACK||
        kind==VisionEngine.Kind.TAP_ASSIST){
      if(streetMarches==null){""",
    """     if(kind==VisionEngine.Kind.TAP_ATTACK ||
        kind==VisionEngine.Kind.TAP_ASSIST){
      val addedMission=streetCurrentMission?.takeIf{streetDispatchedMissions.add(it)}
      streetPendingMarch=StreetMarchAttempt(addedMission,streetMarches,
       streetMarchReadAt,streetUnverifiedMarchUsed,streetLastMissionDispatchAt)
      streetLastMissionDispatchAt=SystemClock.elapsedRealtime()
      if(streetMarches==null){""")
s = replace_once(s,
    """      streetMarchReadAt=SystemClock.elapsedRealtime()
     }
     streetStatus("Step "+streetActions""",
    """      streetMarchReadAt=SystemClock.elapsedRealtime()
     }else streetPendingMarch=null
     streetStatus("Step "+streetActions""")

s = replace_once(s,
    """     val slots=if(mapReady)try{
      MarchSlotDetector.detect(frame)""",
    """     val fiveMarchTurbo=mercMarchMaximum==5 && taughtSpeed==3 && !mercConservative
     val slots=if(mapReady)try{
      // At the natural five-slot limit, normal dispatch only needs to detect
      // FULL. Keep the complete detector for a waiting slot or the monitor.
      MarchSlotDetector.detect(frame,
       fullOnly=fiveMarchTurbo && !slotWaiting && marchMonitor==null)""")
s = replace_once(s,
    """      frame.recycle()
      if(slots?.state==MarchSlotDetector.State.FULL){""",
    """      frame.recycle()
      var pollDelay=3000L
      if(slots?.state==MarchSlotDetector.State.FULL){""")
s = replace_once(s, "       freeSlotStable=if(clear)freeSlotStable+1 else 0",
    """       freeSlotStable=if(clear)freeSlotStable+1 else 0
       if(clear && fiveMarchTurbo)pollDelay=0L // Capture throttle sets the next frame time.""")
s = replace_once(s, "      handler.postDelayed({taughtStep(current)},3000L)",
    "      handler.postDelayed({taughtStep(current)},pollDelay)")
service.write_text(s)

detector = src / "MarchSlotDetector.kt"
s = detector.read_text()
s = replace_once(s, " fun detect(frame:Bitmap):Result {",
    " fun detect(frame:Bitmap,fullOnly:Boolean=false):Result {")
s = replace_once(s, "  // When the first digit changes,",
    """  if(fullOnly)return Result(State.UNKNOWN,"No full march counter found")

  // When the first digit changes,""")
detector.write_text(s)
