package com.styxy.bot

import org.junit.Assert.*
import org.junit.Test

class DiagnosticPolicyTest {
 @Test fun unknownIsNeverUserFault() {
  val unknown = DiagnosticPolicy.classify("Unexpected recognition failure")
  assertEquals(DiagnosticPolicy.Cause.UNKNOWN, unknown.cause)
  assertEquals(DiagnosticPolicy.Severity.WARNING, unknown.severity)
 }
 @Test fun normalInterruptionsStayLocal() {
  val user = DiagnosticPolicy.classify("Stopped by user")
  assertEquals(DiagnosticPolicy.Severity.MINOR, user.severity)
  assertFalse(user.eligibleForAutomaticUpload)
 }
 @Test fun escalatingPersistentFailures() {
  val warning = DiagnosticPolicy.Decision(
   DiagnosticPolicy.Severity.WARNING, DiagnosticPolicy.Cause.APP, "VISION_STUCK")
  val raised = DiagnosticPolicy.escalate(warning,3)
  assertEquals(DiagnosticPolicy.Severity.CRITICAL, raised.severity)
  assertTrue(raised.eligibleForAutomaticUpload)
  assertEquals(DiagnosticPolicy.Severity.WARNING,
   DiagnosticPolicy.escalate(warning,2).severity)
 }
 @Test fun environmentFailureNotAutoUploaded() {
  val result = DiagnosticPolicy.escalate(
   DiagnosticPolicy.classify("Screenshot unavailable Android 3"),4)
  assertEquals(DiagnosticPolicy.Cause.ENVIRONMENT,result.cause)
  assertFalse(result.eligibleForAutomaticUpload)
 }
 @Test fun crashIsCriticalAndAttributedToApp() {
  val failure = DiagnosticPolicy.classify("Uncaught exception in automation thread")
  assertEquals(DiagnosticPolicy.Severity.CRITICAL, failure.severity)
  assertTrue(failure.eligibleForAutomaticUpload)
 }
 @Test fun secretsAreRemoved() {
  val input = "token=abcdef password:unwise activation_code=abc123 " +
   "authorization:abc123 contact foo@example.com URL https://example.com/?id=private"
  val clean=DiagnosticPolicy.redact(input)
  for(secret in listOf("abcdef","unwise","abc123","foo@example.com",
    "https://example.com")) assertFalse(clean.contains(secret))
 }
 @Test fun reportTextIsBounded() {
  assertTrue(DiagnosticPolicy.redact("x".repeat(10000)).length <= 3000)
 }
}
