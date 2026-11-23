package com.styxy.bot

import java.io.File
import java.nio.file.Files
import java.util.zip.ZipFile
import org.junit.Assert.*
import org.junit.Test

class DiagnosticArchiveTest {
 @Test fun reportZipContainsReadableSummaryAndHistory() {
  val dir=Files.createTempDirectory("styxy-zip-test").toFile()
  try {
   val file=File(dir,"report-test.zip")
   DiagnosticArchive.write(file,linkedMapOf(
    "summary.json" to """{"report_id":"test","severity":"CRITICAL"}""",
    "recent_events.json" to """[{"error_code":"VISION_FAILURE"}]"""))
   assertTrue(file.isFile)
   ZipFile(file).use { archive ->
    assertEquals(2,archive.size())
    assertTrue(archive.getInputStream(archive.getEntry("summary.json"))
     .bufferedReader().use { it.readText() }.contains("report_id"))
    assertTrue(archive.getInputStream(archive.getEntry("recent_events.json"))
     .bufferedReader().use { it.readText() }.contains("VISION_FAILURE"))
   }
  } finally { dir.deleteRecursively() }
 }
 @Test fun unsafeEntryCannotCreatePartialReport() {
  val dir=Files.createTempDirectory("styxy-zip-reject").toFile()
  try {
   val out=File(dir,"report-bad.zip")
   try {
    DiagnosticArchive.write(out,mapOf("../private.key" to "secret"))
    fail("Unsafe entry should be rejected")
   } catch (_: IllegalArgumentException) { }
   assertFalse(out.exists())
   assertFalse(File(dir,"report-bad.zip.part").exists())
  } finally { dir.deleteRecursively() }
 }
 @Test fun retentionKeepsNewestWithinCountAndByteBudget() {
  val dir=Files.createTempDirectory("styxy-retention").toFile()
  try {
   val files=(1..4).map { i ->
    File(dir,"report-$i.zip").apply {
     writeBytes(ByteArray(10))
     setLastModified(1000L*i)
    }
   }
   val kept=DiagnosticArchive.prune(files,2,20L)
   assertEquals(2,kept.size)
   assertTrue(files[3].exists())
   assertTrue(files[2].exists())
   assertFalse(files[0].exists())
   assertFalse(files[1].exists())
  } finally { dir.deleteRecursively() }
 }
}
