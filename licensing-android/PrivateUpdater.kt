package com.styxy.bot

import android.app.Activity
import android.app.PendingIntent
import android.content.Intent
import android.content.pm.PackageInfo
import android.content.pm.PackageInstaller
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.provider.Settings
import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest

/** Discover public GitHub releases, verify APK hash AND Android signer,
 * then hand the APK to Android's PackageInstaller for USER confirmation.
 */
object PrivateUpdater {
 data class Release(val version:Long,val url:String,val digest:String)
 private val main=Handler(Looper.getMainLooper())
 private fun result(done:(String,Release?)->Unit,message:String,release:Release?=null){
  main.post{done(message,release)}
 }
 private fun getJson(address:String):JSONObject?{
  val url=URL(address)
  require(url.protocol=="https"){"HTTPS required"}
  val connection=url.openConnection() as HttpURLConnection
  connection.connectTimeout=10000
  connection.readTimeout=10000
  connection.instanceFollowRedirects=false
  connection.setRequestProperty("Accept","application/vnd.github+json")
  connection.setRequestProperty("User-Agent","STYXYBOT-Updater")
  try{
   if(connection.responseCode==404)return null
   require(connection.responseCode==200){"Update service HTTP "+connection.responseCode}
   return JSONObject(connection.inputStream.bufferedReader().use{it.readText()})
  }finally{connection.disconnect()}
 }
 fun check(activity:Activity,done:(String,Release?)->Unit){
  Thread{
   try{
    val info=getJson("https://api.github.com/repos/Bubblepep/STYXYBOT-Updates/releases/latest")
    if(info==null){
     result(done,"No public update has been published yet.")
     return@Thread
    }
    require(!info.optBoolean("draft") && !info.optBoolean("prerelease")){"Release is not ready"}
    val assets=info.getJSONArray("assets")
    val pattern=Regex("^STYXYBOT-"+Regex.escape(activity.packageName)+"-v([0-9]+)\\.apk$")
    var selected:JSONObject?=null
    var version=0L
    for(i in 0 until assets.length()){
     val asset=assets.getJSONObject(i)
     val match=pattern.matchEntire(asset.getString("name"))?:continue
     val candidate=match.groupValues[1].toLongOrNull()?:continue
     if(candidate>version){version=candidate;selected=asset}
    }
    val asset=selected
    if(asset==null){
     result(done,"No update is published for this STYXYBOT edition.")
     return@Thread
    }
    val url=asset.getString("browser_download_url")
    val digest=asset.optString("digest").removePrefix("sha256:")
    require(url.startsWith("https://github.com/Bubblepep/STYXYBOT-Updates/releases/download/")){"Unexpected APK source"}
    require(Regex("^[0-9a-f]{64}$").matches(digest)){"Release APK checksum missing or invalid"}
    val installed=if(Build.VERSION.SDK_INT>=28){
     activity.packageManager.getPackageInfo(activity.packageName,0).longVersionCode
    }else{
     @Suppress("DEPRECATION")
     activity.packageManager.getPackageInfo(activity.packageName,0).versionCode.toLong()
    }
    if(version<=installed)result(done,"STYXYBOT is already current.")
    else result(done,"New STYXYBOT update available.",Release(version,url,digest))
   }catch(e:Exception){result(done,"Update check failed: "+(e.message?:"Unknown"))}
  }.start()
 }

 private fun openDownload(address:String):HttpURLConnection{
  var url=URL(address)
  repeat(6){
   require(url.protocol=="https" && url.host in setOf("github.com","release-assets.githubusercontent.com","objects.githubusercontent.com")){"Unexpected download redirect"}
   val c=url.openConnection() as HttpURLConnection
   c.connectTimeout=15000
   c.readTimeout=30000
   c.instanceFollowRedirects=false
   c.setRequestProperty("User-Agent","STYXYBOT-Updater")
   val code=c.responseCode
   if(code==200)return c
   val location=c.getHeaderField("Location")
   c.disconnect()
   require(code in setOf(301,302,303,307,308) && location!=null){"APK download HTTP "+code}
   url=URL(url,location)
  }
  error("Too many APK redirects")
 }

