package com.replyflow.wa_replyflow

import android.app.Notification
import android.app.RemoteInput
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.os.Bundle
import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification
import android.util.Log
import java.util.Collections
import java.util.concurrent.Executors
import java.util.concurrent.ScheduledExecutorService
import java.util.concurrent.TimeUnit

class ReplyFlowNotificationListener : NotificationListenerService() {

    companion object {
        private const val TAG = "ReplyFlowNLS"

        @Volatile
        var isConnected: Boolean = false
            private set

        @Volatile
        var lastEventAtMs: Long = 0L
            private set

        @Volatile
        var lastEventSummary: String = "Sin eventos aún"
            private set

        fun requestRebindSafe(context: Context) {
            runCatching {
                requestRebind(ComponentName(context, ReplyFlowNotificationListener::class.java))
            }.onFailure {
                Log.w(TAG, "requestRebind failed: ${it.message}")
            }
        }
    }

    private val worker: ScheduledExecutorService = Executors.newSingleThreadScheduledExecutor()
    private val engine = RuleEngine()

    // Caché LRU en memoria para evitar reprocesar ráfagas idénticas cuando WhatsApp actualiza la notificación
    private val recentEvents: MutableMap<String, Long> = Collections.synchronizedMap(
        object : LinkedHashMap<String, Long>(128, 0.75f, true) {
            override fun removeEldestEntry(eldest: MutableMap.MutableEntry<String, Long>?): Boolean =
                size > 250
        },
    )

    override fun onListenerConnected() {
        super.onListenerConnected()
        isConnected = true
        lastEventSummary = "Servicio conectado"
        Log.i(TAG, "ReplyFlow NotificationListener connected")
    }

    override fun onListenerDisconnected() {
        super.onListenerDisconnected()
        isConnected = false
        lastEventSummary = "Servicio desconectado"
        Log.w(TAG, "ReplyFlow NotificationListener disconnected; requesting rebind")
        requestRebindSafe(applicationContext)
    }

    override fun onDestroy() {
        isConnected = false
        worker.shutdownNow()
        super.onDestroy()
    }

    override fun onNotificationPosted(sbn: StatusBarNotification?) {
        if (sbn == null) return
        val pkg = sbn.packageName ?: return
        if (pkg !in WaPackages.ALL) return

        val parsed = runCatching { NotificationParser.parse(sbn, applicationContext) }
            .onFailure { Log.e(TAG, "Parse error: ${it.message}") }
            .getOrNull() ?: return

        val nowMs = System.currentTimeMillis()
        val msgHash = TextNormalizer.fingerprint(parsed.incoming.chatKey, parsed.incoming.text)
        val memoryKey = "$msgHash|${parsed.incoming.timestampMs}"

        val lastSeen = recentEvents[memoryKey]
        if (lastSeen != null && (nowMs - lastSeen) < 60_000L) {
            return
        }
        recentEvents[memoryKey] = nowMs

        lastEventAtMs = nowMs
        lastEventSummary = "${WaPackages.displayName(pkg)} • ${parsed.incoming.chatName}"

        worker.execute {
            processIncoming(parsed, nowMs)
        }
    }

