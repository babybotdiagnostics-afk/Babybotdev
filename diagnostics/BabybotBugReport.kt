package com.styxy.bot

import android.content.Context
import android.os.SystemClock
import android.widget.Toast
import java.util.concurrent.atomic.AtomicBoolean

/**
 * Babybot: one-tap private report from the game overlay.
 *
 * Writes a bounded structured snapshot to the existing redacted rolling log
 * then asynchronously exports the same private ZIP as "Report Problem".
 * No screenshots, OCR contents, passwords, license codes or automatic upload.
 * This does not stop, pause or tap the game.
 */
object BabybotBugReport {
 private val exporting=AtomicBoolean(false)

 fun quickSave(context: Context, mode: String, lastStatus: String = "") {
  val app=context.applicationContext
  if(!exporting.compareAndSet(false,true)) {
   Toast.makeText(app,"Babybot is already saving a report.",Toast.LENGTH_SHORT).show()
   return
  }
  try {
   val now=SystemClock.elapsedRealtime()
   val relevant=when(mode) {
    "Raids" -> GoalProgressGuardian.Mode.RAIDS
    "Mercenaries" -> GoalProgressGuardian.Mode.MERCENARIES
    else -> null
   }
   val goal=relevant?.let{GoalGuardRegistry.guardian.snapshot(it)}
   val summary=buildString {
    append("USER_REPORT mode=").append(mode)
    append(" state=").append(goal?.state?.name ?: "UNKNOWN")
    append(" verified=").append(goal?.confirmed ?: -1)
    append(" goal=").append(goal?.target ?: "UNSET")
    append(" recoveries=").append(goal?.recoveries ?: 0)
    append(" lastProgressAgeMs=")
    append(if(goal==null)-1 else (now-goal.lastConfirmedAt).coerceAtLeast(0L))
    append(" stage=").append(goal?.stage?.take(90) ?: "UNKNOWN")
    append(" status=").append(lastStatus.take(120))
    append(" gameTapsSent=0 screenshotIncluded=false upload=false")
   }
   StyxyDiagnostics.status(app,"Babybot Bug Report",summary,
    "Save diagnostic evidence before changing game state",summary)
   StyxyDiagnostics.export(app) { file ->
    exporting.set(false)
    val message=if(file!=null)
     "Bug report saved. Babybot > Report Problem > Saved reports to share."
    else "Couldn't save diagnostic ZIP. Open Babybot > Report Problem."
    Toast.makeText(app,message,Toast.LENGTH_LONG).show()
   }
  }catch(_:Exception){
   exporting.set(false)
   Toast.makeText(app,"Bug report failed. Open Babybot > Report Problem.",Toast.LENGTH_LONG).show()
  }
 }
}
