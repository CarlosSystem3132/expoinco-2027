package com.replyflow.wa_replyflow

import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.os.Build

object HandoffNotifier {

    const val CHANNEL_ID = "replyflow_handoff"
    private const val CHANNEL_NAME = "Derivación a asesor humano"

    fun ensureChannel(context: Context) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val manager = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
            if (manager.getNotificationChannel(CHANNEL_ID) == null) {
                val channel = NotificationChannel(
                    CHANNEL_ID,
                    CHANNEL_NAME,
                    NotificationManager.IMPORTANCE_HIGH,
                ).apply {
                    description = "Alertas locales cuando un contacto solicita atención humana."
                }
                manager.createNotificationChannel(channel)
            }
        }
    }

    fun showHandoffAlert(
        context: Context,
        chatKey: String,
        chatName: String,
        appName: String,
        incomingText: String,
        pausedMinutes: Int,
    ) {
        ensureChannel(context)
        val manager = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        val notificationId = (chatKey.hashCode() and 0x7FFFFFFF) % 100000 + 2000

        val openAppIntent = Intent(context, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP
        }
        val openPending = PendingIntent.getActivity(
            context,
            notificationId,
            openAppIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )

        val resumeIntent = Intent(context, QuickActionReceiver::class.java).apply {
            action = QuickActionReceiver.ACTION_RESUME_CHAT
            putExtra(QuickActionReceiver.EXTRA_CHAT_KEY, chatKey)
            putExtra(QuickActionReceiver.EXTRA_NOTIFICATION_ID, notificationId)
        }
        val resumePending = PendingIntent.getBroadcast(
            context,
            notificationId + 1,
            resumeIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )

        val pauseLabel = if (pausedMinutes > 0) "Bot pausado $pausedMinutes min." else "Revisar chat."
        val body = "$chatName ($appName) escribió: \"${incomingText.take(120)}\"\n$pauseLabel"

        val notification = android.app.Notification.Builder(context, CHANNEL_ID)
            .setSmallIcon(android.R.drawable.ic_dialog_email)
            .setContentTitle("Atención humana solicitada")
            .setContentText("$chatName ($appName) requiere respuesta")
            .setStyle(android.app.Notification.BigTextStyle().bigText(body))
            .setContentIntent(openPending)
            .setAutoCancel(true)
            .addAction(
                android.app.Notification.Action.Builder(
                    null,
                    "Reanudar bot",
                    resumePending,
                ).build(),
            )
            .build()

        runCatching {
            manager.notify(notificationId, notification)
        }
    }

    /** Aviso genérico del ChatBot EXPOINCO (archivo recibido, sin respuesta, derivación…). */
    fun showAviso(
        context: Context,
        titulo: String,
        detalle: String,
        chatKey: String,
    ) {
        ensureChannel(context)
        val manager = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        val notificationId = (chatKey.hashCode() and 0x7FFFFFFF) % 100000 + 4000

        val openAppIntent = Intent(context, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP
        }
        val openPending = PendingIntent.getActivity(
            context,
            notificationId,
            openAppIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )

        val notification = android.app.Notification.Builder(context, CHANNEL_ID)
            .setSmallIcon(android.R.drawable.ic_dialog_info)
            .setContentTitle(titulo)
            .setContentText(detalle.take(120))
            .setStyle(android.app.Notification.BigTextStyle().bigText(detalle))
            .setContentIntent(openPending)
            .setAutoCancel(true)
            .build()

        runCatching {
            manager.notify(notificationId, notification)
        }
    }
}