    private fun processIncoming(parsed: ParsedNotification, nowMs: Long) {
        val db = ReplyFlowDatabase.getInstance(applicationContext)
        val settings = db.getSettings()
        val rules = db.getActiveRules()
        val filters = db.getActiveFilters()
        val schedules = db.getActiveSchedules()
        val incoming = parsed.incoming
        val session = db.getChatSession(incoming.chatKey)
        val repliesLastHour = db.countRepliesSince(incoming.chatKey, nowMs - 3_600_000L)

        val decision = engine.evaluate(
            message = incoming,
            settings = settings,
            rules = rules,
            filters = filters,
            schedules = schedules,
            session = session,
            repliesInLastHour = repliesLastHour,
            lastRuleReplyTimeProvider = { ruleId -> db.getLastRuleReplyTime(incoming.chatKey, ruleId) },
            nowMs = nowMs,
            bypassTimingGuards = false,
        )

        if (!decision.shouldReply) {
            if (decision.resetState) {
                db.clearChatState(incoming.chatKey, nowMs)
            }
            if (settings.logIgnored && decision.status != LogStatus.IGNORED_DUPLICATE) {
                db.insertLog(
                    message = incoming,
                    status = decision.status,
                    replyText = decision.reason,
                    nowMs = nowMs,
                )
            }
            return
        }

        // Ejecutar plan de respuestas (1 o varias reglas encadenadas, y 1 o varias burbujas por regla)
        var cumulativeDelayMs = 0L
        for (plan in decision.replies) {
            val baseDelay = plan.delayMs.toLong().coerceAtLeast(0L)
            cumulativeDelayMs += baseDelay

            val planBubbles = plan.bubbles
            planBubbles.forEachIndexed { bubbleIdx, bubbleText ->
                val sendAtDelay = if (bubbleIdx == 0) {
                    cumulativeDelayMs
                } else {
                    cumulativeDelayMs += settings.bubbleIntervalMs.toLong().coerceAtLeast(250L)
                    cumulativeDelayMs
                }

                val isLastBubbleOfPlan = bubbleIdx == planBubbles.lastIndex
                worker.schedule(
                    {
                        val ok = sendRemoteReply(
                            parsed.replyAction,
                            parsed.remoteInput,
                            bubbleText,
                        )
                        if (isLastBubbleOfPlan) {
                            val recordTime = System.currentTimeMillis()
                            if (ok) {
                                db.incrementRuleHit(plan.rule.id)
                                db.updateSessionAfterReply(
                                    message = incoming,
                                    messageHash = decision.messageHash,
                                    nextState = plan.nextState,
                                    stateTtlSec = plan.stateTtlSec,
                                    pauseChatSec = plan.pauseChatSec,
                                    pauseReason = if (plan.pauseChatSec > 0) "Derivado por regla: ${plan.rule.name}" else null,
                                    nowMs = recordTime,
                                )
                                db.insertLog(
                                    message = incoming,
                                    status = LogStatus.REPLIED,
                                    ruleId = plan.rule.id,
                                    ruleName = plan.rule.name,
                                    replyText = plan.renderedFullText,
                                    matchType = plan.rule.matchType,
                                    matchScore = plan.matchScore,
                                    nowMs = recordTime,
                                )
                                if (plan.notifyHuman && settings.handoffNotifications) {
                                    HandoffNotifier.showHandoffAlert(
                                        context = applicationContext,
                                        chatKey = incoming.chatKey,
                                        chatName = incoming.chatName,
                                        appName = WaPackages.displayName(incoming.packageName),
                                        incomingText = incoming.text,
                                        pausedMinutes = plan.pauseChatSec / 60,
                                    )
                                }
                            } else {
                                db.insertLog(
                                    message = incoming,
                                    status = LogStatus.ERROR_SEND_FAILED,
                                    ruleId = plan.rule.id,
                                    ruleName = plan.rule.name,
                                    replyText = "Falló PendingIntent.send() para RemoteInput",
                                    matchType = plan.rule.matchType,
                                    matchScore = plan.matchScore,
                                    nowMs = recordTime,
                                )
                            }
                        }
                    },
                    sendAtDelay,
                    TimeUnit.MILLISECONDS,
                )
            }
        }

        // Limpieza ocasional de logs antiguos (~1% de probabilidad)
        if ((nowMs % 97L) == 0L) {
            runCatching { db.pruneOldLogs(settings.logRetentionDays, nowMs) }
        }
    }

    private fun sendRemoteReply(
        action: Notification.Action,
        remoteInput: RemoteInput,
        replyText: String,
    ): Boolean {
        return try {
            val intent = Intent()
            val bundle = Bundle().apply {
                putCharSequence(remoteInput.resultKey, replyText)
            }
            RemoteInput.addResultsToIntent(arrayOf(remoteInput), intent, bundle)
            action.actionIntent.send(applicationContext, 0, intent)
            true
        } catch (e: Exception) {
            Log.e(TAG, "Error sending RemoteInput reply: ${e.message}")
            false
        }
    }
}
