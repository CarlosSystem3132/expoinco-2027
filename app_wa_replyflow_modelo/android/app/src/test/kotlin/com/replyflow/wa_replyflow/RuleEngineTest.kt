package com.replyflow.wa_replyflow

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.util.Calendar
import kotlin.random.Random

class RuleEngineTest {

    private val engine = RuleEngine(Random(42))

    private fun baseRule(
        id: Long = 1L,
        name: String = "Regla",
        pattern: String = "hola",
        matchType: String = "exact",
        responseText: String = "Respuesta",
        priority: Int = 10,
        fuzzyThreshold: Double = 0.72,
        scope: String = "all",
        targetApp: String = "all",
        scheduleMode: String = "always",
        requiredState: String? = null,
        nextState: String? = null,
        cooldownSec: Int = 0,
        pauseChatSec: Int = 0,
        notifyHuman: Boolean = false,
        stopProcessing: Boolean = true,
    ) = Rule(
        id = id,
        name = name,
        category = "Test",
        pattern = pattern,
        matchType = matchType,
        fuzzyThreshold = fuzzyThreshold,
        responseText = responseText,
        priority = priority,
        caseSensitive = false,
        ignoreAccents = true,
        scope = scope,
        targetApp = targetApp,
        scheduleMode = scheduleMode,
        requiredState = requiredState,
        nextState = nextState,
        stateTtlSec = 900,
        cooldownSec = cooldownSec,
        delayMinMs = 0,
        delayMaxMs = 0,
        pauseChatSec = pauseChatSec,
        notifyHuman = notifyHuman,
        stopProcessing = stopProcessing,
        isActive = true,
        hitCount = 0,
        createdAt = 0L,
        updatedAt = 0L,
    )

    private fun msg(
        text: String,
        chatName: String = "Juan Pérez",
        senderName: String = "Juan Pérez",
        pkg: String = WaPackages.WHATSAPP,
        isGroup: Boolean = false,
        ts: Long = mondayAt(10, 0),
    ) = IncomingMessage(pkg, "key:$chatName", chatName, senderName, text, isGroup, ts)

    private fun mondayAt(hour: Int, minute: Int): Long = Calendar.getInstance().apply {
        set(Calendar.YEAR, 2026)
        set(Calendar.MONTH, Calendar.DECEMBER)
        set(Calendar.DAY_OF_MONTH, 21) // Monday
        set(Calendar.HOUR_OF_DAY, hour)
        set(Calendar.MINUTE, minute)
        set(Calendar.SECOND, 0)
        set(Calendar.MILLISECOND, 0)
    }.timeInMillis

    @Test
    fun `fuzzy matching tolerates common spanish typos`() {
        val rules = listOf(
            baseRule(
                id = 1,
                name = "FAQ Precios",
                pattern = "precio|precios|costo",
                matchType = "fuzzy",
                fuzzyThreshold = 0.72,
                responseText = "El precio es \$150",
            ),
        )
        val decision = engine.evaluate(
            message = msg("Hola, cual es el preiso por favor?"),
            settings = BotSettings(),
            rules = rules,
            filters = emptyList(),
            schedules = emptyList(),
            session = null,
            repliesInLastHour = 0,
            lastRuleReplyTimeProvider = { null },
        )
        assertTrue(decision.shouldReply)
        assertEquals("FAQ Precios", decision.primaryRule?.name)
        assertTrue(decision.replies.first().matchScore >= 0.72)
    }

