"""v1.06: non-blocking final-ten Mercenary alert and manual-pick Street Wars.
Runs after v1.05; modifies neither march presets nor spending policy.
Semi-auto shares the normal verified Street War actions, but never taps a pin.
"""
from pathlib import Path
import sys

root=Path(sys.argv[1])
src=root/"app/src/main/java/com/styxy/bot"
service=src/"OneAttackService.kt"
panel=src/"TeachPanel.kt"
gradle=root/"app/build.gradle.kts"

def once(data, old, new, label):
    count=data.count(old)
    assert count==1, f"v1.06 {label}: expected 1 match, got {count}"
    return data.replace(old,new,1)

s=service.read_text(encoding="utf-8")
p=panel.read_text(encoding="utf-8")
g=gradle.read_text(encoding="utf-8")

# A third compact option immediately after the existing Street War fold.
p=once(p, "root.addView(streetToggle);root.addView(swFold)",
"""root.addView(streetToggle);root.addView(swFold)
   // Third choice follows the Street War options in the floating panel.
   val semiStreetButton=Button(service).apply{
    text="▶ SEMI-AUTO STREET WARS";isAllCaps=false;textSize=12f
    contentDescription="Choose a Street War mission yourself; STYXYBOT handles the march and radar return"
    setOnClickListener{
     (service as? OneAttackService)?.startSemiAutoStreetWars()
    }
   }
   BetaChrome.button(semiStreetButton,BetaChrome.Role.SECONDARY,true)
   root.addView(semiStreetButton)""", "third mode control")

# A non-modal Android heads-up notification is the sound + popup. No dialog
# appears over a march, no bot state or timers are changed.
alert=r'''
 private var mercLowNoticeSession=false
 private fun alertMercenariesAtTen(remaining:Int){
  if(remaining !in 1..10||mercLowNoticeSession)return
  val today=java.text.SimpleDateFormat("yyyy-MM-dd",java.util.Locale.US)
   .format(java.util.Date())
  val prefs=getSharedPreferences("styxy_merc_low_notice",Context.MODE_PRIVATE)
  if(prefs.getString("last_day",null)==today){
   mercLowNoticeSession=true
   return
  }
  try{
   val manager=getSystemService(Context.NOTIFICATION_SERVICE) as
    android.app.NotificationManager
   val channel="styxy_merc_ten_left_sound_v1"
   if(Build.VERSION.SDK_INT>=26){
    val sound=android.media.RingtoneManager.getDefaultUri(
     android.media.RingtoneManager.TYPE_NOTIFICATION)
    val attrs=android.media.AudioAttributes.Builder()
     .setUsage(android.media.AudioAttributes.USAGE_NOTIFICATION).build()
    val ch=android.app.NotificationChannel(channel,"Mercenaries: ten or fewer",
     android.app.NotificationManager.IMPORTANCE_HIGH)
    ch.enableVibration(false)
    ch.setSound(sound,attrs)
    manager.createNotificationChannel(ch)
   }
   val notice=android.app.Notification.Builder(this,channel)
    .setSmallIcon(android.R.drawable.stat_notify_more)
    .setContentTitle("STYXYBOT: 10 or fewer mercenaries left")
    .setContentText("At most "+remaining+
     " remaining. Bot continues the final attacks.")
    .setPriority(android.app.Notification.PRIORITY_HIGH)
    .setCategory(android.app.Notification.CATEGORY_REMINDER)
    .setAutoCancel(true).setOnlyAlertOnce(true).build()
   manager.notify(210,notice)
   mercLowNoticeSession=true
   prefs.edit().putString("last_day",today).apply()
   StyxyDiagnostics.status(this,"Mercenary","LOW_REMAINING_ALERT",
    "Sound/banner only; automation continues","At most "+remaining+" remain")
  }catch(e:Exception){
   // Permission or OS policy can suppress the banner; never block attack.
   StyxyDiagnostics.failure(this,"Mercenary","LOW_ALERT_UNAVAILABLE",
    "Non-blocking remaining-count notification",e.javaClass.simpleName,false)
  }
 }
 private fun observeGameMercenariesRemaining(text:String){
  val words=text.lowercase(java.util.Locale.ROOT).replace(
   Regex("""\s+""")," ")
  val first=Regex("""(?:today'?s\s+)?remaining\s+(?:mercenaries|mercenary\s+kills|kills)\s*[:=\-]?\s*(\d{1,3})\b""")
   .find(words)?.groupValues?.getOrNull(1)?.toIntOrNull()
  val second=Regex("""\b(\d{1,3})\s+mercenar(?:y|ies)\s+(?:kills\s+)?remaining\b""")
   .find(words)?.groupValues?.getOrNull(1)?.toIntOrNull()
  val number=first?:second
  if(number!=null && number in 1..10)alertMercenariesAtTen(number)
 }
'''
s=once(s," private var mercDailyCapNotified=false",alert+
" private var mercDailyCapNotified=false","non-blocking Android notification helper")
s=once(s, "  completedRounds++",
"""  completedRounds++
  // Each confirmed round consumes one of the game's maximum 200 daily kills.
  // Starting partway through a day only makes 200-completedRounds an UPPER
  // bound, so it cannot cause a premature 'ten remaining' claim.
  if(completedRounds in 190..199)
   alertMercenariesAtTen(200-completedRounds)""","verified round threshold")
