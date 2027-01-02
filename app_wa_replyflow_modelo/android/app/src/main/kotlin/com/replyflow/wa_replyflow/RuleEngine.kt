package com.replyflow.wa_replyflow

import java.util.Calendar
import kotlin.random.Random

/**
 * Motor determinista puro de evaluación de reglas.
 * No depende de Android Context para poder probarse con JUnit en milisegundos.
 */
class RuleEngine(
    private val random: Random = Random.Default,
) {

    fun evaluate(
        message: IncomingMessage,
        settings: BotSettings,
        rules: List<Rule>,
        filters: List<ContactFilter>,
        schedules: List<ScheduleWindow>,
        session: ChatSession?,
        repliesInLastHour: Int,
        lastRuleReplyTimeProvider: (Long) -> Long?,
        nowMs: Long = message.timestampMs,
        bypassTimingGuards: Boolean = false,
    ): EngineDecision {
        val msgHash = TextNormalizer.fingerprint(message.chatKey, message.text)

        if (!settings.botEnabled) {
            return EngineDecision(false, LogStatus.IGNORED_DISABLED, "Bot desactivado globalmente", messageHash = msgHash)
        }

        // 1. Verificar app permitida (WhatsApp / WA Business)
        val appAlias = WaPackages.appAlias(message.packageName)
        if (message.packageName == WaPackages.WHATSAPP && !settings.enableWhatsapp) {
            return EngineDecision(false, LogStatus.IGNORED_APP, "WhatsApp normal desactivado", messageHash = msgHash)
        }
        if (message.packageName == WaPackages.WHATSAPP_BUSINESS && !settings.enableWhatsappBusiness) {
            return EngineDecision(false, LogStatus.IGNORED_APP, "WhatsApp Business desactivado", messageHash = msgHash)
        }
        if (appAlias == "unknown") {
            return EngineDecision(false, LogStatus.IGNORED_APP, "Paquete no soportado", messageHash = msgHash)
        }

        // 2. Evitar auto-respuesta a mensajes propios (defensa adicional)
        val selfNames = settings.selfNames
            .split(',', '\n', '|')
            .map { TextNormalizer.normalize(it, caseSensitive = false, ignoreAccents = true) }
            .filter { it.isNotEmpty() }
            .toSet()
        val normalizedSender = TextNormalizer.normalize(message.senderName, caseSensitive = false, ignoreAccents = true)
        if (selfNames.isNotEmpty() && normalizedSender in selfNames) {
            return EngineDecision(false, LogStatus.IGNORED_FILTER, "Remitente configurado como propio", messageHash = msgHash)
        }

        // 3. Longitud / prefijos ignorados
        val trimmedText = message.text.trim()
        if (trimmedText.length < settings.minMessageChars || trimmedText.length > settings.maxMessageChars) {
            return EngineDecision(
                false,
                LogStatus.IGNORED_SHORT,
                "Longitud fuera de rango (${trimmedText.length})",
                messageHash = msgHash,
            )
        }
        val ignorePrefixes = TextNormalizer.splitPatterns(settings.ignorePrefixes)
        if (ignorePrefixes.any { trimmedText.startsWith(it, ignoreCase = true) }) {
            return EngineDecision(false, LogStatus.IGNORED_FILTER, "Prefijo ignorado", messageHash = msgHash)
        }

        // 4. Scope DM vs Grupo
        if (message.isGroup) {
            if (!settings.replyInGroups) {
                return EngineDecision(false, LogStatus.IGNORED_SCOPE, "Respuestas en grupos desactivadas", messageHash = msgHash)
            }
            if (settings.groupTriggerPrefix.isNotEmpty() &&
                !trimmedText.startsWith(settings.groupTriggerPrefix, ignoreCase = true)
            ) {
                return EngineDecision(
                    false,
                    LogStatus.IGNORED_SCOPE,
                    "Falta prefijo de grupo (${settings.groupTriggerPrefix})",
                    messageHash = msgHash,
                )
            }
        } else if (!settings.replyInDm) {
            return EngineDecision(false, LogStatus.IGNORED_SCOPE, "Respuestas en chats individuales desactivadas", messageHash = msgHash)
        }

        // 5. Filtros de contactos / grupos (blocklist o allowlist)
        if (!passesContactFilter(message, appAlias, filters, settings.filterMode)) {
            return EngineDecision(false, LogStatus.IGNORED_FILTER, "Bloqueado por filtro de contactos/grupos", messageHash = msgHash)
        }

        // 6. Pausa manual o automática del chat (handoff humano)
        val pausedUntil = session?.pausedUntil
        if (pausedUntil != null && (pausedUntil == -1L || pausedUntil > nowMs)) {
            return EngineDecision(
                false,
                LogStatus.IGNORED_PAUSED,
                session.pauseReason ?: "Chat en pausa",
                messageHash = msgHash,
            )
        }

        // 7. Deduplicación, cooldown global y límite por hora
        if (!bypassTimingGuards) {
            if (settings.dedupWindowSec > 0 &&
                session?.lastMessageHash == msgHash &&
                session.lastMessageAt != null &&
                (nowMs - session.lastMessageAt) < settings.dedupWindowSec * 1000L
            ) {
                return EngineDecision(false, LogStatus.IGNORED_DUPLICATE, "Mensaje duplicado en ventana", messageHash = msgHash)
            }

            if (settings.globalCooldownSec > 0 &&
                session?.lastBotReplyAt != null &&
                (nowMs - session.lastBotReplyAt) < settings.globalCooldownSec * 1000L
            ) {
                return EngineDecision(false, LogStatus.IGNORED_COOLDOWN, "Cooldown global activo", messageHash = msgHash)
            }

            if (repliesInLastHour >= settings.maxRepliesPerHour) {
                return EngineDecision(
                    false,
                    LogStatus.IGNORED_RATE_LIMIT,
                    "Límite horario alcanzado (${settings.maxRepliesPerHour}/h)",
                    messageHash = msgHash,
                )
            }
        }

        // 8. Estado activo del menú (con expiración automática TTL)
        var activeState: String? = null
        if (session?.currentState != null && session.stateExpiresAt != null && session.stateExpiresAt > nowMs) {
            activeState = session.currentState
        }

        val normalizedForReset = TextNormalizer.normalize(trimmedText, caseSensitive = false, ignoreAccents = true)
        val resetKeywords = TextNormalizer.splitPatterns(settings.resetKeywords)
            .map { TextNormalizer.normalize(it, caseSensitive = false, ignoreAccents = true) }
        val shouldResetState = activeState != null && normalizedForReset in resetKeywords
        if (shouldResetState) {
            activeState = null
        }

        // 9. Horario laboral actual
        val inBusinessHours = isInBusinessHours(nowMs, schedules)

        // 10. Evaluación ordenada por prioridad (con soporte para chaining y fallback)
        val sortedRules = rules
            .filter { it.isActive }
            .sortedWith(compareByDescending<Rule> { it.priority }.thenBy { it.id })

        val normalRules = sortedRules.filter { it.matchType != "fallback" }
        val fallbackRules = sortedRules.filter { it.matchType == "fallback" }

        val planned = mutableListOf<PlannedReply>()
        var hitScheduleSkip = false
        var hitCooldownSkip = false

        val workingText = if (message.isGroup && settings.groupTriggerPrefix.isNotEmpty() &&
            trimmedText.startsWith(settings.groupTriggerPrefix, ignoreCase = true)
        ) {
            trimmedText.removePrefix(settings.groupTriggerPrefix).trim()
        } else {
            trimmedText
        }

        for (rule in normalRules) {
            if (!matchesScopeAndApp(rule, message, appAlias)) continue
            if (!matchesState(rule, activeState)) continue

            val match = evaluateRulePattern(rule, workingText) ?: continue

            if (!matchesSchedule(rule, inBusinessHours)) {
                hitScheduleSkip = true
                continue
            }

            if (!bypassTimingGuards && rule.cooldownSec > 0) {
                val lastSent = lastRuleReplyTimeProvider(rule.id)
                if (lastSent != null && (nowMs - lastSent) < rule.cooldownSec * 1000L) {
                    hitCooldownSkip = true
                    continue
                }
            }

            val plan = buildPlannedReply(rule, match.score, match.captureGroups, message, settings, nowMs)
            if (plan != null) {
                planned.add(plan)
                if (rule.stopProcessing) break
            }
        }

        // Fallback solo si ninguna regla normal coincidió (y no fue bloqueado por cooldown)
        if (planned.isEmpty() && !hitCooldownSkip) {
            for (rule in fallbackRules) {
                if (!matchesScopeAndApp(rule, message, appAlias)) continue
                if (!matchesState(rule, activeState)) continue
                if (!matchesSchedule(rule, inBusinessHours)) {
                    hitScheduleSkip = true
                    continue
                }
                if (!bypassTimingGuards && rule.cooldownSec > 0) {
                    val lastSent = lastRuleReplyTimeProvider(rule.id)
                    if (lastSent != null && (nowMs - lastSent) < rule.cooldownSec * 1000L) {
                        hitCooldownSkip = true
                        continue
                    }
                }
                val plan = buildPlannedReply(rule, 0.0, emptyList(), message, settings, nowMs)
                if (plan != null) {
                    planned.add(plan)
                    break
                }
            }
        }

        if (planned.isEmpty()) {
            val status = when {
                hitCooldownSkip -> LogStatus.IGNORED_COOLDOWN
                hitScheduleSkip -> LogStatus.IGNORED_SCHEDULE
                else -> LogStatus.IGNORED_NO_MATCH
            }
            val reason = when (status) {
                LogStatus.IGNORED_COOLDOWN -> "Regla coincidente en cooldown"
                LogStatus.IGNORED_SCHEDULE -> "Regla coincidente fuera de su horario"
                else -> "Sin regla coincidente"
            }
            return EngineDecision(false, status, reason, messageHash = msgHash, resetState = shouldResetState)
        }

        return EngineDecision(
            shouldReply = true,
            status = LogStatus.REPLIED,
            reason = "Coincidencia: ${planned.first().rule.name}",
            replies = planned,
            primaryRule = planned.first().rule,
            messageHash = msgHash,
            resetState = shouldResetState,
        )
    }

    fun isInBusinessHours(nowMs: Long, schedules: List<ScheduleWindow>): Boolean {
        val active = schedules.filter { it.isActive }
        if (active.isEmpty()) return true
        val cal = Calendar.getInstance().apply { timeInMillis = nowMs }
        val dayOfWeek = when (cal.get(Calendar.DAY_OF_WEEK)) {
            Calendar.MONDAY -> 1
            Calendar.TUESDAY -> 2
            Calendar.WEDNESDAY -> 3
            Calendar.THURSDAY -> 4
            Calendar.FRIDAY -> 5
            Calendar.SATURDAY -> 6
            Calendar.SUNDAY -> 7
            else -> 1
        }
        val minuteOfDay = cal.get(Calendar.HOUR_OF_DAY) * 60 + cal.get(Calendar.MINUTE)
        return active.any {
            it.dayOfWeek == dayOfWeek && minuteOfDay >= it.startMinute && minuteOfDay < it.endMinute
        }
    }

    private fun passesContactFilter(
        message: IncomingMessage,
        appAlias: String,
        filters: List<ContactFilter>,
        filterMode: String,
    ): Boolean {
        val relevant = filters.filter { f ->
            f.isActive &&
                (f.targetApp == "all" || f.targetApp == appAlias) &&
                (f.isGroup == 0 || (f.isGroup == 1 && message.isGroup) || (f.isGroup == 2 && !message.isGroup))
        }

        if (filterMode == "allowlist") {
            val allowFilters = relevant.filter { it.mode == "allow" }
            val blockFilters = relevant.filter { it.mode == "block" }
            if (blockFilters.any { filterMatches(it, message.chatName) }) return false
            return allowFilters.any { filterMatches(it, message.chatName) }
        }

        // Default: blocklist
        val blockFilters = relevant.filter { it.mode == "block" }
        return blockFilters.none { filterMatches(it, message.chatName) }
    }

    private fun filterMatches(filter: ContactFilter, chatName: String): Boolean {
        val normChat = TextNormalizer.normalize(chatName, caseSensitive = false, ignoreAccents = true)
        val normPat = TextNormalizer.normalize(filter.chatPattern, caseSensitive = false, ignoreAccents = true)
        return when (filter.matchType) {
            "exact" -> normChat == normPat
            "contains" -> normPat.isNotEmpty() && normChat.contains(normPat)
            "regex" -> runCatching {
                Regex(filter.chatPattern, setOf(RegexOption.IGNORE_CASE)).containsMatchIn(chatName)
            }.getOrDefault(false)
            else -> false
        }
    }

    private fun matchesScopeAndApp(rule: Rule, message: IncomingMessage, appAlias: String): Boolean {
        if (rule.targetApp != "all" && rule.targetApp != appAlias) return false
        return when (rule.scope) {
            "dm" -> !message.isGroup
            "group" -> message.isGroup
            else -> true
        }
    }

    private fun matchesState(rule: Rule, activeState: String?): Boolean {
        val req = rule.requiredState?.trim().orEmpty()
        if (req.isEmpty()) return true // regla global
        return activeState != null && activeState.equals(req, ignoreCase = true)
    }

    private fun matchesSchedule(rule: Rule, inBusinessHours: Boolean): Boolean =
        when (rule.scheduleMode) {
            "business_hours" -> inBusinessHours
            "after_hours" -> !inBusinessHours
            else -> true
        }

    fun evaluateRulePattern(rule: Rule, rawText: String): MatchResult? {
        val candidates = TextNormalizer.splitPatterns(rule.pattern)
        if (rule.matchType != "regex" && candidates.isEmpty()) return null

        val normMsg = TextNormalizer.normalize(
            rawText,
            caseSensitive = rule.caseSensitive,
            ignoreAccents = rule.ignoreAccents,
            stripPunctuation = true,
        )

        return when (rule.matchType) {
            "exact" -> {
                val hit = candidates.any {
                    TextNormalizer.normalize(it, rule.caseSensitive, rule.ignoreAccents, true) == normMsg
                }
                if (hit) MatchResult(rule, 1.0) else null
            }

            "contains_any" -> {
                val hit = candidates.any {
                    val np = TextNormalizer.normalize(it, rule.caseSensitive, rule.ignoreAccents, true)
                    np.isNotEmpty() && (TextNormalizer.containsWholePhrase(normMsg, np) || normMsg.contains(np))
                }
                if (hit) MatchResult(rule, 1.0) else null
            }

            "contains_all" -> {
                val allMatch = candidates.all {
                    val np = TextNormalizer.normalize(it, rule.caseSensitive, rule.ignoreAccents, true)
                    np.isNotEmpty() && normMsg.contains(np)
                }
                if (allMatch) MatchResult(rule, 1.0) else null
            }

            "starts_with" -> {
                val hit = candidates.any {
                    val np = TextNormalizer.normalize(it, rule.caseSensitive, rule.ignoreAccents, true)
                    np.isNotEmpty() && normMsg.startsWith(np)
                }
                if (hit) MatchResult(rule, 1.0) else null
            }

            "regex" -> {
                val options = if (rule.caseSensitive) emptySet() else setOf(RegexOption.IGNORE_CASE)
                val target = if (rule.ignoreAccents) {
                    TextNormalizer.normalize(rawText, rule.caseSensitive, true, stripPunctuation = false)
                } else {
                    rawText
                }
                runCatching {
                    val match = Regex(rule.pattern, options).find(target)
                    if (match != null) {
                        MatchResult(rule, 1.0, match.groupValues.drop(1))
                    } else {
                        null
                    }
                }.getOrNull()
            }

            "fuzzy" -> {
                var bestScore = 0.0
                for (cand in candidates) {
                    val nc = TextNormalizer.normalize(cand, rule.caseSensitive, rule.ignoreAccents, true)
                    val score = TextNormalizer.fuzzySimilarity(normMsg, nc)
                    if (score > bestScore) bestScore = score
                }
                if (bestScore >= rule.fuzzyThreshold) MatchResult(rule, bestScore) else null
            }

            else -> null
        }
    }

    private fun buildPlannedReply(
        rule: Rule,
        score: Double,
        captureGroups: List<String>,
        message: IncomingMessage,
        settings: BotSettings,
        nowMs: Long,
    ): PlannedReply? {
        val chosenVariant = TextNormalizer.pickVariant(rule.responseText, random)
        if (chosenVariant.isBlank()) return null

        val rendered = TextNormalizer.renderTemplate(chosenVariant, message, captureGroups, nowMs)
        val bubbles = TextNormalizer.splitBubbles(rendered, settings.multiBubbleDelimiter)
        if (bubbles.isEmpty()) return null

        val minDelay = (rule.delayMinMs ?: settings.delayMinMs).coerceAtLeast(0)
        val maxDelay = (rule.delayMaxMs ?: settings.delayMaxMs).coerceAtLeast(minDelay)
        val chosenDelay = if (maxDelay > minDelay) random.nextInt(minDelay, maxDelay + 1) else minDelay

        return PlannedReply(
            rule = rule,
            bubbles = bubbles,
            renderedFullText = bubbles.joinToString("\n\n"),
            matchScore = score,
            delayMs = chosenDelay,
            nextState = rule.nextState,
            stateTtlSec = rule.stateTtlSec,
            pauseChatSec = rule.pauseChatSec,
            notifyHuman = rule.notifyHuman,
        )
    }
}
