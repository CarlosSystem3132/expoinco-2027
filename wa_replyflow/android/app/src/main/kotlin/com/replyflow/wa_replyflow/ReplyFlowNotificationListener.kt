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
import org.json.JSONObject
import java.util.Collections
import java.util.concurrent.Executors
import java.util.concurrent.ScheduledExecutorService
import java.util.concurrent.TimeUnit
import kotlin.random.Random

/**
 * Servicio que lee las notificaciones de WhatsApp/WhatsApp Business y responde.
 *
 * Pipeline por mensaje (docs/08 «Orden de respuesta», fase A3):
 * 1. Guardas (bot apagado, app, grupos, filtros, pausas, duplicados, cooldown, horario).
 * 2. Motor de flujo EXPOINCO (`ChatbotFlowEngine`): constancia, pago, guiones en vivo,
 *    cliente directo, derivación, aviso de archivos y respuesta fija.
 * 3. Reglas del ejecutivo (`RuleEngine`), como hasta ahora.
 *
 * El ChatBot responde desde el teléfono (docs/11 §2.13): aquí es donde se ejecuta.
 */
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
    private val random = Random.Default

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
        val incoming = parsed.incoming
        val msgHash = TextNormalizer.fingerprint(incoming.chatKey, incoming.text)
        var session = db.getChatSession(incoming.chatKey)
        val repliesLastHour = db.countRepliesSince(incoming.chatKey, nowMs - 3_600_000L)
        val filters = db.getActiveFilters()
        val schedules = db.getActiveSchedules()

        // ---- 1. Guardas con la lista de reglas vacía (docs/08 orden 1) ----------------
        val guard = engine.evaluate(
            message = incoming,
            settings = settings,
            rules = emptyList(),
            filters = filters,
            schedules = schedules,
            session = session,
            repliesInLastHour = repliesLastHour,
            lastRuleReplyTimeProvider = { null },
            nowMs = nowMs,
            bypassTimingGuards = false,
        )
        if (guard.resetState) {
            db.clearChatState(incoming.chatKey, nowMs)
            session = db.getChatSession(incoming.chatKey)
        }
        if (!guard.shouldReply && guard.status != LogStatus.IGNORED_NO_MATCH) {
            if (settings.logIgnored && guard.status != LogStatus.IGNORED_DUPLICATE) {
                db.insertLog(
                    message = incoming,
                    status = guard.status,
                    replyText = guard.reason,
                    nowMs = nowMs,
                )
            }
            return
        }

        // ---- 2. Motor de flujo EXPOINCO (A3) -------------------------------------------
        val flowSettings = FlowSettings(
            flowEnabled = db.getSettingValue("chatbot_flow_enabled")?.trim()?.lowercase() != "false",
            fixedFallbackEnabled = db.getSettingValue("fixed_fallback_enabled")?.trim()?.lowercase() != "false",
            fixedFallbackText = db.getSettingValue("fixed_fallback_text")?.takeIf { it.isNotBlank() }
                ?: FlowSettings.TEXTO_FIJO_POR_DEFECTO,
        )
        val flowEngine = ChatbotFlowEngine(ChatbotApiHttp(db), ChatbotDatosLocales(db))
        val flow = runCatching {
            flowEngine.evaluate(
                message = incoming,
                esArchivo = parsed.esArchivo,
                session = session,
                ajustes = flowSettings,
                nowMs = nowMs,
                dryRun = false,
            )
        }.onFailure { Log.e(TAG, "Flow engine error: ${it.message}") }
            .getOrDefault(FlowDecision.NO_APLICA)

        if (flow.handled) {
            dispatchFlow(parsed, incoming, msgHash, flow, settings, db, nowMs)
            return
        }

        // Los archivos solo los atiende el flujo; sin flujo activo no se responde (RF-55).
        if (parsed.esArchivo) return

        // ---- 3. Reglas del ejecutivo (camino clásico) ----------------------------------
        val rules = db.getActiveRules()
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
                                // Conversación de empresa registrada → cola para la API (docs/08).
                                db.buscarEmpresaLocalPorNombreOCelular(incoming.chatName)
                                    ?.let { empresa ->
                                        db.insertarConversacionPendiente(empresa.id, "entrante", incoming.text, "humano", recordTime)
                                        db.insertarConversacionPendiente(empresa.id, "saliente", plan.renderedFullText, "regla", recordTime)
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

    /** Envía las burbujas del flujo EXPOINCO y aplica sus efectos (estado, pausa, avisos, colas). */
    private fun dispatchFlow(
        parsed: ParsedNotification,
        incoming: IncomingMessage,
        msgHash: String,
        flow: FlowDecision,
        settings: BotSettings,
        db: ReplyFlowDatabase,
        nowMs: Long,
    ) {
        val bubbles = flow.bubbles
        if (bubbles.isEmpty()) {
            aplicarEfectosFlujo(parsed, incoming, flow, settings, db, nowMs, enviado = true)
            return
        }

        val minDelay = settings.delayMinMs.coerceAtLeast(0)
        val maxDelay = settings.delayMaxMs.coerceAtLeast(minDelay)
        var cumulativeDelayMs = if (maxDelay > minDelay) random.nextLong(minDelay.toLong(), maxDelay + 1L) else minDelay.toLong()

        bubbles.forEachIndexed { bubbleIdx, bubbleText ->
            val sendAtDelay = if (bubbleIdx == 0) {
                cumulativeDelayMs
            } else {
                cumulativeDelayMs += settings.bubbleIntervalMs.toLong().coerceAtLeast(250L)
                cumulativeDelayMs
            }
            val isLast = bubbleIdx == bubbles.lastIndex
            worker.schedule(
                {
                    val ok = sendRemoteReply(parsed.replyAction, parsed.remoteInput, bubbleText)
                    if (isLast) {
                        val recordTime = System.currentTimeMillis()
                        val nombreRegla = "ChatBot EXPOINCO · ${flow.intent}"
                        if (ok) {
                            db.updateSessionAfterReply(
                                message = incoming,
                                messageHash = msgHash,
                                nextState = flow.nextState,
                                stateTtlSec = flow.stateTtlSec,
                                pauseChatSec = flow.pauseChatSec,
                                pauseReason = flow.pauseReason,
                                nowMs = recordTime,
                            )
                            db.insertLog(
                                message = incoming,
                                status = LogStatus.REPLIED_FLOW,
                                ruleName = nombreRegla,
                                replyText = bubbles.joinToString("\n\n"),
                                matchType = "flow",
                                nowMs = recordTime,
                            )
                        } else {
                            db.insertLog(
                                message = incoming,
                                status = LogStatus.ERROR_SEND_FAILED,
                                ruleName = nombreRegla,
                                replyText = "Falló PendingIntent.send() para RemoteInput",
                                nowMs = recordTime,
                            )
                        }
                        aplicarEfectosFlujo(parsed, incoming, flow, settings, db, recordTime, enviado = ok)
                    }
                },
                sendAtDelay,
                TimeUnit.MILLISECONDS,
            )
        }
    }

    /** Avisos al ejecutivo, colas de la API y conversaciones de empresas registradas (docs/08). */
    private fun aplicarEfectosFlujo(
        parsed: ParsedNotification,
        incoming: IncomingMessage,
        flow: FlowDecision,
        settings: BotSettings,
        db: ReplyFlowDatabase,
        recordTime: Long,
        enviado: Boolean,
    ) {
        if (flow.pausaHorasServidor != null) {
            db.setSetting("pausa_derivacion_horas", flow.pausaHorasServidor.toString())
        }
        if (flow.derivacionPendienteMotivo != null) {
            val payload = JSONObject().put("motivo", flow.derivacionPendienteMotivo).toString()
            db.insertarAccionPendiente("derivar", payload, recordTime)
        }
        if (enviado && flow.conversacionEmpresaId != null) {
            val textoEntrante = if (parsed.esArchivo) "[archivo recibido: ${incoming.text.take(60)}]" else incoming.text
            db.insertarConversacionPendiente(flow.conversacionEmpresaId, "entrante", textoEntrante, "humano", recordTime)
            if (flow.bubbles.isNotEmpty()) {
                db.insertarConversacionPendiente(
                    flow.conversacionEmpresaId,
                    "saliente",
                    flow.bubbles.joinToString("\n\n"),
                    "regla",
                    recordTime,
                )
            }
        }
        if (flow.notifyHuman && settings.handoffNotifications) {
            HandoffNotifier.showAviso(
                context = applicationContext,
                titulo = flow.avisoTitulo ?: "ChatBot EXPOINCO requiere su atención",
                detalle = flow.avisoDetalle ?: "Revise el chat de ${incoming.chatName}.",
                chatKey = incoming.chatKey,
            )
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