    @Test
    fun `stateful menu transitions and handoff pause`() {
        val menuRules = listOf(
            baseRule(
                id = 1,
                name = "Menu",
                pattern = "hola|menu",
                matchType = "contains_any",
                priority = 100,
                nextState = "main_menu",
                responseText = "1. Precios\n4. Asesor",
            ),
            baseRule(
                id = 2,
                name = "Opción 1",
                pattern = "1",
                matchType = "exact",
                priority = 95,
                requiredState = "main_menu",
                nextState = "main_menu",
                responseText = "Plan Básico: \$150",
            ),
            baseRule(
                id = 3,
                name = "Opción 4",
                pattern = "4",
                matchType = "exact",
                priority = 95,
                requiredState = "main_menu",
                nextState = StateTokens.CLEAR,
                pauseChatSec = 7200,
                notifyHuman = true,
                responseText = "Derivado a asesor",
            ),
        )

        // Sin estado previo, "1" no debe disparar la opción 1
        val noState = engine.evaluate(
            message = msg("1"),
            settings = BotSettings(),
            rules = menuRules,
            filters = emptyList(),
            schedules = emptyList(),
            session = null,
            repliesInLastHour = 0,
            lastRuleReplyTimeProvider = { null },
        )
        assertFalse(noState.shouldReply)

        // Con estado active = main_menu, "1" sí dispara
        val now = mondayAt(10, 0)
        val activeSession = ChatSession(
            chatKey = msg("1").chatKey,
            packageName = WaPackages.WHATSAPP,
            chatName = "Juan Pérez",
            isGroup = false,
            currentState = "main_menu",
            stateExpiresAt = now + 600_000L,
            pausedUntil = null,
            pauseReason = null,
            lastBotReplyAt = null,
            lastMessageHash = null,
            lastMessageAt = null,
            updatedAt = now,
        )
        val opt1 = engine.evaluate(
            message = msg("1", ts = now),
            settings = BotSettings(),
            rules = menuRules,
            filters = emptyList(),
            schedules = emptyList(),
            session = activeSession,
            repliesInLastHour = 0,
            lastRuleReplyTimeProvider = { null },
        )
        assertTrue(opt1.shouldReply)
        assertEquals("Opción 1", opt1.primaryRule?.name)

        // Opción 4 debe activar pausa y limpiar estado
        val opt4 = engine.evaluate(
            message = msg("4", ts = now),
            settings = BotSettings(),
            rules = menuRules,
            filters = emptyList(),
            schedules = emptyList(),
            session = activeSession,
            repliesInLastHour = 0,
            lastRuleReplyTimeProvider = { null },
        )
        assertTrue(opt4.shouldReply)
        assertEquals(StateTokens.CLEAR, opt4.replies.first().nextState)
        assertEquals(7200, opt4.replies.first().pauseChatSec)
        assertTrue(opt4.replies.first().notifyHuman)
    }

    @Test
    fun `regex captures and template variables render correctly`() {
        val rules = listOf(
            baseRule(
                id = 1,
                name = "Pedido",
                pattern = "pedido\\s+#?(\\d{3,8})",
                matchType = "regex",
                responseText = "Hola {first_name}, consultando pedido #$1 en {app}",
            ),
        )
        val decision = engine.evaluate(
            message = msg("Quiero ver mi pedido #4589", pkg = WaPackages.WHATSAPP_BUSINESS),
            settings = BotSettings(),
            rules = rules,
            filters = emptyList(),
            schedules = emptyList(),
            session = null,
            repliesInLastHour = 0,
            lastRuleReplyTimeProvider = { null },
        )
        assertTrue(decision.shouldReply)
        assertEquals(
            "Hola Juan, consultando pedido #4589 en WhatsApp Business",
            decision.replies.first().renderedFullText,
        )
    }

    @Test
    fun `blocklist and allowlist filters work as expected`() {
        val rules = listOf(baseRule(pattern = "hola", matchType = "contains_any"))
        val blockFilter = ContactFilter(1, "Mamá", "exact", "block", 0, "all", null, true)
        val blocked = engine.evaluate(
            message = msg("hola", chatName = "Mama"),
            settings = BotSettings(filterMode = "blocklist"),
            rules = rules,
            filters = listOf(blockFilter),
            schedules = emptyList(),
            session = null,
            repliesInLastHour = 0,
            lastRuleReplyTimeProvider = { null },
        )
        assertFalse(blocked.shouldReply)
        assertEquals(LogStatus.IGNORED_FILTER, blocked.status)

        val allowFilter = ContactFilter(2, "VIP", "contains", "allow", 0, "all", null, true)
        val deniedAllow = engine.evaluate(
            message = msg("hola", chatName = "Cliente normal"),
            settings = BotSettings(filterMode = "allowlist"),
            rules = rules,
            filters = listOf(allowFilter),
            schedules = emptyList(),
            session = null,
            repliesInLastHour = 0,
            lastRuleReplyTimeProvider = { null },
        )
        assertFalse(deniedAllow.shouldReply)

        val permittedAllow = engine.evaluate(
            message = msg("hola", chatName = "Cliente VIP 1"),
            settings = BotSettings(filterMode = "allowlist"),
            rules = rules,
            filters = listOf(allowFilter),
            schedules = emptyList(),
            session = null,
            repliesInLastHour = 0,
            lastRuleReplyTimeProvider = { null },
        )
        assertTrue(permittedAllow.shouldReply)
    }

