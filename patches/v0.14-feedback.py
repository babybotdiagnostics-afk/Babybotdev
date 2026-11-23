from pathlib import Path
import sys
p=Path(sys.argv[1]); s=p.read_text()
needle=' private val receiver = object : BroadcastReceiver() {'
s=s.replace(' private lateinit var status: TextView', ' private lateinit var status: TextView\n private lateinit var attackStatus: TextView')
assert s.count(needle)==1
s=s.replace(needle,''' private val attackFeedback = object : BroadcastReceiver() {
  override fun onReceive(context: Context?, intent: Intent?) {
   if (intent?.action == OneAttackService.FEEDBACK)
    attackStatus.text = intent.getStringExtra(OneAttackService.MESSAGE) ?: "One-attack status unavailable"
  }
 }
'''+needle)
s=s.replace('  root.addView(title);root.addView(status);', '''  attackStatus = TextView(this).apply {
   text="ONE-ATTACK: Idle"
   textSize=15f
   setTextColor(android.graphics.Color.CYAN)
   setPadding(0,8,0,8)
  }
  root.addView(title);root.addView(status);root.addView(attackStatus);''')
needle='  else @Suppress("DEPRECATION") registerReceiver(receiver,filter)'
assert s.count(needle)==1
s=s.replace(needle,'''  else @Suppress("DEPRECATION") registerReceiver(receiver,filter)
  val attackFilter=IntentFilter(OneAttackService.FEEDBACK)
  if(android.os.Build.VERSION.SDK_INT>=33) registerReceiver(attackFeedback,attackFilter,RECEIVER_NOT_EXPORTED)
  else @Suppress("DEPRECATION") registerReceiver(attackFeedback,attackFilter)''')
needle=' override fun onStop(){super.onStop();unregisterReceiver(receiver)}'
assert s.count(needle)==1
s=s.replace(needle,' override fun onStop(){super.onStop();unregisterReceiver(receiver);unregisterReceiver(attackFeedback)}')
p.write_text(s)
