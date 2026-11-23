package com.styxy.bot

import android.content.Context
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.FileOutputStream
import java.io.OutputStreamWriter
import java.util.ArrayDeque
import java.util.UUID
import java.util.concurrent.ArrayBlockingQueue
import java.util.concurrent.ThreadFactory
import java.util.concurrent.ThreadPoolExecutor
import java.util.concurrent.TimeUnit
import java.util.zip.ZipEntry
import java.util.zip.ZipOutputStream

/**
 * Privacy-first, non-blocking recorder. All routine disk IO and ZIP creation run
 * off the gameplay/UI thread. No screen captures, raw OCR contents, activation
 * codes, credentials, or game account identifiers are collected.
 *
 * Uploading is deliberately NOT implemented until an authenticated private
 * server and on-device consent flow have been configured and reviewed.
 */
object StyxyDiagnostics {
 private const val MAX_EVENTS = 300
 private const val MAX_LOG_BYTES = 512 * 1024L
 private const val MAX_REPORTS = 8
 private const val MAX_REPORT_BYTES = 8 * 1024 * 1024L
 private val io = ThreadPoolExecutor(1,1,0L,TimeUnit.MILLISECONDS,
  ArrayBlockingQueue<Runnable>(2048),
  ThreadFactory { r -> Thread(r,"styxy-diagnostic-io").apply { isDaemon=true } },
  ThreadPoolExecutor.DiscardOldestPolicy())
 private val main = Handler(Looper.getMainLooper())
 private val lock = Any()
 private val events = ArrayDeque<JSONObject>()
 private val warningTimes = HashMap<String, ArrayDeque<Long>>()
 private val lastReports = HashMap<String, Long>()
 private var previousInfo = ""
 private var previousInfoAt = 0L
 @Volatile private var installedCrashHandler = false

 private fun directory(context: Context): File =
  File(context.applicationContext.filesDir, "styxy_diagnostics").apply { mkdirs() }

 fun initialize(context: Context) {
  if (installedCrashHandler) return
  synchronized(lock) {
   if (installedCrashHandler) return
   val original = Thread.getDefaultUncaughtExceptionHandler()
   Thread.setDefaultUncaughtExceptionHandler { thread, throwable ->
    try {
     val app = context.applicationContext
     val msg = "Uncaught exception in " + thread.name + ": " +
      throwable.javaClass.simpleName + " " + (throwable.message ?: "")
     val item = makeEvent("runtime", msg, "App remains running",
      "Terminated by an uncaught exception",
      DiagnosticPolicy.Decision(DiagnosticPolicy.Severity.CRITICAL,
       DiagnosticPolicy.Cause.APP, "UNCAUGHT_EXCEPTION"), 1)
     synchronized(lock) {
      addToMemory(item)
      append(app, item)
      createZip(app, "critical-crash")
     }
    } catch (_: Throwable) { }
    if (original != null) original.uncaughtException(thread, throwable)
    else android.os.Process.killProcess(android.os.Process.myPid())
   }
   installedCrashHandler = true
  }
 }

 private fun makeEvent(
  subsystem: String, message: String, expected: String, actual: String,
  result: DiagnosticPolicy.Decision, count: Int
 ): JSONObject = JSONObject()
  .put("utc_ms", System.currentTimeMillis())
  .put("elapsed_ms", SystemClock.elapsedRealtime())
  .put("subsystem", DiagnosticPolicy.redact(subsystem).take(60))
  .put("severity", result.severity.name)
  .put("attribution", result.cause.name)
  .put("error_code", result.code)
  .put("expected", DiagnosticPolicy.redact(expected))
  .put("actual", DiagnosticPolicy.redact(actual))
  .put("message", DiagnosticPolicy.redact(message))
  .put("occurrences_2m", count)

 private fun addToMemory(item: JSONObject) {
  events.addLast(item)
  while (events.size > MAX_EVENTS) events.removeFirst()
 }
 private fun append(context: Context, item: JSONObject) {
  val dir = directory(context)
  val active = File(dir, "events.jsonl")
  if (active.length() > MAX_LOG_BYTES) {
   File(dir, "events.previous.jsonl").delete()
   active.renameTo(File(dir, "events.previous.jsonl"))
  }
  active.appendText(item.toString() + "\n", Charsets.UTF_8)
 }
 private fun fingerprint(subsystem: String, value: String): String =
  subsystem + ":" + value.lowercase().replace(Regex("[0-9]+"),"#").take(120)

 /** Fail-open. Exceptions in diagnostics must never interrupt gameplay. */
 fun status(context: Context, subsystem: String, message: String,
            expected: String = "", actual: String = "") {
  try {
   initialize(context)
   val now = SystemClock.elapsedRealtime()
   val base = DiagnosticPolicy.classify(message)
   // Sample successful high-frequency status updates; never suppress failures.
   if (base.severity == DiagnosticPolicy.Severity.INFO) {
    synchronized(lock) {
     if (previousInfo == message && now - previousInfoAt < 1000L) return
     previousInfo = message
     previousInfoAt = now
    }
   }
   record(context, subsystem, message, expected, actual, base, now)
  } catch (_: Exception) { }
 }

 fun failure(context: Context, subsystem: String, errorCode: String,
             expected: String, actual: String, appCaused: Boolean? = null) {
  try {
   initialize(context)
   val base = DiagnosticPolicy.classify(actual)
   val cause = when(appCaused) {
    true -> DiagnosticPolicy.Cause.APP
    false -> DiagnosticPolicy.Cause.ENVIRONMENT
    null -> base.cause
   }
   val severity = if (base.severity == DiagnosticPolicy.Severity.INFO)
    DiagnosticPolicy.Severity.WARNING else base.severity
   record(context, subsystem, actual, expected, actual,
    DiagnosticPolicy.Decision(severity,cause,
     DiagnosticPolicy.redact(errorCode).take(64)),
    SystemClock.elapsedRealtime())
  } catch (_: Exception) { }
 }

