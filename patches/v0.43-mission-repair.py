"""v0.43: repair verified Street War mission transitions and expose mercenary optical mode.
Applies after v0.42; fail loudly on changed anchors.
"""
from pathlib import Path
import sys

service=Path(sys.argv[1]); vision=Path(sys.argv[2]); panel=Path(sys.argv[3])
s=service.read_text(encoding="utf-8")
v=vision.read_text(encoding="utf-8")
p=panel.read_text(encoding="utf-8")

def replace_one(text,old,new,where):
    found=text.count(old)
    if found != 1: raise AssertionError(f"v0.43 {where}: expected 1 anchor, got {found}: {old[:130]}")
    return text.replace(old,new)

# This missing gate is directly visible in 20857.mp4: the bot labels the
# "Lv.1 Dark Neighborhood" Go card an UNKNOWN SCREEN and never taps Go.
s=replace_one(s,'    t.contains("neighborhood bar") ||',
'''    t.contains("neighborhood bar") ||
    t.contains("dark neighborhood") ||
    t.contains("irs agent") ||
    t.contains("recruit crew members") ||''',"street modal gate")

# Some missions are locked behind VIP. BACK is safer than tapping a red
# unavailable Go button. Only issue BACK after recognizing the game-specific
# restriction text; never for a generic popup.
v=replace_one(v,
'    public enum Kind { TAP_GO, TAP_ATTACK, TAP_ASSIST, TAP_TARGET, TAP_PIN, TAP_REOPEN, TAP_COLLECT, TAP_REWARD_DISMISS, HOLD, UNKNOWN }',
'    public enum Kind { TAP_GO, TAP_ATTACK, TAP_ASSIST, TAP_TARGET, TAP_PIN, TAP_REOPEN, TAP_COLLECT, TAP_REWARD_DISMISS, TAP_BACK, HOLD, UNKNOWN }',
"decision enum")
v=replace_one(v,
'''        if(mission) {''',
'''        if(all.contains("vip required") || all.contains("requires vip level")) {
            return Decision.tap(Kind.TAP_BACK,
                new Rect(w/2-20,h/2-20,w/2+20,h/2+20),
                "VIP-locked Street Ops; return to radar and choose another pin");
        }

        if(mission) {''',"VIP gate")
v=replace_one(v,
'''        if(all.contains("neighborhood bar") ||
            all.contains("mafia leader") ||
            all.contains("protection fees")) {
            Rect go=findExact(text,"go",null);
            if(go==null)go=greenActionInCard(frame,text,w,h);
            if(go != null) return Decision.tap(Kind.TAP_GO,padded(go,w,h,12,8),
                "Recognized mission destination: green Go");
        }''',
'''        if(all.contains("neighborhood bar") ||
            all.contains("dark neighborhood") ||
            all.contains("irs agent") ||
            all.contains("mafia leader") ||
            all.contains("protection fees")) {
            // User's video: the large green Go on the Dark Neighborhood card
            // is the second step after Street Missions Go. OCR-only recognition
            // must also support the red Go on an IRS Agent Street Ops card.
            Rect go=findExact(text,"go",null);
            boolean redStreetOps=all.contains("irs agent");
            if(go!=null && !isGreenGo(frame,go) &&
                !(redStreetOps && isRedGo(frame,go)))go=null;
            if(go==null)go=greenActionInCard(frame,text,w,h);
            if(go==null && redStreetOps)go=redActionInCard(frame,text,w,h);
            if(go != null) return Decision.tap(Kind.TAP_GO,padded(go,w,h,12,8),
                "Recognized mission destination: verified Go");
        }''',"Go mission decision")
v=replace_one(v,
'''        if(title==null)title=findContains(recognized,"neighborhood bar");''',
'''        if(title==null)title=findContains(recognized,"neighborhood bar");
        if(title==null)title=findContains(recognized,"dark neighborhood");
        if(title==null)title=findContains(recognized,"irs agent");''',"Go color search")