s=once(s, "       if(MercenaryDailyCap.reached(recognized.text)){",
"""       observeGameMercenariesRemaining(recognized.text)
       if(MercenaryDailyCap.reached(recognized.text)){""",
"explicit game remaining counter")
s=once(s, "       val result=MercenaryCooldown.inspect(",
"""       observeGameMercenariesRemaining(ocr.text)
       val result=MercenaryCooldown.inspect(""",
"read remaining counts during cooldown checks")

# Semi-auto is a separate start mode, with existing energy, five-march,
# timeout, consent, and screenshot guards kept intact.
fields=r'''
 private var streetSemiAuto=false
 private var streetSemiAwaitManual=true
 private var streetSemiRadarWaiting=false
 private var streetSemiMissionChosen=false
 private var streetSemiLastPhase=""
 private fun streetSemiTrace(phase:String, detail:String){
  if(!streetSemiAuto||streetSemiLastPhase==phase)return
  streetSemiLastPhase=phase
  StyxyDiagnostics.status(this,"Street Wars Semi-Auto",
   phase+": "+detail,"Manual pin then verified action then radar return",detail)
 }
 public fun startSemiAutoStreetWars(){
  startStreetWars(true)
  // The player must be able to touch the radar between automated marches.
  // Suspend the optional touch shield for this semi-auto run only.
  touchProtection.stop()
 }
'''
s=once(s," private fun streetWarTick(serial:Int){",fields+
" private fun streetWarTick(serial:Int){","semi state and diagnostics")
s=once(s," private fun startStreetWars(){",
""" private fun startStreetWars(semi:Boolean=false){
  streetSemiAuto=semi
  streetSemiAwaitManual=true
  streetSemiRadarWaiting=false
  streetSemiMissionChosen=false
  streetSemiLastPhase=""
  if(semi)streetSemiTrace("SEMI_START",
   "User chooses each mission; never auto-tap a radar pin")""",
"separate start flag")
# The optimized radar scanner is for FULL AUTO only. In semi mode the
# existing screenshot+OCR pipeline must detect the card/menu the user opens.
radar_anchor="if(StreetWarRadarScreen.isRadar(frame) &&\n       !StreetWarMissionCard.visible(frame) &&"
s=once(s,radar_anchor,
 "if(!streetSemiAuto && StreetWarRadarScreen.isRadar(frame) &&\n       !StreetWarMissionCard.visible(frame) &&",
"disable auto radar scanner in semi mode")
s=once(s,"         val decision=streetVision.decide(ocr,frame,true,count)",
"""         streetSemiRadarWaiting=streetSemiAuto && streetSemiAwaitManual &&
          StreetWarRadarScreen.isRadar(frame) &&
          !StreetWarMissionCard.visible(frame)
         val decision=streetVision.decide(ocr,frame,true,count)""",
"manual-selection gate uses actual screen")
decision=" private fun streetHandleDecision(d:VisionEngine.Decision,serial:Int,w:Int,h:Int){\n  if(!streetEnabled||streetPaused||serial!=streetSerial)return"
s=once(s,decision,decision+"""
  if(streetSemiAuto){
   // Radar pin selection and reward collection always belong to the user.
   // Even a classifier error cannot silently turn semi mode into full auto.
   val manualGate=streetSemiRadarWaiting &&
    d.kind!=VisionEngine.Kind.TAP_MENU
   val prohibited=d.kind==VisionEngine.Kind.TAP_PIN ||
    d.kind==VisionEngine.Kind.TAP_COLLECT ||
    (d.kind==VisionEngine.Kind.TAP_REOPEN && !streetSemiMissionChosen)
   if(manualGate||prohibited){
    streetHits=0;streetLastRect=null;streetLastKind=""
    streetUnknown=0
    streetSemiTrace("WAIT_FOR_MANUAL_SELECTION",
     "Radar ready: tap an uncompleted mission in Mafia City")
    streetStatus("SEMI-AUTO: tap a mission on the radar; bot won't pick one.")
    handler.postDelayed({streetWarTick(serial)},streetDelay(950L))
    return
   }
  }""","block unattended radar taps")
