from pathlib import Path
import sys
p = Path(sys.argv[1])
s = p.read_text()
old = '''      status.text=if(similarity>=0.86)
       "DRY RUN · Preset $preset ring resembles saved selection ("+"%.0f".format(similarity*100)+"%). VERIFY troops manually before NEXT STEP."
       else "DRY RUN · Preset $preset ring NOT verified ("+"%.0f".format(similarity*100)+"%)."'''
new = '''      consecutivePresetMatches = if (similarity >= 0.93) consecutivePresetMatches + 1 else 0
      val percent = "%.0f".format(similarity*100)
      status.text = if(consecutivePresetMatches >= 2)
       "DRY RUN · Preset $preset visually matched ($percent%, 2+ frames). Verify troops manually."
       else "DRY RUN · Preset $preset NOT verified ($percent%). Need 93% on two frames."'''
assert s.count(old) == 1
s = s.replace(old,new)
s = s.replace(' private var consecutiveMatches = 0', ' private var consecutiveMatches = 0\n private var consecutivePresetMatches = 0')
s = s.replace('    consecutiveMatches = 0\n    text = if (dryRun)', '    consecutiveMatches = 0\n    consecutivePresetMatches = 0\n    text = if (dryRun)')
s = s.replace('     consecutiveMatches=0\n     preview.setMatch(null)', '     consecutiveMatches=0\n     consecutivePresetMatches=0\n     preview.setMatch(null)')
s = s.replace('    if(!presetReady() || reference == null) {', '    if(!presetReady() || reference == null) {\n     consecutivePresetMatches = 0')
s = s.replace('STYXY BOT · V0.10','STYXY BOT · V0.11')
p.write_text(s)