# Require the OCR Go label itself to sit on a filled green button. Text
# recognition sometimes reads a "Go" from other parts of a screenshot.
v=replace_one(v,
'''    private static Rect findExact(Text text,String label,Rect zone) {''',
'''    private static boolean isGreenGo(Bitmap frame,Rect textRect) {
        int w=frame.getWidth(),h=frame.getHeight();
        int cx=textRect.centerX(),cy=textRect.centerY();
        if(cx<w*.12f||cx>w*.88f||cy<h*.35f||cy>h*.88f)return false;
        int good=0,total=0;
        int offset=Math.max(20,(int)(w*.035f));
        for(int dx : new int[]{-offset,offset,-offset*2,offset*2}) {
            for(int dy : new int[]{-11,0,11}) {
                int x=cx+dx,y=cy+dy;
                if(x<0||y<0||x>=w||y>=h)continue;
                int col=frame.getPixel(x,y);
                int r=android.graphics.Color.red(col);
                int g=android.graphics.Color.green(col);
                int b=android.graphics.Color.blue(col);
                total++;
                if(g>68&&g>r*1.22f&&g>b*1.14f&&r<180&&b<180)good++;
            }
        }
        return total>=6&&good>=total/2;
    }

    private static boolean isRedGo(Bitmap frame,Rect textRect) {
        int w=frame.getWidth(),h=frame.getHeight();
        int cx=textRect.centerX(),cy=textRect.centerY();
        if(cx<w*.12f||cx>w*.88f||cy<h*.50f||cy>h*.88f)return false;
        int good=0,total=0,offset=Math.max(20,(int)(w*.035f));
        for(int dx : new int[]{-offset,offset,-offset*2,offset*2})
            for(int dy : new int[]{-11,0,11}) {
                int x=cx+dx,y=cy+dy;
                if(x<0||y<0||x>=w||y>=h)continue;
                int c=frame.getPixel(x,y);
                int r=android.graphics.Color.red(c);
                int g=android.graphics.Color.green(c);
                int b=android.graphics.Color.blue(c);
                total++;
                if(r>105&&r>g*1.55f&&r>b*1.48f&&g<140)good++;
            }
        return total>=6&&good>=total/2;
    }

    private static Rect redActionInCard(Bitmap frame,Text recognized,int w,int h){
        Rect title=findContains(recognized,"irs agent");
        if(title==null)return null;
        // Scan the live card for the wide red Go, avoiding screen coordinates.
        int left=(int)(w*.18f),right=(int)(w*.83f);
        int top=Math.max(title.bottom,(int)(h*.52f));
        int bottom=(int)(h*.78f),best=0,bx=-1,by=-1;
        for(int y=top;y<bottom;y+=5){
            int begin=-1;
            for(int x=left;x<=right;x+=3){
                int c=frame.getPixel(x,y);
                int r=android.graphics.Color.red(c);
                int g=android.graphics.Color.green(c);
                int b=android.graphics.Color.blue(c);
                boolean red=r>105&&r>g*1.55f&&r>b*1.48f&&g<140;
                if(red&&begin<0)begin=x;
                if((!red||x+3>right)&&begin>=0){
                    int length=x-begin;
                    if(length>best){best=length;bx=(begin+x)/2;by=y;}
                    begin=-1;
                }
            }
        }
        if(best<w*.24f)return null;
        Rect touch=new Rect(bx-25,by-22,bx+25,by+22);
        return isRedGo(frame,touch)?clamp(touch,w,h):null;
    }

    private static Rect findExact(Text text,String label,Rect zone) {''',"green Go check")
# The original Go/Get button must also be confirmed green.
v=replace_one(v,
'''            // Green action button on the RIGHT of the Street Missions card.
            // This color/shape fallback is necessary:''',
'''            if(go!=null && !isGreenGo(frame,go))go=null;
            // Green action button on the RIGHT of the Street Missions card.
            // This color/shape fallback is necessary:''',"Street Mission button safety")

# A 90-second radar pin cooldown was making the bot appear frozen with
# "7 visually detected markers cooling down" in 20856.mp4. It need only
# prevent the immediate duplicate tap while the screen animates.
v=replace_one(v,
'''            recentlyTapped.removeIf(t -> now-t.at > 90000);''',
'''            recentlyTapped.removeIf(t -> now-t.at > 5500);''',"radar cooldown")
# Radar crests glow/shift within a marker, so allow a small tolerance for the
# *same* animated pin without relaxing button-text target verification.
s=replace_one(s,
'''   kotlin.math.abs(previous.centerX()-r.centerX())<32 &&
   kotlin.math.abs(previous.centerY()-r.centerY())<32){''',
'''   kotlin.math.abs(previous.centerX()-r.centerX())<
    (if(d.kind==VisionEngine.Kind.TAP_PIN)55 else 32) &&
   kotlin.math.abs(previous.centerY()-r.centerY())<
    (if(d.kind==VisionEngine.Kind.TAP_PIN)55 else 32)){''',"animated pin stability")

# The current double-OCR verification consumes most of the perceived time.
# Green Go buttons are already verified with game-specific text AND their
# color within the actual screenshot. Don't require a second full ML OCR
# pass merely to confirm their center again.
s=replace_one(s,
'''  if(streetHits<2){''',
'''  val verifiedGreenGo=d.kind==VisionEngine.Kind.TAP_GO &&
    (d.reason.startsWith("Street Missions") ||
     d.reason.startsWith("Recognized mission destination"))
  if(streetHits<2 && !verifiedGreenGo){''',"verified Go fast path")

# Return from confirmed VIP-only dialogs, then use pin cooldown to try another.
s=replace_one(s,
''' private var streetRewardDismisses=0''',
''' private var streetRewardDismisses=0
 private var streetBackAttempts=0''',"back retry state")
s=replace_one(s,
'''  streetRewardDismisses=0
  streetLastKind=""''',
'''  streetRewardDismisses=0
  streetBackAttempts=0
  streetLastKind=""''',"back state reset")
