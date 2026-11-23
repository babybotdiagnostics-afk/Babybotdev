package com.styxy.bot

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/** Activation code remains encrypted with a non-exportable key on this phone. */
object LicenseSecretStore {
 private const val ALIAS="styxy_activation_key"
 private const val PREF="styxy_license"
 private fun key():SecretKey{
  val store=KeyStore.getInstance("AndroidKeyStore")
  store.load(null)
  val current=store.getKey(ALIAS,null) as? SecretKey
  if(current!=null)return current
  val gen=KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES,"AndroidKeyStore")
  gen.init(KeyGenParameterSpec.Builder(ALIAS,
   KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
   .setKeySize(256)
   .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
   .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
   .build())
  return gen.generateKey()
 }
 fun save(ctx:Context,code:String){
  val cipher=Cipher.getInstance("AES/GCM/NoPadding")
  cipher.init(Cipher.ENCRYPT_MODE,key())
  val iv=Base64.encodeToString(cipher.iv,Base64.NO_WRAP)
  val encrypted=Base64.encodeToString(
   cipher.doFinal(code.toByteArray(Charsets.UTF_8)),Base64.NO_WRAP)
  ctx.getSharedPreferences(PREF,Context.MODE_PRIVATE).edit()
   .putString("code",iv+":"+encrypted).apply()
 }
 fun read(ctx:Context):String?{
  try{
   val stored=ctx.getSharedPreferences(PREF,Context.MODE_PRIVATE)
    .getString("code",null)?.split(":")?:return null
   if(stored.size!=2)return null
   val cipher=Cipher.getInstance("AES/GCM/NoPadding")
   cipher.init(Cipher.DECRYPT_MODE,key(),
    GCMParameterSpec(128,Base64.decode(stored[0],Base64.DEFAULT)))
   return String(cipher.doFinal(
    Base64.decode(stored[1],Base64.DEFAULT)),Charsets.UTF_8)
  }catch(_:Exception){return null}
 }
}