    @Test
    fun `schedule mode routes business hours vs after hours`() {
        val schedule = listOf(ScheduleWindow(1, dayOfWeek = 1, startMinute = 9 * 60, endMinute = 18 * 60, isActive = true))
        val rules = listOf(
            baseRule(id = 1, name = "En horario", pattern = "hola", matchType = "contains_any", scheduleMode = "business_hours", priority = 50),
            baseRule(id = 2, name = "Fuera de horario", pattern = ".*", matchType = "regex", scheduleMode = "after_hours", priority = 40),
        )
        val inside = engine.evaluate(
            message = msg("hola", ts = mondayAt(11, 30)),
            settings = BotSettings(),
            rules = rules,
            filters = emptyList(),
            schedules = schedule,
            session = null,
            repliesInLastHour = 0,
            lastRuleReplyTimeProvider = { null },
        )
        assertEquals("En horario", inside.primaryRule?.name)

        val outside = engine.evaluate(
            message = msg("hola", ts = mondayAt(21, 0)),
            settings = BotSettings(),
            rules = rules,
            filters = emptyList(),
            schedules = schedule,
            session = null,
            repliesInLastHour = 0,
            lastRuleReplyTimeProvider = { null },
        )
        assertEquals("Fuera de horario", outside.primaryRule?.name)
    }

    @Test
    fun `anti loop rate limit and duplicate detection work`() {
        val now = mondayAt(10, 0)
        val incoming = msg("hola", ts = now)
        val rules = listOf(baseRule(pattern = "hola", matchType = "contains_any"))
        val hash = TextNormalizer.fingerprint(incoming.chatKey, incoming.text)

        val dupSession = ChatSession(
            chatKey = incoming.chatKey,
            packageName = incoming.packageName,
            chatName = incoming.chatName,
            isGroup = false,
            currentState = null,
            stateExpiresAt = null,
            pausedUntil = null,
            pauseReason = null,
            lastBotReplyAt = now - 5_000L,
            lastMessageHash = hash,
            lastMessageAt = now - 5_000L,
            updatedAt = now - 5_000L,
        )
        val dup = engine.evaluate(
            message = incoming,
            settings = BotSettings(dedupWindowSec = 45),
            rules = rules,
            filters = emptyList(),
            schedules = emptyList(),
            session = dupSession,
            repliesInLastHour = 1,
            lastRuleReplyTimeProvider = { null },
        )
        assertFalse(dup.shouldReply)
        assertEquals(LogStatus.IGNORED_DUPLICATE, dup.status)

        val rateLimited = engine.evaluate(
            message = msg("hola amigo", ts = now),
            settings = BotSettings(maxRepliesPerHour = 10, dedupWindowSec = 0, globalCooldownSec = 0),
            rules = rules,
            filters = emptyList(),
            schedules = emptyList(),
            session = null,
            repliesInLastHour = 10,
            lastRuleReplyTimeProvider = { null },
        )
        assertFalse(rateLimited.shouldReply)
        assertEquals(LogStatus.IGNORED_RATE_LIMIT, rateLimited.status)
    }

    @Test
    fun `multi bubble splitting and chaining work`() {
        val rules = listOf(
            baseRule(
                id = 1,
                name = "Primero",
                pattern = "info",
                matchType = "exact",
                priority = 50,
                stopProcessing = false,
                responseText = "Burbuja 1<<<SPLIT>>>Burbuja 2",
            ),
            baseRule(
                id = 2,
                name = "Segundo",
                pattern = "info",
                matchType = "exact",
                priority = 40,
                stopProcessing = true,
                responseText = "Burbuja 3",
            ),
        )
        val decision = engine.evaluate(
            message = msg("info"),
            settings = BotSettings(),
            rules = rules,
            filters = emptyList(),
            schedules = emptyList(),
            session = null,
            repliesInLastHour = 0,
            lastRuleReplyTimeProvider = { null },
        )
        assertTrue(decision.shouldReply)
        assertEquals(2, decision.replies.size)
        assertEquals(listOf("Burbuja 1", "Burbuja 2"), decision.replies[0].bubbles)
        assertNotNull(decision.replies[1].bubbles.firstOrNull())
    }
}
