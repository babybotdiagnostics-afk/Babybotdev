"""v0.87: enforce license while async energy gestures are in flight.
The Mercenary/Street Wars start and tick gates are insufficient if an
EnergyRecovery callback is already queued when a license is revoked.
Every intermediate gesture calls Session.active and must fail closed.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8")
old_merc="active={enabled&&taughtRun&&current==token}"
new_merc="active={enabled&&taughtRun&&current==token&&LicenseAccess.allowed(this)}"
old_street="active={streetEnabled&&!streetPaused&&serial==streetSerial}"
new_street="active={streetEnabled&&!streetPaused&&serial==streetSerial&&LicenseAccess.allowed(this)}"
assert s.count(old_merc)==1, "Expected one Mercenary Energy entry point"
assert s.count(old_street)==1, "Expected one Street Wars Energy entry point"
s=s.replace(old_merc,new_merc).replace(old_street,new_street)
p.write_text(s,encoding="utf-8")
print("v0.87: both async EnergyRecovery flows obey the same signed license gate")