s=replace_one(s,
'''   if(StreetWarRadarScreen.isRadar(frame)){
    streetVisualVerifiedAt=SystemClock.elapsedRealtime()''',
'''   if(StreetWarRadarScreen.isRadar(frame)){
    streetBackAttempts=0
    streetVisualVerifiedAt=SystemClock.elapsedRealtime()''',"radar resets back")
s=replace_one(s,
''' private fun streetTap(r:Rect,kind:VisionEngine.Kind,serial:Int,w:Int,h:Int){
  if(r.width()<4||r.height()<4){''',
''' private fun streetTap(r:Rect,kind:VisionEngine.Kind,serial:Int,w:Int,h:Int){
  if(kind==VisionEngine.Kind.TAP_BACK){
   if(++streetBackAttempts>3){
    pauseStreetWars()
    streetStatus("VIP-only mission would not close. Paused, no blind taps.")
    return
   }
   val returned=performGlobalAction(GLOBAL_ACTION_BACK)
   if(!returned){
    pauseStreetWars()
    streetStatus("Android Back was rejected; paused.")
    return
   }
   streetActions++
   streetLastTap=SystemClock.elapsedRealtime()
   streetStatus("Skipping VIP-locked mission. Returning to radar.")
   handler.postDelayed({streetWarTick(serial)},450L)
   return
  }
  if(r.width()<4||r.height()<4){''',"verified back action")

# The OLD Turbo is now the baseline Slow. Speeds target app scheduling;
# actual screen-capture throttling and on-screen animations still apply.
s=replace_one(s,
''' private fun streetDelay(ms:Long):Long=when(streetSpeed){
  0->ms
  1->(ms*2L/3L).coerceAtLeast(90L)
  2->(ms/3L).coerceAtLeast(90L)
  else->(ms/4L).coerceAtLeast(90L)
 }''',
''' private fun streetDelay(ms:Long):Long=when(streetSpeed){
  0->(ms/4L).coerceAtLeast(70L)
  1->(ms/5L).coerceAtLeast(65L)
  2->(ms/6L).coerceAtLeast(60L)
  else->(ms/8L).coerceAtLeast(55L)
 }''',"speed curve")
s=replace_one(s,
'''    0->420L;1->284L;2->192L;else->160L''',
'''    0->160L;1->145L;2->130L;else->115L''',"screenshot pacing")
# Avoid a second tap in a still-animating card, regardless of speed choice.
s=replace_one(s,
'''     handler.postDelayed({streetWarTick(serial)},streetDelay(nextDelay))''',
'''     val settle=if(kind==VisionEngine.Kind.TAP_GO)330L
      else if(kind==VisionEngine.Kind.TAP_ATTACK)550L else 200L
     handler.postDelayed({streetWarTick(serial)},
      streetDelay(nextDelay).coerceAtLeast(settle))''',"post-tap settle")

# The optical mercenary switch never disappeared from the backend, but was
# moved inside collapsed SETUP. Show it in the normal Mercenaries fold.
# Newer source labels already explain that optical mode needs no TEACH.
# Preserve that wording; only upgrade the legacy label when present.
if '   text="Optical mode (no TEACH required)"' in p:
 assert p.count('   text="Optical mode (no TEACH required)"')==1
else:
 p=replace_one(p,
 '''   text="Experimental image tracking (optional)"''',
 '''   text="Optical mercenary tracking (recognize saved button images)"''',"optical label")
p=replace_one(p,
'''  setupSection.addView(adaptiveToggle)''',
'''  mercFold.addView(adaptiveToggle)''',"optical visibility")
# Honor fold-up menus for the separate gold option too.
# Mercenary purchase controls already live inside mercFold in the source panel.
# Keep this patch idempotent across both old and new source layouts.
if '  EnergyPurchaseControls.add(service,root,"styxy_merc_energy")' in p:
    p=replace_one(p,
      '  EnergyPurchaseControls.add(service,root,"styxy_merc_energy")',
      '  EnergyPurchaseControls.add(service,mercFold,"styxy_merc_energy")',"merc gold fold")
else:
    assert '  EnergyPurchaseControls.add(service,mercFold,"styxy_merc_energy")' in p, "merc energy controls missing"

p=replace_one(p,
'''"Street War speed · Fast ≈3× prior pacing"''',
'''"Street War speed · new Slow ≈ old Turbo"''',"speed caption")

assert "dark neighborhood" in v and "dark neighborhood" in s
assert "isGreenGo(frame,go)" in v and "streetBackAttempts" in s
assert "mercFold.addView(adaptiveToggle)" in p
service.write_text(s,encoding="utf-8")
vision.write_text(v,encoding="utf-8")
panel.write_text(p,encoding="utf-8")
print("v0.43: Dark Neighborhood recognition, verified green Go, VIP skip, faster Street War, optical toggle visible")
