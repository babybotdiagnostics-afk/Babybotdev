"""v0.53: correct Mercenary preset placement and expose selectable gold limit.
Run after v0.52. GamePresetRow.kt is copied separately by the workflow.
"""
from pathlib import Path
import sys

service=Path(sys.argv[1]); panel=Path(sys.argv[2])
s=service.read_text(encoding="utf-8")
p=panel.read_text(encoding="utf-8")
def once(src,old,new,why):
 n=src.count(old)
 if n!=1: raise AssertionError(f"v0.53 {why} expected one anchor, found {n}")
 return src.replace(old,new)

# Both modes use same quantity selection and verification engine, but separate
# explicit permissions and GOLD limits. A missing cap defaults to 200, not 8000.
s=once(s,
 'mercBatchQuantity=40',
 '''mercBatchQuantity=(mercBuyPrefs.getInt("max_gold_per_start",200)
   .coerceIn(200,8000)/200).coerceIn(1,40)''',
 "merc gold limit")
s=once(s,
 'streetBatchQuantity=40',
 '''streetBatchQuantity=(purchaseSettings.getInt("max_gold_per_start",200)
   .coerceIn(200,8000)/200).coerceIn(1,40)''',
 "street gold limit")

# Keep Mercenary control inside the Mercenary fold, not outside both menus.
# v0.43 already moved the control to the Mercenary fold on some builds.
if 'EnergyPurchaseControls.add(service,root,"styxy_merc_energy")' in p:
 p=once(p,
  'EnergyPurchaseControls.add(service,root,"styxy_merc_energy")',
  'EnergyPurchaseControls.add(service,mercFold,"styxy_merc_energy")',
  "merc purchase control location")
else:
 assert 'EnergyPurchaseControls.add(service,mercFold,"styxy_merc_energy")' in p
p=once(p,
 '"Troop preset · 1–10"',
 '"Troop preset · 1–6 visible; 7–10 require scrolling"',
 "explain visible preset limitations")

assert 'max_gold_per_start' in s
assert 'EnergyPurchaseControls.add(service,mercFold,' in p
service.write_text(s,encoding="utf-8")
panel.write_text(p,encoding="utf-8")
print("v0.53 applied: selectable mode-specific gold cap; Mercenary row fix")
