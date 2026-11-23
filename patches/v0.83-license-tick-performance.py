"""v0.83: avoid repeated Ed25519 and Android Keystore work on every bot tick.
Cache a validated token for at most 30 seconds; NEVER beyond its expiry.
Revocation checked during refresh still invalidates the cache immediately.
"""
from pathlib import Path
import sys
license_file,identity_file=map(Path,sys.argv[1:])
s=license_file.read_text(encoding="utf-8")
d=identity_file.read_text(encoding="utf-8")
def once(src,a,b,label):
 assert src.count(a)==1,label+" anchor count "+str(src.count(a))
 return src.replace(a,b)
s=once(s,
 ''' private val main=Handler(Looper.getMainLooper())''',
 ''' private val main=Handler(Looper.getMainLooper())
 @Volatile private var cachedUntilMs=0L''',
 'cache field')
s=once(s,
 ''' fun allowed(ctx:Context):Boolean {
  if(!enforced())return true
  if(!configured())return false
  return try{
   val cert=settings(ctx).getString("cert",null)?:return false
   validate(ctx,JSONObject(cert))
  }catch(_:Exception){false}
 }''',
 ''' fun allowed(ctx:Context):Boolean {
  if(!enforced())return true
  if(!configured())return false
  val now=System.currentTimeMillis()
  if(now in 1 until cachedUntilMs)return true
  return try{
   val cert=settings(ctx).getString("cert",null)?:return false
   val obj=JSONObject(cert)
   if(!validate(ctx,obj))return false
   val expiry=obj.getJSONObject("payload").getLong("expires_at")*1000
   cachedUntilMs=minOf(now+30000L,expiry)
   true
  }catch(_:Exception){false}
 }''',
 'cache bounded validity')
s=once(s,
 '''    settings(context).edit().putString("cert",reply.toString()).apply()
    message(callback,if(allowed(context))''',
 '''    cachedUntilMs=0
    settings(context).edit().putString("cert",reply.toString()).apply()
    message(callback,if(allowed(context))''',
 'activation resets cache')
s=once(s,
 '''    settings(context).edit().putString("cert",reply.toString()).apply()
    message(callback,"License checked and refreshed.")''',
 '''    cachedUntilMs=0
    settings(context).edit().putString("cert",reply.toString()).apply()
    message(callback,"License checked and refreshed.")''',
 'refresh resets cache')
s=once(s,
 '''    settings(context).edit().remove("cert").apply()
    message(callback,"License was rejected or revoked.")''',
 '''    cachedUntilMs=0
    settings(context).edit().remove("cert").apply()
    message(callback,"License was rejected or revoked.")''',
 'revoke clears cache')
d=once(d,
 ''' private const val ALIAS="styxy_device_key"
 fun hash():String{''',
 ''' private const val ALIAS="styxy_device_key"
 @Volatile private var cachedHash:String?=null
 fun hash():String{
  cachedHash?.let{return it}''',
 'device hash cache')
d=once(d,
 '''  return MessageDigest.getInstance("SHA-256").digest(encoded)
   .joinToString(""){"%02x".format(it.toInt() and 0xff)}''',
 '''  val digest=MessageDigest.getInstance("SHA-256").digest(encoded)
   .joinToString(""){"%02x".format(it.toInt() and 0xff)}
  cachedHash=digest
  return digest''',
 'save device hash')
license_file.write_text(s,encoding="utf-8")
identity_file.write_text(d,encoding="utf-8")
print("v0.83: signature cached 30s max; Keystore identity cached for process")
