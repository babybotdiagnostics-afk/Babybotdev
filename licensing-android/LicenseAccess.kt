package com.styxy.bot

import android.content.Context
import android.os.Handler
import android.os.Looper
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest

/** Activates and checks an expiring, signed license for this installation.
 * Existing unconfigured DEBUG builds stay testable; release builds fail closed.
 */
object LicenseAccess {
 private const val PREF="styxy_license"
 private val main=Handler(Looper.getMainLooper())

 fun configured():Boolean=
  LicenseConfig.SERVER_URL.startsWith("https://") &&
   LicenseConfig.PUBLIC_KEY_B64.isNotBlank()

 fun enforced():Boolean=!BuildConfig.DEBUG ||
  LicenseConfig.SERVER_URL.isNotBlank() ||
  LicenseConfig.PUBLIC_KEY_B64.isNotBlank()

 private fun hash(s:String):String=MessageDigest.getInstance("SHA-256")
  .digest(s.toByteArray(Charsets.UTF_8))
  .joinToString(""){"%02x".format(it.toInt() and 255)}

 private fun settings(ctx:Context)=
  ctx.getSharedPreferences(PREF,Context.MODE_PRIVATE)

 private fun validate(ctx:Context,envelope:JSONObject):Boolean{
  val payload=LicenseSignature.check(envelope)?:return false
  val now=System.currentTimeMillis()/1000
  val code=LicenseSecretStore.read(ctx)?:return false
  return payload.optString("product")=="STYXYBOT" &&
   payload.optString("device_hash")==DeviceIdentity.hash() &&
   payload.optString("license_id")==hash(code) &&
   payload.optLong("issued_at",Long.MAX_VALUE)<=now+300 &&
   payload.optLong("expires_at",0)>now
 }

 fun allowed(ctx:Context):Boolean {
  if(!enforced())return true
  if(!configured())return false
  return try{
   val cert=settings(ctx).getString("cert",null)?:return false
   validate(ctx,JSONObject(cert))
  }catch(_:Exception){false}
 }

 private fun post(path:String,code:String,device:String):JSONObject{
  check(configured()){"Private license service not configured."}
  val url=URL(LicenseConfig.SERVER_URL.trimEnd('/')+path)
  check(url.protocol=="https"){"HTTPS required"}
  val conn=url.openConnection() as HttpURLConnection
  conn.requestMethod="POST"
  conn.connectTimeout=8000
  conn.readTimeout=8000
  conn.setRequestProperty("Content-Type","application/json")
  conn.doOutput=true
  try{
   val data=JSONObject().put("code",code).put("device_hash",device)
   conn.outputStream.use{it.write(data.toString().toByteArray(Charsets.UTF_8))}
   val status=conn.responseCode
   if(status!=200){
    if(status==403)throw SecurityException("License rejected or revoked")
    throw IllegalStateException("License server HTTP "+status)
   }
   return JSONObject(conn.inputStream.bufferedReader().use{it.readText()})
  }finally{conn.disconnect()}
 }

 private fun message(callback:(String)->Unit,s:String){
  main.post{callback(s)}
 }

 fun activate(ctx:Context,input:String,callback:(String)->Unit){
  val context=ctx.applicationContext
  Thread{
   try{
    val code=input.trim()
    require(code.length in 20..120){"Enter your personal activation code"}
    val reply=post("/v1/activate",code,DeviceIdentity.hash())
    val payload=LicenseSignature.check(reply)?:error("Invalid server signature")
    val now=System.currentTimeMillis()/1000
    require(payload.optString("product")=="STYXYBOT")
    require(payload.optString("device_hash")==DeviceIdentity.hash())
    require(payload.optString("license_id")==hash(code))
    require(payload.optLong("expires_at",0)>now)
    LicenseSecretStore.save(context,code)
    settings(context).edit().putString("cert",reply.toString()).apply()
    message(callback,if(allowed(context))"License activated for this device."
     else "Activation could not be verified.")
   }catch(e:Exception){
    message(callback,"Activation failed: "+(e.message?:"Unknown error"))
   }
  }.start()
 }

 fun refresh(ctx:Context,callback:(String)->Unit){
  val context=ctx.applicationContext
  Thread{
   try{
    val code=LicenseSecretStore.read(context)
     ?:error("No activation code stored")
    val reply=post("/v1/refresh",code,DeviceIdentity.hash())
    require(LicenseSignature.check(reply)!=null){"Invalid server signature"}
    require(validate(context,reply)){"Returned license did not match this device"}
    settings(context).edit().putString("cert",reply.toString()).apply()
    message(callback,"License checked and refreshed.")
   }catch(e:SecurityException){
    // Explicit revocation is different from a temporary offline failure.
    settings(context).edit().remove("cert").apply()
    message(callback,"License was rejected or revoked.")
   }catch(e:Exception){
    // No automatic extension on network failure. Cached token expires normally.
    message(callback,"License refresh unavailable: "+(e.message?:"Offline"))
   }
  }.start()
 }

 /** Core stays included in legacy permanent certificates. Future modules must
  * check their actual feature ID here before starting and during automation. */
 fun hasFeature(ctx:Context,featureId:String):Boolean {
  if(!Regex("^[a-z][a-z0-9_]{0,63}$").matches(featureId))return false
  // Unlicensed development builds may test core only, never paid add-ons.
  if(!enforced())return featureId=="core"
  return try{
   val cert=settings(ctx).getString("cert",null)?:return false
   val envelope=JSONObject(cert)
   if(!validate(ctx,envelope))return false
   if(featureId=="core")return true
   val features=envelope.getJSONObject("payload").optJSONArray("features")?:return false
   (0 until features.length()).any{features.opt(it)==featureId}
  }catch(_:Exception){false}
 }

 fun status(ctx:Context):String=when{
  !enforced()->"Development test build: licensing not configured"
  !configured()->"License service configuration missing"
  allowed(ctx)->"Device license active"
  else->"Activation required or license expired"
 }
}