s=once(s, "  streetTap(r,d.kind,serial,w,h)",
"""  if(streetSemiAuto &&
     (d.kind==VisionEngine.Kind.TAP_MENU ||
      d.kind==VisionEngine.Kind.TAP_GO ||
      d.kind==VisionEngine.Kind.TAP_ATTACK ||
      d.kind==VisionEngine.Kind.TAP_ASSIST)){
   streetSemiMissionChosen=true
   streetSemiAwaitManual=false
   streetSemiTrace("MISSION_ACTION_"+d.kind.name,
    "Verified "+d.reason+" at "+r.centerX()+","+r.centerY())
  }
  streetTap(r,d.kind,serial,w,h)""",
"mission accepted after visual verification")
# Earlier reliability patches add other bookkeeping between these lines.
# Insert only INSIDE the verified streetTap gesture completion callback.
tap_at=s.index(" private fun streetTap(r:Rect,kind:VisionEngine.Kind")
assert tap_at>=0,"Street War tap handler missing"
completed_at=s.index("override fun onCompleted(",tap_at)
assert completed_at>tap_at and completed_at-tap_at<10000
sent_at=s.index("streetActions++",completed_at)
cancel_at=s.index("override fun onCancelled(",completed_at)
assert sent_at>completed_at and (cancel_at<0 or sent_at<cancel_at)
s=s[:sent_at+len("streetActions++")]+'''
     if(streetSemiAuto && kind==VisionEngine.Kind.TAP_REOPEN){
      streetSemiAwaitManual=true
      streetSemiTrace("RADAR_REOPENED",
       "Returning to user-controlled radar mission selection")
     }
     if(streetSemiAuto && (kind==VisionEngine.Kind.TAP_ATTACK ||
       kind==VisionEngine.Kind.TAP_ASSIST)){
      streetSemiTrace("MARCH_SENT",
       "Automated march dispatched; returning to radar")
     }
'''+s[sent_at+len("streetActions++"):]

# No other build or mode resets, saved troop presets, 50-Energy purchase
# authorizations, or app signatures change in this patch.
assert 'text="▶ SEMI-AUTO STREET WARS"' in p
assert "streetSemiAwaitManual" in s
assert "alertMercenariesAtTen" in s
service.write_text(s,encoding="utf-8")
panel.write_text(p,encoding="utf-8")
print("v1.06: final-ten sound/heads-up (nonmodal), semi-auto human radar pick, reusable diagnostic phases")
