package com.replyflow.wa_replyflow

import android.content.ContentValues
import android.content.Context
import android.database.Cursor
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper
import kotlin.math.max

/**
 * Base de datos SQLite compartida entre Flutter (sqflite) y el servicio nativo Kotlin.
 * Ambos lados abren `replyflow.db` en modo WAL para soportar concurrencia sin bloqueos.
 */
class ReplyFlowDatabase(context: Context) :
    SQLiteOpenHelper(context.applicationContext, DB_NAME, null, DB_VERSION) {

    companion object {
        const val DB_NAME = "replyflow.db"
        const val DB_VERSION = 1

        @Volatile
        private var instance: ReplyFlowDatabase? = null

        fun getInstance(context: Context): ReplyFlowDatabase =
            instance ?: synchronized(this) {
                instance ?: ReplyFlowDatabase(context.applicationContext).also { instance = it }
            }
    }

    override fun onConfigure(db: SQLiteDatabase) {
        super.onConfigure(db)
        db.setForeignKeyConstraintsEnabled(true)
        db.enableWriteAheadLogging()
        db.rawQuery("PRAGMA busy_timeout = 5000;", null).use { it.moveToFirst() }
    }

    override fun onCreate(db: SQLiteDatabase) {
        createSchema(db)
        seedIfEmpty(db)
    }

    override fun onOpen(db: SQLiteDatabase) {
        super.onOpen(db)
        // Asegura que todas las tablas existan incluso si Flutter creó el archivo primero
        createSchema(db)
        seedIfEmpty(db)
    }

    override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) {
        createSchema(db)
    }

    private fun createSchema(db: SQLiteDatabase) {
        db.execSQL(
            """
            CREATE TABLE IF NOT EXISTS rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'General',
                pattern TEXT NOT NULL,
                match_type TEXT NOT NULL,
                fuzzy_threshold REAL NOT NULL DEFAULT 0.72,
                response_text TEXT NOT NULL,
                priority INTEGER NOT NULL DEFAULT 10,
                case_sensitive INTEGER NOT NULL DEFAULT 0,
                ignore_accents INTEGER NOT NULL DEFAULT 1,
                scope TEXT NOT NULL DEFAULT 'all',
                target_app TEXT NOT NULL DEFAULT 'all',
                schedule_mode TEXT NOT NULL DEFAULT 'always',
                required_state TEXT,
                next_state TEXT,
                state_ttl_sec INTEGER NOT NULL DEFAULT 900,
                cooldown_sec INTEGER NOT NULL DEFAULT 0,
                delay_min_ms INTEGER,
                delay_max_ms INTEGER,
                pause_chat_sec INTEGER NOT NULL DEFAULT 0,
                notify_human INTEGER NOT NULL DEFAULT 0,
                stop_processing INTEGER NOT NULL DEFAULT 1,
                is_active INTEGER NOT NULL DEFAULT 1,
                hit_count INTEGER NOT NULL DEFAULT 0,
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL
            );
            """.trimIndent(),
        )

        db.execSQL(
            """
            CREATE TABLE IF NOT EXISTS contact_filters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_pattern TEXT NOT NULL,
                match_type TEXT NOT NULL DEFAULT 'exact',
                mode TEXT NOT NULL DEFAULT 'block',
                is_group INTEGER NOT NULL DEFAULT 0,
                target_app TEXT NOT NULL DEFAULT 'all',
                note TEXT,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at INTEGER NOT NULL
            );
            """.trimIndent(),
        )

        db.execSQL(
            """
            CREATE TABLE IF NOT EXISTS schedules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                day_of_week INTEGER NOT NULL,
                start_minute INTEGER NOT NULL,
                end_minute INTEGER NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1
            );
            """.trimIndent(),
        )

        db.execSQL(
            """
            CREATE TABLE IF NOT EXISTS chat_sessions (
                chat_key TEXT PRIMARY KEY,
                package_name TEXT NOT NULL,
                chat_name TEXT NOT NULL,
                is_group INTEGER NOT NULL DEFAULT 0,
                current_state TEXT,
                state_expires_at INTEGER,
                paused_until INTEGER,
                pause_reason TEXT,
                last_bot_reply_at INTEGER,
                last_message_hash TEXT,
                last_message_at INTEGER,
                updated_at INTEGER NOT NULL
            );
            """.trimIndent(),
        )

        db.execSQL(
            """
            CREATE TABLE IF NOT EXISTS reply_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                package_name TEXT NOT NULL,
                chat_key TEXT NOT NULL,
                chat_name TEXT NOT NULL,
                sender_name TEXT NOT NULL,
                is_group INTEGER NOT NULL DEFAULT 0,
                incoming_text TEXT NOT NULL,
                rule_id INTEGER,
                rule_name TEXT,
                reply_text TEXT,
                match_type TEXT,
                match_score REAL,
                status TEXT NOT NULL,
                created_at INTEGER NOT NULL
            );
            """.trimIndent(),
        )

        db.execSQL(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """.trimIndent(),
        )

        db.execSQL("CREATE INDEX IF NOT EXISTS idx_rules_active_priority ON rules (is_active, priority DESC);")
        db.execSQL("CREATE INDEX IF NOT EXISTS idx_logs_created_at ON reply_logs (created_at DESC);")
        db.execSQL("CREATE INDEX IF NOT EXISTS idx_logs_chat_rule ON reply_logs (chat_key, rule_id, status, created_at DESC);")
        db.execSQL("CREATE INDEX IF NOT EXISTS idx_sessions_paused ON chat_sessions (paused_until);")
    }

    private fun seedIfEmpty(db: SQLiteDatabase) {
        val hasSettings = db.rawQuery("SELECT COUNT(*) FROM settings", null).use {
            if (it.moveToFirst()) it.getInt(0) > 0 else false
        }
        if (!hasSettings) {
            val defaults = mapOf(
                "bot_enabled" to "true",
                "enable_whatsapp" to "true",
                "enable_whatsapp_business" to "true",
                "reply_in_dm" to "true",
                "reply_in_groups" to "false",
                "group_trigger_prefix" to "",
                "filter_mode" to "blocklist",
                "delay_min_ms" to "1200",
                "delay_max_ms" to "2800",
                "bubble_interval_ms" to "900",
                "global_cooldown_sec" to "2",
                "max_replies_per_hour" to "25",
                "dedup_window_sec" to "45",
                "min_message_chars" to "1",
                "max_message_chars" to "1200",
                "reset_keywords" to "menu|inicio|salir|cancelar|volver",
                "self_names" to "",
                "ignore_prefixes" to "",
                "multi_bubble_delimiter" to "<<<SPLIT>>>",
                "handoff_notifications" to "true",
                "log_ignored" to "true",
                "log_retention_days" to "30",
            )
            defaults.forEach { (k, v) ->
                db.insertWithOnConflict(
                    "settings",
                    null,
                    ContentValues().apply {
                        put("key", k)
                        put("value", v)
                    },
                    SQLiteDatabase.CONFLICT_IGNORE,
                )
            }
        }

        val hasSchedules = db.rawQuery("SELECT COUNT(*) FROM schedules", null).use {
            if (it.moveToFirst()) it.getInt(0) > 0 else false
        }
        if (!hasSchedules) {
            // Lunes a Viernes 08:30 - 18:30, Sábado 09:00 - 13:00
            for (day in 1..5) {
                insertSchedule(db, day, 8 * 60 + 30, 18 * 60 + 30)
            }
            insertSchedule(db, 6, 9 * 60, 13 * 60)
        }

        val hasRules = db.rawQuery("SELECT COUNT(*) FROM rules", null).use {
            if (it.moveToFirst()) it.getInt(0) > 0 else false
        }
        if (!hasRules) {
            val now = System.currentTimeMillis()
            insertRuleSeed(
                db, now,
                name = "Saludo y Menú Principal EXPOINCO",
                category = "Menú",
                pattern = "hola|buenas|buenos dias|buenas tardes|buenas noches|menu|inicio|info",
                matchType = "contains_any",
                priority = 100,
                nextState = "main_menu",
                stateTtlSec = 900,
                cooldownSec = 20,
                responseText = "¡Hola {first_name}! Bienvenido/a a EXPOINCO 2027 (Expo Inmobiliaria y Construcción EMC El Alto).\n" +
                    "Elige una opción respondiendo con el número:\n" +
                    "1. Stands y paquetes\n" +
                    "2. Fechas del evento\n" +
                    "3. Formas de pago\n" +
                    "4. Hablar con un asesor\n---\n" +
                    "¡Qué tal {first_name}! Soy el asistente de EXPOINCO 2027.\n" +
                    "Escribe el número de tu consulta:\n" +
                    "1. Stands y paquetes\n" +
                    "2. Fechas del evento\n" +
                    "3. Formas de pago\n" +
                    "4. Asesor comercial",
            )
            insertRuleSeed(
                db, now,
                name = "Menú Opción 1: Stands y paquetes",
                category = "Menú",
                pattern = "1|precios|precio|stands|stand|paquetes|paquete|uno",
                matchType = "exact",
                priority = 95,
                requiredState = "main_menu",
                nextState = "main_menu",
                responseText = "Paquetes iniciales EXPOINCO 2027 (stands de 3×3 m, sujetos a los valores vigentes del catálogo oficial):\n" +
                    "• Básico (1 stand): 98 USD/m² (882 USD)\n" +
                    "• Oro (1 stand): 1.800 USD\n" +
                    "• Platino (2 stands): 2.850 USD\n" +
                    "• Diamante (3 stands): 3.800 USD\n" +
                    "<<<SPLIT>>>Responde 4 para hablar con tu ejecutivo comercial o *menu* para volver.",
            )
            insertRuleSeed(
                db, now,
                name = "Menú Opción 2: Fechas del evento",
                category = "Menú",
                pattern = "2|fechas|fecha|horarios|horario|cuando|dos",
                matchType = "exact",
                priority = 95,
                requiredState = "main_menu",
                nextState = "main_menu",
                responseText = "EXPOINCO El Alto 2027 se realizará el 21, 22 y 23 de abril de 2027.\n" +
                    "Horario de atención comercial: Lunes a Viernes de 08:30 a 18:30, Sábados de 09:00 a 13:00.\n\n" +
                    "Responde *menu* para ver otras opciones.",
            )
            insertRuleSeed(
                db, now,
                name = "Menú Opción 3: Formas de pago",
                category = "Menú",
                pattern = "3|pago|pagos|cuotas|contado|tres",
                matchType = "exact",
                priority = 95,
                requiredState = "main_menu",
                nextState = "main_menu",
                responseText = "Trabajamos en USD (también admitimos Bs. al tipo de cambio vigente), al contado o en 2 cuotas (cuota 1 ≥ 50 % del total).\n" +
                    "Tu ejecutivo te enviará las cuentas oficiales y el QR verificados. Responde 4 para coordinar o *menu* para volver.",
            )
            insertRuleSeed(
                db, now,
                name = "Menú Opción 4: Derivar a Asesor",
                category = "Handoff",
                pattern = "4|asesor|humano|persona|ayuda|cuatro",
                matchType = "exact",
                priority = 95,
                requiredState = "main_menu",
                nextState = StateTokens.CLEAR,
                pauseChatSec = 7200,
                notifyHuman = 1,
                responseText = "Perfecto {first_name}. Pausé las respuestas automáticas en este chat por 2 horas para que tu ejecutivo te atienda personalmente en breve.",
            )
            insertRuleSeed(
                db, now,
                name = "FAQ Precios y Paquetes (Fuzzy)",
                category = "FAQs",
                pattern = "precio|precios|costo|cuanto cuesta|cuanto vale|tarifa|paquete|stand",
                matchType = "fuzzy",
                fuzzyThreshold = 0.72,
                priority = 80,
                responseText = "Hola {first_name}, los stands de 9 m² parten desde el paquete Básico (98 USD/m²). Escribe *menu* y elige la opción 1 para ver Oro, Platino y Diamante.",
            )
            insertRuleSeed(
                db, now,
                name = "FAQ Fechas y Horarios (Fuzzy)",
                category = "FAQs",
                pattern = "fecha|fechas|cuando es|horario|horarios|hora abren|atienden|estan abiertos",
                matchType = "fuzzy",
                fuzzyThreshold = 0.72,
                priority = 80,
                responseText = "EXPOINCO El Alto 2027 es el 21, 22 y 23 de abril de 2027. Atendemos consultas de lunes a viernes de 08:30 a 18:30 y sábados de 09:00 a 13:00.",
            )
            insertRuleSeed(
                db, now,
                name = "FAQ Métodos de Pago",
                category = "FAQs",
                pattern = "pago|pagos|transferencia|qr|cuotas|contado",
                matchType = "contains_any",
                priority = 80,
                responseText = "Aceptamos pagos al contado o en 2 cuotas (mínimo 50 % en la primera). Solicita las cuentas bancarias y QR oficiales a tu ejecutivo escribiendo *asesor*.",
            )
            insertRuleSeed(
                db, now,
                name = "Derivar a Humano (Global)",
                category = "Handoff",
                pattern = "hablar con asesor|quiero un asesor|persona real|agente humano|descuento|reclamo",
                matchType = "contains_any",
                priority = 88,
                nextState = StateTokens.CLEAR,
                pauseChatSec = 7200,
                notifyHuman = 1,
                responseText = "Entendido {first_name}, ya desactivé el bot para tu chat por 2 horas. Tu ejecutivo te responde personalmente pronto.",
            )
            insertRuleSeed(
                db, now,
                name = "Fuera de Horario",
                category = "Horarios",
                pattern = ".*",
                matchType = "regex",
                priority = 65,
                scheduleMode = "after_hours",
                cooldownSec = 1800,
                responseText = "Hola {first_name}, en este momento ({time}) estamos fuera de horario laboral. Te responderemos apenas abramos (L-V 08:30-18:30, Sáb 09:00-13:00).",
            )
            insertRuleSeed(
                db, now,
                name = "Fallback General (Desactivado)",
                category = "Fallback",
                pattern = "",
                matchType = "fallback",
                priority = 1,
                cooldownSec = 600,
                isActive = 0,
                responseText = "Gracias por escribir, {first_name}. No entendí tu consulta; escribe *menu* para ver las opciones de EXPOINCO 2027.",
            )
        }
    }

    private fun insertSchedule(db: SQLiteDatabase, day: Int, startMin: Int, endMin: Int) {
        db.insert(
            "schedules",
            null,
            ContentValues().apply {
                put("day_of_week", day)
                put("start_minute", startMin)
                put("end_minute", endMin)
                put("is_active", 1)
            },
        )
    }

    private fun insertRuleSeed(
        db: SQLiteDatabase,
        now: Long,
        name: String,
        category: String,
        pattern: String,
        matchType: String,
        responseText: String,
        priority: Int,
        fuzzyThreshold: Double = 0.72,
        scheduleMode: String = "always",
        requiredState: String? = null,
        nextState: String? = null,
        stateTtlSec: Int = 900,
        cooldownSec: Int = 0,
        pauseChatSec: Int = 0,
        notifyHuman: Int = 0,
        isActive: Int = 1,
    ) {
        db.insert(
            "rules",
            null,
            ContentValues().apply {
                put("name", name)
                put("category", category)
                put("pattern", pattern)
                put("match_type", matchType)
                put("fuzzy_threshold", fuzzyThreshold)
                put("response_text", responseText)
                put("priority", priority)
                put("case_sensitive", 0)
                put("ignore_accents", 1)
                put("scope", "all")
                put("target_app", "all")
                put("schedule_mode", scheduleMode)
                if (requiredState != null) put("required_state", requiredState)
                if (nextState != null) put("next_state", nextState)
                put("state_ttl_sec", stateTtlSec)
                put("cooldown_sec", cooldownSec)
                put("pause_chat_sec", pauseChatSec)
                put("notify_human", notifyHuman)
                put("stop_processing", 1)
                put("is_active", isActive)
                put("hit_count", 0)
                put("created_at", now)
                put("updated_at", now)
            },
        )
    }

    fun getSettings(): BotSettings {
        val map = mutableMapOf<String, String>()
        readableDatabase.rawQuery("SELECT key, value FROM settings", null).use { c ->
            while (c.moveToNext()) {
                map[c.getString(0)] = c.getString(1)
            }
        }
        return BotSettings.fromMap(map)
    }

    fun getActiveRules(): List<Rule> {
        val list = mutableListOf<Rule>()
        readableDatabase.rawQuery(
            "SELECT * FROM rules WHERE is_active = 1 ORDER BY priority DESC, id ASC",
            null,
        ).use { c ->
            while (c.moveToNext()) list.add(cursorToRule(c))
        }
        return list
    }

    fun getActiveFilters(): List<ContactFilter> {
        val list = mutableListOf<ContactFilter>()
        readableDatabase.rawQuery(
            "SELECT * FROM contact_filters WHERE is_active = 1 ORDER BY id ASC",
            null,
        ).use { c ->
            while (c.moveToNext()) list.add(cursorToFilter(c))
        }
        return list
    }

    fun getActiveSchedules(): List<ScheduleWindow> {
        val list = mutableListOf<ScheduleWindow>()
        readableDatabase.rawQuery(
            "SELECT * FROM schedules WHERE is_active = 1 ORDER BY day_of_week ASC, start_minute ASC",
            null,
        ).use { c ->
            while (c.moveToNext()) {
                list.add(
                    ScheduleWindow(
                        id = c.getLong(c.getColumnIndexOrThrow("id")),
                        dayOfWeek = c.getInt(c.getColumnIndexOrThrow("day_of_week")),
                        startMinute = c.getInt(c.getColumnIndexOrThrow("start_minute")),
                        endMinute = c.getInt(c.getColumnIndexOrThrow("end_minute")),
                        isActive = c.getInt(c.getColumnIndexOrThrow("is_active")) == 1,
                    ),
                )
            }
        }
        return list
    }

    fun getChatSession(chatKey: String): ChatSession? {
        readableDatabase.rawQuery(
            "SELECT * FROM chat_sessions WHERE chat_key = ? LIMIT 1",
            arrayOf(chatKey),
        ).use { c ->
            if (!c.moveToFirst()) return null
            return ChatSession(
                chatKey = c.getString(c.getColumnIndexOrThrow("chat_key")),
                packageName = c.getString(c.getColumnIndexOrThrow("package_name")),
                chatName = c.getString(c.getColumnIndexOrThrow("chat_name")),
                isGroup = c.getInt(c.getColumnIndexOrThrow("is_group")) == 1,
                currentState = c.getNullableString("current_state"),
                stateExpiresAt = c.getNullableLong("state_expires_at"),
                pausedUntil = c.getNullableLong("paused_until"),
                pauseReason = c.getNullableString("pause_reason"),
                lastBotReplyAt = c.getNullableLong("last_bot_reply_at"),
                lastMessageHash = c.getNullableString("last_message_hash"),
                lastMessageAt = c.getNullableLong("last_message_at"),
                updatedAt = c.getLong(c.getColumnIndexOrThrow("updated_at")),
            )
        }
    }

    fun getLastRuleReplyTime(chatKey: String, ruleId: Long): Long? {
        readableDatabase.rawQuery(
            """
            SELECT created_at FROM reply_logs
            WHERE chat_key = ? AND rule_id = ? AND status = ?
            ORDER BY created_at DESC LIMIT 1
            """.trimIndent(),
            arrayOf(chatKey, ruleId.toString(), LogStatus.REPLIED),
        ).use { c ->
            return if (c.moveToFirst()) c.getLong(0) else null
        }
    }

    fun countRepliesSince(chatKey: String, sinceMs: Long): Int {
        readableDatabase.rawQuery(
            "SELECT COUNT(*) FROM reply_logs WHERE chat_key = ? AND status = ? AND created_at >= ?",
            arrayOf(chatKey, LogStatus.REPLIED, sinceMs.toString()),
        ).use { c ->
            return if (c.moveToFirst()) c.getInt(0) else 0
        }
    }

    fun updateSessionAfterReply(
        message: IncomingMessage,
        messageHash: String,
        nextState: String?,
        stateTtlSec: Int,
        pauseChatSec: Int,
        pauseReason: String?,
        nowMs: Long,
    ) {
        val existing = getChatSession(message.chatKey)
        val finalState: String?
        val finalExpiresAt: Long?

        when (nextState) {
            StateTokens.CLEAR -> {
                finalState = null
                finalExpiresAt = null
            }
            null, "" -> {
                if (existing?.stateExpiresAt != null && existing.stateExpiresAt > nowMs) {
                    finalState = existing.currentState
                    finalExpiresAt = existing.stateExpiresAt
                } else {
                    finalState = null
                    finalExpiresAt = null
                }
            }
            else -> {
                finalState = nextState
                finalExpiresAt = nowMs + max(60, stateTtlSec) * 1000L
            }
        }

        val finalPausedUntil: Long?
        val finalPauseReason: String?
        if (pauseChatSec > 0) {
            finalPausedUntil = nowMs + pauseChatSec * 1000L
            finalPauseReason = pauseReason ?: "Derivación automática"
        } else {
            finalPausedUntil = existing?.pausedUntil
            finalPauseReason = existing?.pauseReason
        }

        val values = ContentValues().apply {
            put("chat_key", message.chatKey)
            put("package_name", message.packageName)
            put("chat_name", message.chatName)
            put("is_group", if (message.isGroup) 1 else 0)
            if (finalState != null) put("current_state", finalState) else putNull("current_state")
            if (finalExpiresAt != null) put("state_expires_at", finalExpiresAt) else putNull("state_expires_at")
            if (finalPausedUntil != null) put("paused_until", finalPausedUntil) else putNull("paused_until")
            if (finalPauseReason != null) put("pause_reason", finalPauseReason) else putNull("pause_reason")
            put("last_bot_reply_at", nowMs)
            put("last_message_hash", messageHash)
            put("last_message_at", nowMs)
            put("updated_at", nowMs)
        }
        writableDatabase.insertWithOnConflict("chat_sessions", null, values, SQLiteDatabase.CONFLICT_REPLACE)
    }

    fun clearChatState(chatKey: String, nowMs: Long) {
        writableDatabase.execSQL(
            "UPDATE chat_sessions SET current_state = NULL, state_expires_at = NULL, updated_at = ? WHERE chat_key = ?",
            arrayOf<Any>(nowMs, chatKey),
        )
    }

    fun resumeChat(chatKey: String, nowMs: Long = System.currentTimeMillis()) {
        writableDatabase.execSQL(
            "UPDATE chat_sessions SET paused_until = NULL, pause_reason = NULL, updated_at = ? WHERE chat_key = ?",
            arrayOf<Any>(nowMs, chatKey),
        )
    }

    fun incrementRuleHit(ruleId: Long) {
        writableDatabase.execSQL(
            "UPDATE rules SET hit_count = hit_count + 1 WHERE id = ?",
            arrayOf<Any>(ruleId),
        )
    }

    fun insertLog(
        message: IncomingMessage,
        status: String,
        ruleId: Long? = null,
        ruleName: String? = null,
        replyText: String? = null,
        matchType: String? = null,
        matchScore: Double? = null,
        nowMs: Long = System.currentTimeMillis(),
    ) {
        writableDatabase.insert(
            "reply_logs",
            null,
            ContentValues().apply {
                put("package_name", message.packageName)
                put("chat_key", message.chatKey)
                put("chat_name", message.chatName)
                put("sender_name", message.senderName)
                put("is_group", if (message.isGroup) 1 else 0)
                put("incoming_text", message.text.take(1500))
                if (ruleId != null) put("rule_id", ruleId)
                if (ruleName != null) put("rule_name", ruleName)
                if (replyText != null) put("reply_text", replyText.take(2500))
                if (matchType != null) put("match_type", matchType)
                if (matchScore != null) put("match_score", matchScore)
                put("status", status)
                put("created_at", nowMs)
            },
        )
    }

    fun pruneOldLogs(retentionDays: Int, nowMs: Long = System.currentTimeMillis()) {
        val cutoff = nowMs - max(1, retentionDays) * 86_400_000L
        writableDatabase.delete("reply_logs", "created_at < ?", arrayOf(cutoff.toString()))
    }

    fun setSetting(key: String, value: String) {
        writableDatabase.insertWithOnConflict(
            "settings",
            null,
            ContentValues().apply {
                put("key", key)
                put("value", value)
            },
            SQLiteDatabase.CONFLICT_REPLACE,
        )
    }

    private fun cursorToRule(c: Cursor): Rule = Rule(
        id = c.getLong(c.getColumnIndexOrThrow("id")),
        name = c.getString(c.getColumnIndexOrThrow("name")),
        category = c.getString(c.getColumnIndexOrThrow("category")),
        pattern = c.getString(c.getColumnIndexOrThrow("pattern")),
        matchType = c.getString(c.getColumnIndexOrThrow("match_type")),
        fuzzyThreshold = c.getDouble(c.getColumnIndexOrThrow("fuzzy_threshold")),
        responseText = c.getString(c.getColumnIndexOrThrow("response_text")),
        priority = c.getInt(c.getColumnIndexOrThrow("priority")),
        caseSensitive = c.getInt(c.getColumnIndexOrThrow("case_sensitive")) == 1,
        ignoreAccents = c.getInt(c.getColumnIndexOrThrow("ignore_accents")) == 1,
        scope = c.getString(c.getColumnIndexOrThrow("scope")),
        targetApp = c.getString(c.getColumnIndexOrThrow("target_app")),
        scheduleMode = c.getString(c.getColumnIndexOrThrow("schedule_mode")),
        requiredState = c.getNullableString("required_state")?.takeIf { it.isNotBlank() },
        nextState = c.getNullableString("next_state")?.takeIf { it.isNotBlank() },
        stateTtlSec = c.getInt(c.getColumnIndexOrThrow("state_ttl_sec")),
        cooldownSec = c.getInt(c.getColumnIndexOrThrow("cooldown_sec")),
        delayMinMs = c.getNullableInt("delay_min_ms"),
        delayMaxMs = c.getNullableInt("delay_max_ms"),
        pauseChatSec = c.getInt(c.getColumnIndexOrThrow("pause_chat_sec")),
        notifyHuman = c.getInt(c.getColumnIndexOrThrow("notify_human")) == 1,
        stopProcessing = c.getInt(c.getColumnIndexOrThrow("stop_processing")) == 1,
        isActive = c.getInt(c.getColumnIndexOrThrow("is_active")) == 1,
        hitCount = c.getLong(c.getColumnIndexOrThrow("hit_count")),
        createdAt = c.getLong(c.getColumnIndexOrThrow("created_at")),
        updatedAt = c.getLong(c.getColumnIndexOrThrow("updated_at")),
    )

    private fun cursorToFilter(c: Cursor): ContactFilter = ContactFilter(
        id = c.getLong(c.getColumnIndexOrThrow("id")),
        chatPattern = c.getString(c.getColumnIndexOrThrow("chat_pattern")),
        matchType = c.getString(c.getColumnIndexOrThrow("match_type")),
        mode = c.getString(c.getColumnIndexOrThrow("mode")),
        isGroup = c.getInt(c.getColumnIndexOrThrow("is_group")),
        targetApp = c.getString(c.getColumnIndexOrThrow("target_app")),
        note = c.getNullableString("note"),
        isActive = c.getInt(c.getColumnIndexOrThrow("is_active")) == 1,
    )

    private fun Cursor.getNullableString(column: String): String? {
        val idx = getColumnIndexOrThrow(column)
        return if (isNull(idx)) null else getString(idx)
    }

    private fun Cursor.getNullableLong(column: String): Long? {
        val idx = getColumnIndexOrThrow(column)
        return if (isNull(idx)) null else getLong(idx)
    }

    private fun Cursor.getNullableInt(column: String): Int? {
        val idx = getColumnIndexOrThrow(column)
        return if (isNull(idx)) null else getInt(idx)
    }
}