 private fun signerMatches(activity:Activity,apk:File):Boolean{
  if(Build.VERSION.SDK_INT<28)return false
  val pm=activity.packageManager
  val flags=PackageManager.GET_SIGNING_CERTIFICATES
  val installed=pm.getPackageInfo(activity.packageName,flags)
  val incoming=pm.getPackageArchiveInfo(apk.absolutePath,flags)?:return false
  if(incoming.packageName!=activity.packageName)return false
  val existing=installed.signingInfo?.apkContentsSigners?:return false
  val proposed=incoming.signingInfo?.apkContentsSigners?:return false
  if(existing.size!=1||proposed.size!=1)return false
  return existing[0].toByteArray().contentEquals(proposed[0].toByteArray())
 }

 fun install(activity:Activity,release:Release,done:(String,Release?)->Unit){
  if(Build.VERSION.SDK_INT>=26 &&
     !activity.packageManager.canRequestPackageInstalls()){
   val intent=Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
    Uri.parse("package:"+activity.packageName))
   activity.startActivity(intent)
   result(done,"Allow STYXYBOT to install private updates, then retry.")
   return
  }
  Thread{
   var apk:File?=null
   try{
    val c=openDownload(release.url)
    val downloaded=File(activity.cacheDir,"styxy-verified-update.apk")
    apk=downloaded
    val digest=MessageDigest.getInstance("SHA-256")
    var total=0L
    try{
     require(c.responseCode==200){"APK download failed"}
     c.inputStream.use{input->
      downloaded.outputStream().use{output->
       val buffer=ByteArray(32768)
       while(true){
        val size=input.read(buffer)
        if(size<0)break
        total+=size
        require(total<=120L*1024L*1024L){"APK exceeds 120 MB safety limit"}
        digest.update(buffer,0,size)
        output.write(buffer,0,size)
       }
      }
     }
    }finally{c.disconnect()}
    val received=digest.digest().joinToString(""){"%02x".format(it.toInt() and 255)}
    require(total>0 && received==release.digest){"APK checksum did not match release"}
    require(signerMatches(activity,downloaded)){"APK signing certificate differs from installed STYXYBOT"}
    val incoming=activity.packageManager.getPackageArchiveInfo(downloaded.absolutePath,0)
     ?:error("Cannot read downloaded APK")
    val incomingVersion=if(Build.VERSION.SDK_INT>=28)incoming.longVersionCode else {
     @Suppress("DEPRECATION")
     incoming.versionCode.toLong()
    }
    require(incomingVersion==release.version){"APK version does not match release"}
    val installedInfo=activity.packageManager.getPackageInfo(activity.packageName,0)
    val currentVersion=if(Build.VERSION.SDK_INT>=28)installedInfo.longVersionCode else {
     @Suppress("DEPRECATION")
     installedInfo.versionCode.toLong()
    }
    require(incomingVersion>currentVersion){"Update is no longer newer than installed app"}
    val installer=activity.packageManager.packageInstaller
    val params=PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL)
    params.setAppPackageName(activity.packageName)
    val sessionId=installer.createSession(params)
    installer.openSession(sessionId).use{session->
     session.openWrite("base.apk",0,downloaded.length()).use{stream->
      downloaded.inputStream().use{it.copyTo(stream)}
      session.fsync(stream)
     }
     val intent=Intent(activity,UpdateInstallReceiver::class.java)
      .setAction("com.styxy.bot.PRIVATE_UPDATE_RESULT")
     val pending=PendingIntent.getBroadcast(activity,sessionId,intent,
      PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_MUTABLE)
     session.commit(pending.intentSender)
    }
    result(done,"Verified update submitted to Android installer. Approve system prompt.")
   }catch(e:Exception){
    result(done,"Update installation stopped: "+(e.message?:"Unknown"))
   }finally{apk?.delete()}
  }.start()
 }
}
