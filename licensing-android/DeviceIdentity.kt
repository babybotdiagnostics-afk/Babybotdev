package com.styxy.bot

import java.security.KeyPairGenerator
import java.security.KeyStore
import java.security.MessageDigest
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties

/** Persistent, non-exportable Android Keystore identity.
 * The server sees only SHA-256 of the device public key.
 */
object DeviceIdentity {
 private const val ALIAS="styxy_device_key"
 fun hash():String{
  val store=KeyStore.getInstance("AndroidKeyStore")
  store.load(null)
  if(!store.containsAlias(ALIAS)){
   val gen=KeyPairGenerator.getInstance("RSA","AndroidKeyStore")
   val params=KeyGenParameterSpec.Builder(ALIAS,
    KeyProperties.PURPOSE_SIGN or KeyProperties.PURPOSE_VERIFY)
    .setKeySize(2048)
    .setDigests(KeyProperties.DIGEST_SHA256)
    .setSignaturePaddings(KeyProperties.SIGNATURE_PADDING_RSA_PKCS1)
    .build()
   gen.initialize(params)
   gen.generateKeyPair()
  }
  val encoded=store.getCertificate(ALIAS).publicKey.encoded
  return MessageDigest.getInstance("SHA-256").digest(encoded)
   .joinToString(""){"%02x".format(it.toInt() and 0xff)}
 }
}
