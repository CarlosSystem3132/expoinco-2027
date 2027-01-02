package com.replyflow.wa_replyflow

import android.app.Notification
import android.app.RemoteInput
import android.content.Context
import android.os.Build
import android.os.Bundle
import android.os.Parcelable
import android.service.notification.StatusBarNotification

data class ParsedNotification(
    val incoming: IncomingMessage,
    val replyAction: Notification.Action,
    val remoteInput: RemoteInput,
    /** RF-55: llegó una foto, audio o documento. El ChatBot NO lo lee; solo avisa y pide el código. */
    val esArchivo: Boolean = false,
)

object NotificationParser {

    fun parse(sbn: StatusBarNotification, context: Context): ParsedNotification? {
        val pkg = sbn.packageName ?: return null
        if (pkg !in WaPackages.ALL) return null

        val notification = sbn.notification ?: return null
        // Ignorar resúmenes agrupados ("5 mensajes de 3 chats") y notificaciones locales
        if ((notification.flags and Notification.FLAG_GROUP_SUMMARY) != 0) return null
        if ((notification.flags and Notification.FLAG_ONGOING_EVENT) != 0) return null
        if (notification.category == Notification.CATEGORY_CALL) return null
        if (notification.category == Notification.CATEGORY_PROGRESS) return null

        val replyPair = findReplyAction(notification) ?: return null
        val extras = notification.extras ?: return null

        val isGroup = extras.getBoolean(Notification.EXTRA_IS_GROUP_CONVERSATION, false) ||
            !extras.getCharSequence(Notification.EXTRA_CONVERSATION_TITLE).isNullOrBlank()

        val chatTitle = extractChatTitle(extras, isGroup) ?: return null
        if (isSummaryText(chatTitle)) return null

        val extracted = extractLatestMessage(extras, chatTitle, isGroup) ?: return null
        val messageText = extracted.first.trim()
        val senderName = extracted.second.trim().ifEmpty { chatTitle }
        val messageTimestamp = extracted.third.takeIf { it > 0L } ?: sbn.postTime

        if (messageText.isEmpty()) return null

        // Filtrar posibles mensajes propios reflejados en la notificación
        if (senderName.equals("Tú", ignoreCase = true) ||
            senderName.equals("Tu", ignoreCase = true) ||
            senderName.equals("You", ignoreCase = true)
        ) {
            return null
        }

        // RF-55: los archivos NO se leen; se reportan como evento para avisar al ejecutivo.
        val esArchivo = isNonTextPlaceholder(messageText)
        if (!esArchivo && isSystemPlaceholder(messageText)) return null

        val incoming = IncomingMessage(
            packageName = pkg,
            notificationKey = sbn.key ?: "$pkg:$chatTitle",
            chatName = chatTitle,
            senderName = senderName,
            text = messageText,
            isGroup = isGroup,
            timestampMs = messageTimestamp,
        )

        return ParsedNotification(
            incoming = incoming,
            replyAction = replyPair.first,
            remoteInput = replyPair.second,
            esArchivo = esArchivo,
        )
    }

    private fun extractChatTitle(extras: Bundle, isGroup: Boolean): String? {
        val convTitle = extras.getCharSequence(Notification.EXTRA_CONVERSATION_TITLE)?.toString()?.trim()
        if (isGroup && !convTitle.isNullOrEmpty()) return convTitle

        val title = extras.getCharSequence(Notification.EXTRA_TITLE)?.toString()?.trim()
        if (!title.isNullOrEmpty()) {
            // Algunas versiones de WhatsApp muestran "Grupo: Remitente" en EXTRA_TITLE
            return if (isGroup && !convTitle.isNullOrEmpty()) convTitle else title
        }
        return convTitle?.takeIf { it.isNotEmpty() }
    }

