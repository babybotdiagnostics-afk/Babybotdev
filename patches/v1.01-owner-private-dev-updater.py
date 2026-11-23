"""Owner-only private GitHub developer APK updater. No FRIEND behavior changes."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
activity=root/"app/src/main/java/com/styxy/bot/MainActivity.kt"
manifest=root/"app/src/main/AndroidManifest.xml"
a=activity.read_text()
m=manifest.read_text()
# The license box is only visible when LicenseAccess.enforced() is true.
# DEV builds intentionally bypass licensing, so a button inside licenseBox
# never appears there. Insert the owner-only updater into the VISIBLE root.
needle='  setContentView(root)'
assert a.count(needle)==1, "Main activity layout anchor changed"
dev_button='''  if(packageName=="com.styxy.bot"){
   val devUpdateButton=Button(this).apply{
    text="CHECK FOR DEV UPDATES"
    isAllCaps=false
    contentDescription="Check for private STYXYBOT developer APK updates"
    setOnClickListener{OwnerDevUpdater.show(this@MainActivity)}
   }
   BetaChrome.button(devUpdateButton,BetaChrome.Role.SECONDARY)
   val accessibilityIndex=root.indexOfChild(accessibilitySetup)
   check(accessibilityIndex>=0){"Accessibility Settings button missing"}
   root.addView(devUpdateButton,accessibilityIndex+1)
  }
'''
a=a.replace(needle,dev_button+needle,1)
assert a.count('text="CHECK FOR DEV UPDATES"')==1
receiver='''        <receiver android:name=".OwnerDevUpdateReceiver"
            android:exported="false" />'''
assert m.count('</application>')==1
m=m.replace('</application>',receiver+'\n    </application>',1)
activity.write_text(a)
manifest.write_text(m)
(root/"app/src/main/java/com/styxy/bot/OwnerDevUpdater.kt").write_text(r'''package com.styxy.bot

import android.app.Activity
import android.app.AlertDialog
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageInstaller
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.provider.Settings
import android.net.Uri
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import android.text.InputType
import android.util.Base64
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.io.File
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec
import java.security.KeyStore

/** Developer-only authenticated download, never distributed in the licensed FRIEND package UI. */
object OwnerDevUpdater {
 private const val REPO = "Bubblepep/STYXY-Bot-"
 private const val ALIAS = "styxy_owner_dev_github_token"
 private const val PREF = "styxy_owner_dev_update"
 private val ui = Handler(Looper.getMainLooper())
 private fun key(): SecretKey {
  val ks=KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
  val existing=ks.getKey(ALIAS,null) as? SecretKey
  if(existing!=null) return existing
  val g=KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES,"AndroidKeyStore")
  g.init(KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
   .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build())
  return g.generateKey()
 }
 private fun save(ctx:Context,token:String){
  val c=Cipher.getInstance("AES/GCM/NoPadding")
  c.init(Cipher.ENCRYPT_MODE,key())
  val encoded=Base64.encodeToString(c.iv+c.doFinal(token.toByteArray(Charsets.UTF_8)),Base64.NO_WRAP)
  ctx.getSharedPreferences(PREF,Context.MODE_PRIVATE).edit().putString("credential",encoded).apply()
 }
 private fun token(ctx:Context):String? {
  return try {
   val blob=Base64.decode(ctx.getSharedPreferences(PREF,Context.MODE_PRIVATE).getString("credential",null)?:return null,Base64.NO_WRAP)
   val c=Cipher.getInstance("AES/GCM/NoPadding")
   c.init(Cipher.DECRYPT_MODE,key(),GCMParameterSpec(128,blob.copyOfRange(0,12)))
   String(c.doFinal(blob.copyOfRange(12,blob.size)),Charsets.UTF_8)
  } catch (_:Exception) { null }
 }
 private fun open(url:String,auth:String,accept:String="application/vnd.github+json"):HttpURLConnection {
  val c=URL(url).openConnection() as HttpURLConnection
  c.connectTimeout=15000;c.readTimeout=30000
  c.setRequestProperty("Authorization","Bearer $auth")
  c.setRequestProperty("Accept",accept)
  c.setRequestProperty("X-GitHub-Api-Version","2022-11-28")
  c.setRequestProperty("User-Agent","STYXYBOT-Owner-Dev")
  if(c.responseCode !in 200..299) {
   val code=c.responseCode;c.disconnect()
   throw IllegalStateException("GitHub request failed (HTTP $code). Check private-repo access.")
  }
  return c
 }
 fun show(a:Activity) {
  if(a.packageName!="com.styxy.bot") return
  val saved=token(a)
  if(saved==null) { credentialDialog(a);return }
  AlertDialog.Builder(a).setTitle("Private developer updates")
   .setMessage("Check the private STYXYBOT repository for a newer owner-dev APK?")
   .setPositiveButton("Check"){_,_->check(a,saved)}
   .setNeutralButton("Change access token"){_,_->credentialDialog(a)}
   .setNegativeButton("Cancel",null).show()
 }
 private fun credentialDialog(a:Activity) {
  val field=EditText(a).apply {
   hint="Fine-grained GitHub token (read-only)"
   inputType=InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
  }
  AlertDialog.Builder(a).setTitle("Authorize private repository")
   .setMessage("Create a fine-grained GitHub token limited to Bubblepep/STYXY-Bot- with Contents: Read-only. It is encrypted on this device; never put it in source code.")
   .setView(field).setPositiveButton("Save and check"){_,_->
    val value=field.text.toString().trim()
    if(value.isNotEmpty()) { save(a,value);check(a,value) }
   }.setNegativeButton("Cancel",null).show()
 }
 private fun tell(a:Activity,msg:String) { ui.post { if(!a.isFinishing) AlertDialog.Builder(a).setMessage(msg).setPositiveButton("OK",null).show() } }
 private fun check(a:Activity,t:String) {
  Thread {
   try {
    val c=open("https://api.github.com/repos/$REPO/releases?per_page=30",t)
    val releases=c.inputStream.bufferedReader().use{JSONArray(it.readText())};c.disconnect()
    var found:JSONObject?=null
    for(i in 0 until releases.length()){
     val r=releases.getJSONObject(i)
     if(r.optString("tag_name").startsWith("owner-dev-") && !r.optBoolean("draft")) {
      val n=r.optString("tag_name").removePrefix("owner-dev-").toIntOrNull()?:continue
      if(found==null || n>(found!!.optString("tag_name").removePrefix("owner-dev-").toIntOrNull()?:0)) found=r
     }
    }
    val release=found?:throw IllegalStateException("No owner-dev release found")
    val tag=release.getString("tag_name")
    val number=tag.removePrefix("owner-dev-").toLongOrNull()?:throw IllegalStateException("Invalid release tag")
    val installed=if(Build.VERSION.SDK_INT>=28) a.packageManager.getPackageInfo(a.packageName,0).longVersionCode
      else a.packageManager.getPackageInfo(a.packageName,0).versionCode.toLong()
    if(number<=installed){tell(a,"Already up to date (installed build $installed, latest private release $number).");return@Thread}
    val assets=release.getJSONArray("assets")
    var asset:JSONObject?=null
    for(i in 0 until assets.length()) if(assets.getJSONObject(i).optString("name")=="STYXYBOT-OWNER-DEV.apk") asset=assets.getJSONObject(i)
    val id=asset?.getLong("id")?:throw IllegalStateException("Developer APK missing from release")
    ui.post {
     if(!a.isFinishing) AlertDialog.Builder(a).setTitle("Developer update $number")
      .setMessage("Download this private APK and request Android installation? Your app data will be preserved when the signing identity matches.")
      .setPositiveButton("Download"){_,_->download(a,t,id)}
      .setNegativeButton("Later",null).show()
    }
   }catch(e:Exception){tell(a,"Developer update check: ${e.message}")}
  }.start()
 }
 private fun download(a:Activity,t:String,id:Long) {
  Thread {
   var file:File?=null
   try {
    val c=open("https://api.github.com/repos/$REPO/releases/assets/$id",t,"application/octet-stream")
    val out=File(a.cacheDir,"styxy-owner-update.apk");file=out
    c.inputStream.use { input ->out.outputStream().use { output->input.copyTo(output) } };c.disconnect()
    if(out.length()<100_000) throw IllegalStateException("Downloaded file is unexpectedly small")
    val parsed=a.packageManager.getPackageArchiveInfo(out.absolutePath,0)
      ?:throw IllegalStateException("Downloaded file is not an Android APK")
    if(parsed.packageName!=a.packageName)throw IllegalStateException("Wrong APK package: ${parsed.packageName}")
    val installer=a.packageManager.packageInstaller
    val params=PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL)
    params.setAppPackageName(a.packageName)
    val sessionId=installer.createSession(params)
    installer.openSession(sessionId).use { session ->
     out.inputStream().use { input->session.openWrite("base.apk",0,out.length()).use { output->
      input.copyTo(output);session.fsync(output)
     }}
     val intent=Intent(a,OwnerDevUpdateReceiver::class.java).setAction("com.styxy.bot.DEV_INSTALL").putExtra("sessionId",sessionId)
     val flags=PendingIntent.FLAG_UPDATE_CURRENT or (if(Build.VERSION.SDK_INT>=31)PendingIntent.FLAG_MUTABLE else 0)
     val pending=PendingIntent.getBroadcast(a,sessionId,intent,flags)
     session.commit(pending.intentSender)
    }
    tell(a,"Download complete. Follow Android's installation confirmation to update STYXYBOT.")
   }catch(e:Exception){tell(a,"Developer APK download/install failed: ${e.message}")}
   finally {file?.delete()}
  }.start()
 }
}
class OwnerDevUpdateReceiver:BroadcastReceiver(){
 override fun onReceive(ctx:Context,intent:Intent){
  if(intent.action!="com.styxy.bot.DEV_INSTALL") return
  val status=intent.getIntExtra(PackageInstaller.EXTRA_STATUS,PackageInstaller.STATUS_FAILURE)
  if(status==PackageInstaller.STATUS_PENDING_USER_ACTION){
   val confirm=if(Build.VERSION.SDK_INT>=33) intent.getParcelableExtra(Intent.EXTRA_INTENT,Intent::class.java)
     else intent.getParcelableExtra<Intent>(Intent.EXTRA_INTENT)
   if(confirm!=null){confirm.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);ctx.startActivity(confirm)}
  } else if(status!=PackageInstaller.STATUS_SUCCESS) {
   Toast.makeText(ctx,"STYXYBOT update: "+intent.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE),Toast.LENGTH_LONG).show()
  }
 }
}
''')
print("Owner developer updater installed in generated source")
