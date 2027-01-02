package com.replyflow.wa_replyflow

import android.app.NotificationManager
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent

class QuickActionReceiver : BroadcastReceiver() {
    companion object {
        const val ACTION_RESUME_CHAT = "com.replyflow.wa_replyflow.ACTION_RESUME_CHAT"
        const val EXTRA_CHAT_KEY = "chat_key"
        const val EXTRA_NOTIFICATION_ID = "notification_id"
    }

    override fun onReceive(context: Context, intent: Intent?) {
        if (intent?.action != ACTION_RESUME_CHAT) return
        val chatKey = intent.getStringExtra(EXTRA_CHAT_KEY) ?: return
        val notifId = intent.getIntExtra(EXTRA_NOTIFICATION_ID, -1)

        ReplyFlowDatabase.getInstance(context).resumeChat(chatKey)

        if (notifId != -1) {
            val manager = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
            manager.cancel(notifId)
        }
    }
}