    /**
     * Extrae (texto, remitente, timestampMs) priorizando MessagingStyle (EXTRA_MESSAGES),
     * que en WhatsApp contiene el historial reciente de burbujas en la notificación.
     */
    private fun extractLatestMessage(
        extras: Bundle,
        chatTitle: String,
        isGroup: Boolean,
    ): Triple<String, String, Long>? {
        val messagesRaw = getParcelableArrayCompat(extras, Notification.EXTRA_MESSAGES)
        if (!messagesRaw.isNullOrEmpty()) {
            val lastBundle = messagesRaw.lastOrNull() as? Bundle
            if (lastBundle != null) {
                val text = lastBundle.getCharSequence("text")?.toString()
                val time = lastBundle.getLong("time", 0L)
                var sender = lastBundle.getCharSequence("sender")?.toString()
                if (sender.isNullOrBlank()) {
                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
                        val person = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                            lastBundle.getParcelable("sender_person", android.app.Person::class.java)
                        } else {
                            @Suppress("DEPRECATION")
                            lastBundle.getParcelable("sender_person") as? android.app.Person
                        }
                        sender = person?.name?.toString()
                        // En MessagingStyle, cuando sender y sender_person son null, suele ser un mensaje propio
                        if (sender == null && !lastBundle.containsKey("sender") && !lastBundle.containsKey("sender_person")) {
                            return null
                        }
                    }
                }
                if (!text.isNullOrBlank()) {
                    return Triple(text, sender?.trim().orEmpty().ifEmpty { chatTitle }, time)
                }
            }
        }

        // Fallback clásico: EXTRA_BIG_TEXT / EXTRA_TEXT
        val rawText = (extras.getCharSequence(Notification.EXTRA_TEXT)
            ?: extras.getCharSequence(Notification.EXTRA_BIG_TEXT))
            ?.toString()
            ?.trim()
            ?: return null

        if (isGroup && rawText.contains(": ")) {
            val idx = rawText.indexOf(": ")
            val candidateSender = rawText.substring(0, idx).trim()
            val candidateMsg = rawText.substring(idx + 2).trim()
            if (candidateSender.isNotEmpty() && candidateMsg.isNotEmpty() && candidateSender.length <= 45) {
                return Triple(candidateMsg, candidateSender, 0L)
            }
        }

        return Triple(rawText, chatTitle, 0L)
    }

    private fun findReplyAction(notification: Notification): Pair<Notification.Action, RemoteInput>? {
        val actions = mutableListOf<Notification.Action>()
        notification.actions?.let { actions.addAll(it) }
        // WhatsApp a veces expone el RemoteInput únicamente en WearableExtender
        runCatching {
            val wearableExtender = Notification.WearableExtender(notification)
            actions.addAll(wearableExtender.actions)
        }

        for (action in actions) {
            val remoteInputs = action.remoteInputs ?: continue
            for (ri in remoteInputs) {
                if (ri.allowFreeFormInput) {
                    return action to ri
                }
            }
        }
        return null
    }

    private fun getParcelableArrayCompat(extras: Bundle, key: String): Array<out Parcelable>? {
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            extras.getParcelableArray(key, Parcelable::class.java)
        } else {
            @Suppress("DEPRECATION")
            extras.getParcelableArray(key)
        }
    }

    private fun isSummaryText(title: String): Boolean {
        val lower = title.lowercase()
        return lower == "whatsapp" || lower == "whatsapp business"
    }

    /**
     * Como el usuario trabaja solo con texto plano, ignoramos avisos de multimedia/sistema.
     */
    /**
     * RF-55: distingue los avisos de multimedia (foto, audio, documento…) que el ChatBot
     * debe reportar al ejecutivo SIN leerlos, de los avisos de sistema que se descartan.
     */
    private fun isNonTextPlaceholder(text: String): Boolean {
        val lower = text.trim().lowercase()
        val archivos = setOf(
            "foto", "photo", "imagen", "image",
            "video", "vídeo",
            "audio", "mensaje de voz", "voice message",
            "sticker", "gif",
            "documento", "document",
            "ubicación", "ubicacion", "location",
            "contacto", "contact",
        )
        val cleaned = lower.replace(Regex("^[^\\p{L}\\p{N}]+"), "").trim()
        if (lower in archivos || cleaned in archivos) return true
        if (cleaned.startsWith("mensaje de voz (") || cleaned.startsWith("voice message (")) return true
        if (cleaned.startsWith("audio (") || cleaned.startsWith("video (") || cleaned.startsWith("vídeo (")) return true
        return false
    }

    /** Avisos de sistema de WhatsApp que no son mensajes del cliente y se descartan. */
    private fun isSystemPlaceholder(text: String): Boolean {
        val lower = text.trim().lowercase()
        val exactIgnored = setOf(
            "encuesta", "poll",
            "este mensaje fue eliminado", "this message was deleted",
            "eliminaste este mensaje", "you deleted this message",
            "llamada perdida", "missed voice call", "missed video call",
            "videollamada perdida",
        )
        val cleaned = lower.replace(Regex("^[^\\p{L}\\p{N}]+"), "").trim()
        if (lower in exactIgnored || cleaned in exactIgnored) return true
        if (lower.startsWith("checking for new messages") || lower.startsWith("buscando mensajes nuevos")) return true
        return false
    }
}
