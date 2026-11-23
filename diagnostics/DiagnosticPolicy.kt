package com.styxy.bot

import java.util.Locale

/** Pure, deterministic rules. Unknown origin is never reclassified as USER. */
object DiagnosticPolicy {
 enum class Severity { INFO, MINOR, WARNING, CRITICAL }
 enum class Cause { USER, APP, ENVIRONMENT, UNKNOWN }
 data class Decision(val severity: Severity, val cause: Cause, val code: String) {
  val eligibleForAutomaticUpload: Boolean
   get() = severity == Severity.CRITICAL && cause == Cause.APP
 }
 fun classify(message: String): Decision {
  val m = message.lowercase(Locale.ROOT)
  if (listOf("uncaught exception", "fatal exception", "app crash", "internal crash",
     "automation stuck", "persistent malfunction").any { m.contains(it) })
   return Decision(Severity.CRITICAL, Cause.APP, "APP_CRITICAL")
  if (listOf("user cancelled", "user canceled", "stopped by user", "manual stop",
     "automatic buying is off", "no owned 50-energy", "daily limit",
     "daily cap", "cooldown", "switched to manual controller").any { m.contains(it) })
   return Decision(Severity.MINOR, Cause.USER, "NORMAL_INTERRUPTION")
  if (m.contains("android 3") && m.contains("screenshot"))
   return Decision(Severity.WARNING, Cause.ENVIRONMENT, "SCREENSHOT_THROTTLED")
  if (m.contains("android cancelled") || m.contains("android rejected"))
   return Decision(Severity.WARNING, Cause.ENVIRONMENT, "ANDROID_GESTURE")
  if (listOf("failed", "failure", "error", "unavailable", "unreadable",
     "unknown", "unexpected", "cannot", "could not", "rejected", "retrying",
     "stopped at round", "not recognized", "keypad remained", "blocked",
     "timed out", "no confident", "not verified").any { m.contains(it) }) {
   val appCause = listOf("keypad remained", "unexpected troop",
     "internal state", "automation stuck", "loop invariant").any { m.contains(it) }
   return Decision(Severity.WARNING, if (appCause) Cause.APP else Cause.UNKNOWN,
    if (appCause) "AUTOMATION_FAILURE" else "UNEXPECTED_RESULT")
  }
  return Decision(Severity.INFO, Cause.UNKNOWN, "PROGRESS")
 }
 fun escalate(base: Decision, occurrences: Int): Decision =
  if (base.severity == Severity.WARNING && occurrences >= 3)
   base.copy(severity=Severity.CRITICAL, code="REPEATED_"+base.code)
  else base
 fun redact(input: String): String {
  var s = input.take(3000)
  s = s.replace(Regex("(?i)\\b(password|passphrase|secret|token|api[_ -]?key|authorization|activation[_ -]?code|license[_ -]?key)\\s*[:=]\\s*[^\\s,;]+"),
   "$1=[REDACTED]")
  s = s.replace(Regex("(?i)bearer\\s+[A-Za-z0-9._~+/=-]+"),"Bearer [REDACTED]")
  s = s.replace(Regex("\\b[A-Za-z0-9_-]{80,}\\b"),"[REDACTED_LONG_VALUE]")
  s = s.replace(Regex("(?i)\\b[a-z0-9._%+-]+@[a-z0-9.-]+\\.[a-z]{2,}\\b"),"[REDACTED_EMAIL]")
  s = s.replace(Regex("(?i)https?://[^\\s]+"),"[REDACTED_URL]")
  return s
 }
}
