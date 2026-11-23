package com.styxy.bot

import java.io.File
import java.util.zip.ZipEntry
import java.util.zip.ZipOutputStream

/** JVM-testable, atomic ZIP exports and bounded report retention. */
object DiagnosticArchive {
 fun write(output: File, entries: Map<String,String>): File {
  require(output.name.endsWith(".zip")) { "ZIP suffix required" }
  require(entries.isNotEmpty()) { "Cannot export an empty report" }
  output.parentFile?.mkdirs()
  val temporary=File(output.parentFile,output.name+".part")
  try {
   ZipOutputStream(temporary.outputStream()).use { zip ->
    for ((name,body) in entries) {
     require(Regex("[a-zA-Z0-9_.-]{1,60}").matches(name)) { "Unsafe ZIP entry" }
     require(body.toByteArray(Charsets.UTF_8).size <= 1024*1024) {
      "Diagnostic entry exceeds 1 MB"
     }
     zip.putNextEntry(ZipEntry(name))
     zip.write(body.toByteArray(Charsets.UTF_8))
     zip.closeEntry()
    }
   }
   if (!temporary.renameTo(output)) {
    temporary.copyTo(output,overwrite=true)
    temporary.delete()
   }
   return output
  } catch(e: Exception) {
   temporary.delete()
   output.delete()
   throw e
  }
 }
 fun prune(reports: List<File>, countLimit: Int, totalBytesLimit: Long): List<File> {
  require(countLimit>=1 && totalBytesLimit>0)
  var bytes=0L
  val kept=ArrayList<File>()
  for (file in reports.sortedByDescending { it.lastModified() }) {
   val size=file.length()
   if (kept.size>=countLimit || bytes+size>totalBytesLimit) {
    file.delete()
   } else {
    kept.add(file)
    bytes+=size
   }
  }
  return kept
 }
}