 private fun record(context: Context, subsystem: String, message: String,
                    expected: String, actual: String,
                    base: DiagnosticPolicy.Decision, now: Long) {
  val app = context.applicationContext
  val key = fingerprint(subsystem, message)
  var shouldSnapshot = false
  val item: JSONObject
  synchronized(lock) {
   var count = 1
   if (base.severity == DiagnosticPolicy.Severity.WARNING) {
    val times = warningTimes.getOrPut(key) { ArrayDeque() }
    while (times.isNotEmpty() && now - times.first > 120000L) times.removeFirst()
    times.addLast(now)
    count = times.size
    if (warningTimes.size > 100) warningTimes.clear()
   }
   val result = DiagnosticPolicy.escalate(base, count)
   item = makeEvent(subsystem, message, expected, actual, result, count)
   addToMemory(item)
   if (result.severity == DiagnosticPolicy.Severity.CRITICAL) {
    val last = lastReports[key] ?: -900001L
    if (now - last >= 900000L) {
     lastReports[key] = now
     shouldSnapshot = true
    }
   }
  }
  io.execute {
   try {
    append(app, item)
    if (shouldSnapshot) createZip(app, "critical")
   } catch (_: Exception) { /* Diagnostics cannot crash or slow the bot. */ }
  }
 }

 private fun metadata(context: Context, reason: String, reportId: String): JSONObject {
  val info = context.packageManager.getPackageInfo(context.packageName,0)
  val build = if (Build.VERSION.SDK_INT >= 28) info.longVersionCode
    else { @Suppress("DEPRECATION") info.versionCode.toLong() }
  val display = context.resources.displayMetrics
  return JSONObject()
   .put("schema", 1).put("report_id", reportId)
   .put("created_utc_ms", System.currentTimeMillis())
   .put("reason", reason)
   .put("app_package", context.packageName)
   .put("app_version", info.versionName ?: "?")
   .put("build_number", build)
   .put("android_api", Build.VERSION.SDK_INT)
   .put("manufacturer", DiagnosticPolicy.redact(Build.MANUFACTURER))
   .put("device_model", DiagnosticPolicy.redact(Build.MODEL))
   .put("screen_width_px", display.widthPixels)
   .put("screen_height_px", display.heightPixels)
   .put("screen_density_dpi", display.densityDpi)
   .put("screenshots_included", false)
   .put("automatic_upload_available", false)
 }

 /** Run only on the IO executor, except in the terminal crash handler. */
 private fun createZip(context: Context, reason: String, testerNote: String = ""): File {
  val dir = directory(context)
  val id = UUID.randomUUID().toString()
  val file = File(dir,"report-" + System.currentTimeMillis() + "-" + id + ".zip")
  val snapshot = synchronized(lock) { JSONArray(events.toList()) }
  val failures = (0 until snapshot.length()).mapNotNull { snapshot.optJSONObject(it) }
   .filter { it.optString("severity") == "WARNING" ||
             it.optString("severity") == "CRITICAL" }
  val latestFailure = failures.lastOrNull()
  val entries=linkedMapOf(
   "summary.json" to metadata(context,reason,id)
    .put("tester_note",DiagnosticPolicy.redact(testerNote.trim()).take(500))
    .put("failure_count",failures.size)
    .put("last_failure_code",latestFailure?.optString("error_code") ?: "NONE")
    .put("last_failure_subsystem",latestFailure?.optString("subsystem") ?: "NONE")
    .put("event_count",snapshot.length())
    .put("last_event",if(snapshot.length()>0)
     snapshot.optJSONObject(snapshot.length()-1) else JSONObject())
    .toString(2),
   "recent_events.json" to snapshot.toString(2)
  )
  val log=File(dir,"events.jsonl")
  if(log.exists()) entries["rolling_log.jsonl"]=
   log.readText(Charsets.UTF_8).takeLast(MAX_LOG_BYTES.toInt())
  val previous=File(dir,"events.previous.jsonl")
  if(previous.exists()) entries["previous_log.jsonl"]=
   previous.readText(Charsets.UTF_8).takeLast(MAX_LOG_BYTES.toInt())
  entries["README.txt"]=
   "PRIVATE STYXYBOT diagnostics. Review before sharing. No screenshots collected. "+
   "Automatic upload is NOT configured. Share this ZIP only with trusted recipients."
  DiagnosticArchive.write(file,entries)
  trim(dir)
  return file
 }

 private fun trim(dir: File) {
  val reports=dir.listFiles()?.filter { it.name.startsWith("report-") &&
   it.name.endsWith(".zip") } ?: return
  DiagnosticArchive.prune(reports,MAX_REPORTS,MAX_REPORT_BYTES)
 }

  fun recent(context: Context): List<File> = try {
  directory(context).listFiles()?.filter { it.name.startsWith("report-") &&
   it.name.endsWith(".zip") }?.sortedByDescending { it.lastModified() } ?: emptyList()
 } catch (_: Exception) { emptyList() }

 fun export(context: Context, testerNote: String = "", done: (File?) -> Unit) {
  val app = context.applicationContext
  io.execute {
   val file = try { createZip(app,"manual-export",testerNote) } catch (_: Exception) { null }
   main.post { done(file) }
  }
 }
 const val UPLOAD_CONFIGURATION_STATUS =
  "Automatic upload is unavailable: a private authenticated reporting service is not configured."
}
