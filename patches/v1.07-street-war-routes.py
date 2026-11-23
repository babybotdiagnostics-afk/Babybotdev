"""v1.07: repair both recorded Street War routes without changing any
Mercenary logic, Energy/gold policy, saved presets, licensing or update signing.
1) Assistance Tasks: visually verify the city handshake icon when OCR misses
   its label (recording 29842 / screenshot 21692).
2) Semi-auto: recognize the already-open Street Missions card before gating
   manual radar selection (recording 21683).
Runs only after the v1.06 patch.
"""
from pathlib import Path
import sys

root=Path(sys.argv[1])
src=root/"app/src/main/java/com/styxy/bot"
vision=src/"VisionEngine.java"
service=src/"OneAttackService.kt"
v=vision.read_text(encoding="utf-8")
s=service.read_text(encoding="utf-8")

def once(text,old,new,tag):
    count=text.count(old)
    assert count==1, f"v1.07 {tag}: expected one existing anchor, found {count}"
    return text.replace(old,new,1)

# Independent visual recognition of the handshake icon within the mansion
# contextual menu; this cannot accidentally choose the unrelated city shortcut.
v=once(v,
 '    private final CityStreetWarIconDetector cityIcon = new CityStreetWarIconDetector();',
 '    private final CityStreetWarIconDetector cityIcon = new CityStreetWarIconDetector();\n'
 '    private final CityAssistanceIconDetector assistanceIcon = new CityAssistanceIconDetector();',
 'visual Assistance detector field')

v=once(v,
 '    public boolean hasVisualCityIcon(Bitmap image) {',
 '    public boolean hasVisualAssistanceIcon(Bitmap image) {\n'
 '        return assistanceIcon.find(image) != null;\n'
 '    }\n'
 '    public boolean hasVisualCityIcon(Bitmap image) {',
 'recognition without readable Assistance label')

# The prior mission check relied on a misaligned visual-card ROI. The new
# visual check verifies both a red mission heading and the Go rectangle.
v=once(v,
 '''        boolean mission = all.contains("street missions") ||
            (all.contains("mission type") && all.contains("potential reward"));''',
 '''        boolean mission = all.contains("street missions") ||
            (all.contains("mission type") && all.contains("potential reward")) ||
            StreetWarMissionCard.visible(frame);''',
 'recognize both visible mission cards')

v=once(v,
 '''            if (go == null) {
                go = greenActionInCard(frame,text,w,h);
                action = "green Go/Get";
            }''',
 '''            if (go == null) {
                go = greenActionInCard(frame,text,w,h);
                action = "green Go/Get";
            }
            if(go==null){
                go=StreetWarMissionCard.goTarget(frame);
                action="visually verified Go";
            }''',
 'fallback to verified green button rather than unknown or Quick Complete')

v=once(v,
 '        if(mansionActions) {',
 '''        // Assistance is stage TWO, after a mission Go sends us to the city.
        // The recorded menu exposes its handshake even when ML OCR cannot
        // read the small Assistance label. Never reopen Street War first.
        if(!mission && !radarScreen && !formation){
            Rect assistance=assistanceIcon.find(frame);
            if(assistance!=null){
                if(usedMarches==null)
                    return Decision.hold("Assistance ready; waiting for march count");
                if(usedMarches>=5)
                    return Decision.hold("All five marches occupied");
                return Decision.tap(Kind.TAP_ASSIST,assistance,
                    "Verified city mansion Assistance handshake");
            }
        }
        if(mansionActions) {''',
 'choose Assistance before city launcher fallback')

s=once(s,
 '           !streetVision.hasVisualCityIcon(frame)){',
 '           !streetVision.hasVisualCityIcon(frame) &&\n'
 '           !streetVision.hasVisualAssistanceIcon(frame)){',
 'allow visually verified city Assistance menu past game recognition gate')

s=once(s,
 '''         streetSemiRadarWaiting=streetSemiAuto && streetSemiAwaitManual &&
          StreetWarRadarScreen.isRadar(frame) &&
          !StreetWarMissionCard.visible(frame)''',
 '''         // A green Go card is ON TOP OF the radar. The old semi-auto
         // gate sometimes treated it as an empty radar, refusing to tap Go.
         val liveMissionText=ocr.text.lowercase(java.util.Locale.ROOT)
         val missionCardOpen=StreetWarMissionCard.visible(frame) ||
          liveMissionText.contains("street missions") ||
          liveMissionText.contains("assistance tasks") ||
          (liveMissionText.contains("mission type") &&
           liveMissionText.contains("potential reward"))
         streetSemiRadarWaiting=streetSemiAuto && streetSemiAwaitManual &&
          StreetWarRadarScreen.isRadar(frame) && !missionCardOpen''',
 "let semi-auto advance the user-selected mission")

# Preserve "no radar pin taps" rule for Semi-Auto even when image detection
# is uncertain. An open verified mission card may trigger only TAP_GO.
assert 'd.kind==VisionEngine.Kind.TAP_PIN ||' in s
assert 'd.kind==VisionEngine.Kind.TAP_COLLECT ||' in s
assert 'streetSemiAuto' in s and 'streetSemiMissionChosen' in s
assert 'VisionEngine.Kind.TAP_ASSIST' in s
assert 'StreetWarMissionCard.goTarget(frame)' in v
assert 'CityAssistanceIconDetector' in v

vision.write_text(v,encoding="utf-8")
service.write_text(s,encoding="utf-8")
print("v1.07: Assistance handshake fallback and semi-auto mission-card recognition enabled")
