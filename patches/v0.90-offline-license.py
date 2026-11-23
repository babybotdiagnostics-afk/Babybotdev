#!/usr/bin/env python3
"""Switch release licensing to free offline signed device certificates."""
from pathlib import Path
p=Path("project/app/src/main/java/com/styxy/bot/LicenseAccess.kt")
s=p.read_text()
s=s.replace('LicenseConfig.SERVER_URL.startsWith("https://") &&\n   LicenseConfig.PUBLIC_KEY_B64.isNotBlank()', 'LicenseConfig.PUBLIC_KEY_B64.isNotBlank()')
s=s.replace('LicenseConfig.SERVER_URL.isNotBlank() ||\n  LicenseConfig.PUBLIC_KEY_B64.isNotBlank()', 'LicenseConfig.PUBLIC_KEY_B64.isNotBlank()')
s=s.replace('val code=LicenseSecretStore.read(ctx)?:return false\n  return payload.optString("product")', 'return payload.optString("product")')
s=s.replace('payload.optString("license_id")==hash(code) &&\n   ', '')
s=s.replace('payload.optLong("expires_at",0)>now', 'payload.optString("license_id").isNotBlank() &&\n   (!payload.has("expires_at") || payload.optLong("expires_at",0)>now)')
s=s.replace('val expiry=obj.getJSONObject("payload").getLong("expires_at")*1000', 'val expiry=if(obj.getJSONObject("payload").has("expires_at")) obj.getJSONObject("payload").getLong("expires_at")*1000 else Long.MAX_VALUE')
s=s.replace('   opportunisticRefresh(ctx,now)\\n', '')
s=s.replace('   opportunisticRefresh(ctx,now)\n', '')
start=s.index(' private fun post(')
end=s.index(' private fun message(',start)
s=s[:start]+s[end:]
start=s.index('    val code=input.trim()')
end=s.index('    message(callback,if(allowed(context))',start)
s=s[:start]+'''    val token=input.trim()
    require(token.length in 80..8192){"Invalid license certificate length"}
    val json=String(android.util.Base64.decode(token,
      android.util.Base64.URL_SAFE or android.util.Base64.NO_WRAP),
      Charsets.UTF_8)
    val reply=JSONObject(json)
    val payload=LicenseSignature.check(reply)
      ?:error("Invalid signed license")
    require(payload.optString("product")=="STYXYBOT"){"Wrong product"}
    require(payload.optString("device_hash")==DeviceIdentity.hash()){"License belongs to another phone"}
    require(payload.optString("license_id").isNotBlank()){"Missing license identifier"}
    require(payload.optLong("issued_at",Long.MAX_VALUE)<=System.currentTimeMillis()/1000+300)
    require(!payload.has("expires_at") || payload.optLong("expires_at",0)>System.currentTimeMillis()/1000){"License expired"}
    cachedUntilMs=0
    settings(context).edit().putString("cert",reply.toString()).apply()
'''+s[end:]
start=s.index(' fun refresh(')
end=s.index(' fun status(',start)
s=s[:start]+''' fun refresh(ctx:Context,callback:(String)->Unit){
  message(callback,if(allowed(ctx))"Offline license remains valid."
   else "A valid signed device license is required.")
 }

'''+s[end:]
s=s.replace('License service configuration missing','Offline license public key missing')
s=s.replace('Activation required or license expired','Signed device license required')
# Diagnostic-only logging for FRIEND debug APKs. Never log license contents.
# This distinguishes ADB text-entry corruption from a verifier mismatch.
assert s.count('    val token=input.trim()')==1
s=s.replace('    val token=input.trim()', '''    val token=input.trim()
    if(BuildConfig.DEBUG)android.util.Log.i("STYXYLicense",
      "input length="+token.length+" sha256="+hash(token).take(16))''',1)

signature=Path("project/app/src/main/java/com/styxy/bot/LicenseSignature.kt")
sig=signature.read_text()
old='''   return if(verifier.verifySignature(Base64.decode(
     envelope.getString("signature"),Base64.DEFAULT)))payload else null
  }catch(_:Exception){return null}'''
new='''   if(BuildConfig.DEBUG){
    val digest=java.security.MessageDigest.getInstance("SHA-256").digest(bytes)
     .joinToString(""){"%02x".format(it.toInt() and 255)}.take(16)
    android.util.Log.i("STYXYLicense","canonical payload sha256="+digest)
   }
   val valid=verifier.verifySignature(Base64.decode(
     envelope.getString("signature"),Base64.DEFAULT))
   if(!valid && BuildConfig.DEBUG)
    android.util.Log.w("STYXYLicense","Ed25519 signature mismatch")
   return if(valid)payload else null
  }catch(e:Exception){
   if(BuildConfig.DEBUG)
    android.util.Log.w("STYXYLicense","Verifier exception: "+e.javaClass.simpleName)
   return null
  }'''
assert sig.count(old)==1,"Signature verifier anchor changed"
signature.write_text(sig.replace(old,new,1))
p.write_text(s)

# Display the device fingerprint so the owner can issue an offline certificate.
a=Path("project/app/src/main/java/com/styxy/bot/MainActivity.kt")
t=a.read_text()
anchor='   licenseBox.addView(licenseStatus)'
assert t.count(anchor)==1
addition='''   val deviceId=TextView(this).apply{
    text="Device ID: "+DeviceIdentity.hash()
    textSize=11f
    setTextIsSelectable(true)
   }
   licenseBox.addView(deviceId)
'''
a.write_text(t.replace(anchor,anchor+"\n"+addition,1))

