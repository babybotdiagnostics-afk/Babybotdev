"""v0.48 fix: buying 50 Energy fails at 6/100 for a 10-Energy mercenary attack.

Recorded proof: 20911.mp4 shows "Energy balance is 6. Automatic purchase
refused while at least 5 energy remains", although the formation screen
clearly says "Cost: 10". The guard was accidentally using the 5-energy
Street War cost for both modes.

Make the minimum energy mode-specific; keep explicit opt-in, one batch
per START, exact quantity/price verification, and no blind purchase.
"""
from pathlib import Path
import sys

energy=Path(sys.argv[1])
service=Path(sys.argv[2])
e=energy.read_text(encoding="utf-8")
s=service.read_text(encoding="utf-8")

def one(src,old,new,label):
    n=src.count(old)
    if n!=1: raise AssertionError(f"v0.48 {label}: expected one anchor, found {n}")
    return src.replace(old,new)

e=one(e,
"""  var beforeEnergy:Int?=null
 )""",
"""  var beforeEnergy:Int?=null,
  val minimumEnergyRequired:Int=5
 )""","session cost")

e=one(e,
"""  purchaseQuantity:Int=1,
  recordPurchase:(Int)->Unit={}
 ):Boolean{""",
"""  purchaseQuantity:Int=1,
  minimumEnergyRequired:Int=5,
  recordPurchase:(Int)->Unit={}
 ):Boolean{""","begin signature")

e=one(e,
"""   quantity,allowPurchase,recordPurchase,quantity*200)""",
"""   quantity,allowPurchase,recordPurchase,quantity*200,
   minimumEnergyRequired=minimumEnergyRequired.coerceIn(1,50))""","create session")

e=one(e,
"""  // An empty can inventory is NOT proof that more energy is required.
  // Buy only when the Energy bar itself reads below the 5-energy cost
  // shown for the missions in the user's recording. Fail closed if OCR
  // cannot verify the remaining balance.""",
"""  // Empty 50-Energy inventory by itself is not purchase authorization.
  // On the screen that triggered recovery, Mercenary Attack costs 10,
  // while the confirmed Street War flow costs 5. Apply the current mode's
  // *required* energy, not a universal minimum that blocks at 6/100.
  // Fail closed if the game energy balance cannot be read.""","buy cost explanation")

e=one(e,
"""   if(remaining==null || remaining>=5){""",
"""   if(remaining==null || remaining>=s.minimumEnergyRequired){""",
"guard threshold")

e=one(e,
"""       ". Automatic purchase refused while at least 5 energy remains.")""",
"""       ". Purchase unnecessary; next action requires "+
       s.minimumEnergyRequired+" energy.")""","clear status")

# Both bots use the same EnergyRecovery, but a different known cost.
s=one(s,
"""   allowPurchase=mercAutoBuy,
   purchaseQuantity=mercBatchQuantity,""",
"""   allowPurchase=mercAutoBuy,
   purchaseQuantity=mercBatchQuantity,
   minimumEnergyRequired=10,""","merc cost 10")

s=one(s,
"""     allowPurchase=streetAutoBuy,
     purchaseQuantity=streetBatchQuantity,""",
"""     allowPurchase=streetAutoBuy,
     purchaseQuantity=streetBatchQuantity,
     minimumEnergyRequired=5,""","street cost 5")

assert 'remaining>=s.minimumEnergyRequired' in e
assert 'minimumEnergyRequired=10' in s
assert 'minimumEnergyRequired=5' in s
assert 'val minimumEnergyRequired:Int=5' in e
energy.write_text(e,encoding="utf-8")
service.write_text(s,encoding="utf-8")
print("v0.48 applied: 6/100 permits Mercenary's 10-Energy purchase; Street War retains 5-Energy guard")
