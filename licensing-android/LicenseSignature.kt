package com.styxy.bot

import android.util.Base64
import org.json.JSONObject
import org.json.JSONArray
import org.bouncycastle.crypto.params.Ed25519PublicKeyParameters
import org.bouncycastle.crypto.signers.Ed25519Signer

/** Verify flat JSON license objects against the public key in this APK. */
object LicenseSignature {
 fun check(envelope:JSONObject):JSONObject?{
  try{
   if(android.os.Build.VERSION.SDK_INT<33)return null
   val raw=Base64.decode(LicenseConfig.PUBLIC_KEY_B64,Base64.DEFAULT)
   if(raw.size!=32)return null
   val payload=envelope.getJSONObject("payload")
   // Server licenses may include a signed array of purchased feature IDs.
   // Match Python json.dumps(sort_keys=True, separators=(",",":")).
   fun canonical(value:Any):String=when(value){
    is String->JSONObject.quote(value)
    is Number->value.toString()
    is Boolean->value.toString()
    is JSONArray->(0 until value.length()).joinToString(",",prefix="[",postfix="]"){
     index->canonical(value.get(index))
    }
    else->throw IllegalArgumentException("Unsupported signed JSON value")
   }
   val fields=payload.keys().asSequence().toList().sorted()
   val bytes=("{"+fields.joinToString(","){name->
    JSONObject.quote(name)+":"+canonical(payload.get(name))
   }+"}").toByteArray(Charsets.UTF_8)
   // Android JCA providers can reject externally supplied Ed25519 public keys.
   // Use a bundled verifier, with the same trusted 32-byte public key.
   val verifier=Ed25519Signer()
   verifier.init(false,Ed25519PublicKeyParameters(raw,0))
   verifier.update(bytes,0,bytes.size)
   return if(verifier.verifySignature(Base64.decode(
     envelope.getString("signature"),Base64.DEFAULT)))payload else null
  }catch(_:Exception){return null}
 }
}
