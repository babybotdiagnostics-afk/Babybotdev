package com.styxy.bot

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageInstaller
import android.os.Build
import android.widget.Toast

/** The Android OS controls the final install approval. */
class UpdateInstallReceiver:BroadcastReceiver(){
 override fun onReceive(context:Context,intent:Intent){
  val status=intent.getIntExtra(PackageInstaller.EXTRA_STATUS,
   PackageInstaller.STATUS_FAILURE)
  if(status==PackageInstaller.STATUS_PENDING_USER_ACTION){
   @Suppress("DEPRECATION")
   val confirm=if(Build.VERSION.SDK_INT>=33)
    intent.getParcelableExtra(Intent.EXTRA_INTENT,Intent::class.java)
    else intent.getParcelableExtra(Intent.EXTRA_INTENT) as? Intent
   if(confirm!=null){
    confirm.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
    context.startActivity(confirm)
   }
   return
  }
  val message=if(status==PackageInstaller.STATUS_SUCCESS)
   "STYXYBOT update installed."
   else "STYXYBOT update failed. Android status: "+status
  Toast.makeText(context,message,Toast.LENGTH_LONG).show()
 }
}
