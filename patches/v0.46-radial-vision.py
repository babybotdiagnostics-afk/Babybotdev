"""v0.46: route every on-radar mission submenu and Assistance Tasks modal.
Runs after legacy v0.43 Go/safety patch so those validated color checks
remain intact. This is independent of the new mercenary optical changes.
"""
from pathlib import Path
import sys

p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8")
def once(old,new):
 global s
 n=s.count(old)
 if n!=1: raise AssertionError("v0.46 VisionEngine anchor %d: %s"%(n,old[:120]))
 s=s.replace(old,new)

once('TAP_TARGET, TAP_PIN, TAP_REOPEN', 'TAP_TARGET, TAP_PIN, TAP_MENU, TAP_REOPEN')
choice=r'''
    /**
     * Multi-task pin menus in 20868.mp4 contain rows for Street Trading,
     * Recruit Crew Members, Eliminate Street Forces and Protection Fees.
     * The radar remains visible beneath these rows. OCR the row and select
     * ONE option before looking for any new radar target.
     */
    private int menuSelectionIndex=0;
    public void recordMenuSelection(){menuSelectionIndex++;}
    private Decision radialChoice(Text text,int w,int h){
        String all=text.getText().toLowerCase(Locale.ROOT);
        if(all.contains("street missions") || all.contains("mission type") ||
           all.contains("potential reward"))return null;
        String[] choices={"recruit crew","protection fees","street trading",
                          "eliminate street","assistance tasks","assistance task"};
        List<Rect> targets=new ArrayList<>();
        List<String> names=new ArrayList<>();
        for(Text.TextBlock block:text.getTextBlocks())for(Text.Line line:block.getLines()){
            Rect r=line.getBoundingBox();
            if(r==null || r.centerY()<h*.35f || r.centerY()>h*.81f ||
               r.centerX()<w*.08f || r.centerX()>w*.95f)continue;
            String value=line.getText().toLowerCase(Locale.ROOT);
            for(String choice:choices)if(value.contains(choice)){
                targets.add(r);names.add(value);break;
            }
        }
        if(targets.isEmpty())return null;
        // Hold this choice stable across the two verification screenshots.
        // Advance only after Android confirms the menu-row tap. That lets
        // grouped markers visit ALL mission types instead of first forever.
        int pick=Math.floorMod(menuSelectionIndex,targets.size());
        return Decision.tap(Kind.TAP_MENU,padded(targets.get(pick),w,h,10,8),
            "Choose radar mission: "+names.get(pick));
    }

'''
once('    /** Dismiss reward results only after reading the actual game text. */',
    choice+'    /** Dismiss reward results only after reading the actual game text. */')
once('        boolean mission = all.contains("street missions");',
     '''        // "Assistance Tasks" uses the same reward/Go modal but a
        // different title. Trust its Mission Type + Potential Reward cues.
        boolean mission = all.contains("street missions") ||
            (all.contains("mission type") && all.contains("potential reward"));''')
once('        boolean formation = all.contains("quick select") &&',
'''        if(radarScreen && !mission){
            Decision submenu=radialChoice(text,w,h);
            if(submenu!=null)return submenu;
        }
        boolean formation = all.contains("quick select") &&''')
once('''            if (go == null) {
                go = findExact(text, "get", null);
                action = "Get";
            }''',
'''            if (go == null) {
                go = findExact(text, "get", null);
                if(go!=null && (go.centerY()<h*.53f || go.centerY()>h*.85f))
                    go=null;
                action = "Get";
            }''')
# The new mission router must not bypass v0.43's verified green- or red-button
# appearance checks. In particular it never taps Quick Complete/Complete All.
assert 'isGreenGo(frame,go)' in s
assert 'TAP_BACK' in s
assert 'TAP_MENU' in s
p.write_text(s,encoding="utf-8")
print("v0.46 VisionEngine: contextual radial choices + Assistance Tasks + Get")
