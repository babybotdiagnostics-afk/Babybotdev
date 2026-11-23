"""v0.41 unified controllers and configurable fast Street War cadence.
Runs after the existing v0.33 integration patch, never alters app identity.
"""
from pathlib import Path
import re
import sys

service = Path(sys.argv[1])
s = service.read_text(encoding="utf-8")

def once(old, new):
    global s
    n = s.count(old)
    if n != 1:
        raise AssertionError("v0.41 service marker expected exactly once, got %d: %s" % (n, old[:110]))
    s = s.replace(old, new)

# Expand the already-existing mercenary TeachPanel, no second floating window.
once('   {openMarchMonitor()})',
     '    {openMarchMonitor()}, {startStreetWars()}, {pauseStreetWars()},\n'
     '    {stopStreetWars("Street War stopped.")})')
once(' private fun stopAndKeepController(){',
     ' private fun stopAndKeepController(){\n'
     '  if(streetEnabled)stopStreetWars("Street War stopped from shared STOP.")')
start = s.index(' private fun openStreetWars(){')
end = s.index(' private fun startStreetWars(){', start)
s = s[:start] + ''' private fun openStreetWars(){
  if(taughtRun||enabled)halt("Switched from Mercenaries to Street War.")
  if(teachPanel==null)teachPanel=createTeachPanel()
  teachPanel?.open()
  teachPanel?.expandStreetWars()
  streetStatus("Open Street War in Mafia City and tap START.")
 }

 ''' + s[end:]
once('  halt("Street Wars auto mode active; mercenary mode stopped.")\n'
     '  if(streetPanel?.visible!=true)openStreetWars()',
     '  if(taughtRun||enabled)halt("Mercenary mode stopped for Street War.")\n'
     '  if(teachPanel==null)teachPanel=createTeachPanel()')
once(' private val speedNames=listOf("Slow","Average","Fast","Turbo")',
''' private var streetSpeed=2
 private fun streetDelay(ms:Long):Long=when(streetSpeed){
  0->ms
  1->(ms*2L/3L).coerceAtLeast(90L)
  2->(ms/3L).coerceAtLeast(90L)
  else->(ms/4L).coerceAtLeast(90L)
 }
 private fun streetStatus(message:String){
  teachPanel?.updateStreetStatus(message)
 }
 private val speedNames=listOf("Slow","Average","Fast","Turbo")''')
once('  streetBatchQuantity=purchaseSettings.getInt("batch_quantity",1).coerceIn(1,40)',
     '  streetBatchQuantity=40')
once('  streetBatchLimit=purchaseSettings.getInt("max_batches",1).coerceIn(1,10)',
     '  streetBatchLimit=1')
once('  streetBatches=0\n  streetPanel?.update("AUTO active.',
'''  streetBatches=0
  streetSpeed=getSharedPreferences("styxy_street_speed",Context.MODE_PRIVATE)
   .getInt("speed_mode",2).coerceIn(0,3)
  streetPanel?.update("AUTO active.''')
once('  val serial=streetSerial\n  handler.postDelayed({streetWarTick(serial)},900L)',
'''  val serial=streetSerial
  teachPanel?.showStopOnly()
  handler.postDelayed({streetWarTick(serial)},streetDelay(900L))''')
# No old StreetWarsOverlay instance is created: use the unified menu status.
s=s.replace('streetPanel?.update(', 'streetStatus(')
s=s.replace('streetPanel?.screenBounds()', 'teachPanel?.screenBounds()')
# Control speed independently of the Mercenary settings, while adapting to
# Android screenshot rate-limiting already implemented in screenshotFrame().
once('val baseScreenshotInterval=when(taughtSpeed){',
'''val baseScreenshotInterval=if(streetEnabled)when(streetSpeed){
    0->420L;1->284L;2->192L;else->160L
   } else when(taughtSpeed){''')
# Speed up only Street War timers. Leave the safety/cancel checks intact.
a=s.index(' private fun streetWarTick(')
b=s.index(' private fun isGamePackage(', a)
part=s[a:b]
part=re.sub(r'handler.postDelayed\(\{streetWarTick\(serial\)\},(\d+)L\)',
            r'handler.postDelayed({streetWarTick(serial)},streetDelay(\1L))',part)
part=part.replace('SystemClock.elapsedRealtime()-streetLastTap<650L',
                  'SystemClock.elapsedRealtime()-streetLastTap<streetDelay(650L)')
part=part.replace('handler.postDelayed({streetWarTick(serial)},\n     if(d.kind==VisionEngine.Kind.TAP_PIN)260L else 420L)',
                  'handler.postDelayed({streetWarTick(serial)},streetDelay(\n'
                  '     if(d.kind==VisionEngine.Kind.TAP_PIN)260L else 420L))')
part=part.replace('val delay=random.nextLong(110L,270L)',
                  'val delay=streetDelay(random.nextLong(110L,270L))')
part=part.replace('handler.postDelayed({streetWarTick(serial)},nextDelay)',
                  'handler.postDelayed({streetWarTick(serial)},streetDelay(nextDelay))')
part=part.replace('streetUnknown+"/8")','streetUnknown+"/16")')
part=part.replace('streetUnknown>=8','streetUnknown>=16')
s=s[:a]+part+s[b:]
once('mercBatchQuantity=mercBuyPrefs.getInt("batch_quantity",1).coerceIn(1,40)',
     'mercBatchQuantity=40')
once('mercBatchLimit=mercBuyPrefs.getInt("max_batches",1).coerceIn(1,10)',
     'mercBatchLimit=1')
assert 'streetDelay(nextDelay)' in s
assert 'streetStatus("AUTO active.' in s
assert 'streetPanel?.update(' not in s
assert 'TeachPanel(this' in s
service.write_text(s, encoding="utf-8")
print("v0.41: unified menu, ~3x Fast Street War, per-mode gold opt-in, march safeguards kept.")
