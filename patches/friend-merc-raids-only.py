"""Build Babybot from current STYXYBOT engines, with Mercenaries and Raids only.

Run after all gameplay features are assembled and after the OWNER APK is saved.
Do not change shared engines, licensing, energy, STOP, diagnostics, or the
independent FRIEND application ID. UI reduction must match the latest Season
Raider installation rather than silently reusing an obsolete panel anchor.
"""
from pathlib import Path
import sys

project = Path(sys.argv[1])
panel = project / "app/src/main/java/com/styxy/bot/TeachPanel.kt"
source = panel.read_text(encoding="utf-8")
anchor = "  SeasonFarmingControls.add(service,root,startSeason,startRaider)"
assert source.count(anchor) == 1, "Expected current 2-mode Season panel anchor exactly once"
source = source.replace(anchor, """  // Babybot: only Mercenaries and Raids launch controls are exposed.
  // Shared engines remain compiled, for exact behavior parity and safe STOP.
  root.removeView(streetToggle)
  root.removeView(swFold)
  root.removeView(semiStreetButton)
""", 1)
for required in (
    "root.addView(raidRow)",
    'text="20"',
    "root.removeView(streetToggle)",
    "root.removeView(swFold)",
    "root.removeView(semiStreetButton)",
):
    assert required in source, "Missing Babybot UI requirement: " + required
assert "SeasonFarmingControls.add(service,root" not in source
# Put the one-tap 200 shortcut BESIDE the Mercenary tab, not hidden inside
# its expanded options. This sets the existing v0.62 one-shot preference and
# invokes the identical Mercenary engine, speed/preset/energy rules, and STOP.
old_merc_row="  root.addView(mercToggle);root.addView(mercFold)"
assert source.count(old_merc_row)==1, "Mercenary tab anchor changed"
quick_merc_row="""  val babyMercRow=LinearLayout(service).apply {
   orientation=LinearLayout.HORIZONTAL
   gravity=Gravity.CENTER_VERTICAL
  }
  babyMercRow.addView(mercToggle,LinearLayout.LayoutParams(0,dp(48),1f))
  val babyAuto200=Button(service).apply {
   text="200";isAllCaps=false
   contentDescription="Auto-Finish 200 Mercenaries"
   setOnClickListener {
    if(isStopped||tapInFlight)return@setOnClickListener
    speedPrefs.edit().putBoolean("auto_finish_once",true).apply()
    close()
    runSequence()
   }
  }
  BetaChrome.button(babyAuto200,BetaChrome.Role.PRIMARY,true)
  babyMercRow.addView(babyAuto200,LinearLayout.LayoutParams(dp(58),dp(48)))
  root.addView(babyMercRow);root.addView(mercFold)"""
source=source.replace(old_merc_row,quick_merc_row,1)
assert 'text="▶ AUTO-FINISH · 200 MERCS"' in source, "Underlying 200 automation is missing"
assert 'auto_finish_once' in source, "One-shot 200 auto-finish preference is missing"
assert source.count('contentDescription="Auto-Finish 200 Mercenaries"')==1

# The shared controller's default hint still mentions Street Wars even when
# that tab is removed. Retain Advanced Settings: it is for Mercenary teaching.
old_hint='text="Choose Mercenaries or Street War. Advanced Settings contains optional calibration."'
assert source.count(old_hint)==1, "Expected old floating controller hint exactly once"
source=source.replace(old_hint,
    'text="Babybot: choose Mercenaries or Raids. Advanced Settings calibrates Mercenary taps."')
panel.write_text(source, encoding="utf-8")

# Brand BOTH the in-game controller and main screen; do this only after
# the already-preserved OWNER APK is built so the OWNER interface is untouched.
chrome=project / "app/src/main/java/com/styxy/bot/BetaChrome.kt"
wordmark=chrome.read_text(encoding="utf-8")
legacy_title='text="S̸͟͞T̸͟͞Y̸͟͞X͟͞YBOT"'
legacy_subtitle='text="S T Y X Y B O T   •   B E T A"'
assert wordmark.count(legacy_title)==1, "Babybot wordmark anchor changed"
assert wordmark.count(legacy_subtitle)==1, "Babybot subtitle anchor changed"
wordmark=wordmark.replace(legacy_title, 'text="Babybot ❤️❤️"', 1)
wordmark=wordmark.replace(legacy_subtitle,
    'text="M E R C E N A R I E S   •   R A I D S"',1)
chrome.write_text(wordmark, encoding="utf-8")

# Distinct Babybot launcher icon, matching the two red hearts in the title.
# This icon affects only the separately built FRIEND APK, never STYXYBOT OWNER.
icon = project / "app/src/main/res/drawable/styxy_beta_icon.xml"
assert icon.is_file(), "Expected launcher drawable missing"
icon.write_text("""<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp" android:height="108dp"
    android:viewportWidth="108" android:viewportHeight="108">
    <path android:fillColor="#101118" android:pathData="M8,8 L100,8 L100,100 L8,100 Z"/>
    <path android:fillColor="#3B1720" android:pathData="M14,14 L94,14 L94,94 L14,94 Z"/>
    <path android:fillColor="#E52343" android:pathData="M36,72 C29,65 17,56 17,43 C17,33 25,27 33,27 C39,27 43,30 47,36 C52,28 61,26 68,30 C75,34 78,44 73,53 C69,61 47,72 36,80 Z"/>
    <path android:fillColor="#FF365A" android:pathData="M72,79 C64,71 51,62 51,49 C51,39 59,32 68,32 C75,32 79,35 83,41 C88,35 96,36 99,45 C104,60 85,72 72,85 Z"/>
    <path android:fillColor="#FF9AAF" android:pathData="M23,42 C24,35 29,32 35,32 L36,37 C31,37 29,40 28,44 Z M57,49 C58,43 63,39 68,38 L69,43 C65,44 63,47 62,51 Z"/>
</vector>
""", encoding="utf-8")
print("Babybot uses latest Mercenary/Raid engines; only Mercenary/Raid entrypoints remain and twin-heart icon installed.")
