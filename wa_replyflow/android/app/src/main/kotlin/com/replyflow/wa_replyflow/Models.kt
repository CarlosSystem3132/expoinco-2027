package com.replyflow.wa_replyflow

object WaPackages {
    const val WHATSAPP = "com.whatsapp"
    const val WHATSAPP_BUSINESS = "com.whatsapp.w4b"

    val ALL = setOf(WHATSAPP, WHATSAPP_BUSINESS)

    fun appAlias(packageName: String): String = when (packageName) {
        WHATSAPP -> "whatsapp"
        WHATSAPP_BUSINESS -> "whatsapp_business"
        else -> "unknown"
    }

    fun displayName(packageName: String): String = when (packageName) {
        WHATSAPP -> "WhatsApp"
        WHATSAPP_BUSINESS -> "WhatsApp Business"
        else -> "WhatsApp"
    }
}

object StateTokens {
    const val CLEAR = "__CLEAR__"
}

object LogStatus {
    const val REPLIED = "replied"
    const val REPLIED_FLOW = "replied_flow"
    const val SIMULATED = "simulated"
    const val FLOW_AVISO = "flow_aviso"
    const val IGNORED_DISABLED = "ignored_disabled"
    const val IGNORED_APP = "ignored_app"
    const val IGNORED_SCOPE = "ignored_scope"
    const val IGNORED_FILTER = "ignored_filter"
    const val IGNORED_PAUSED = "ignored_paused"
    const val IGNORED_DUPLICATE = "ignored_duplicate"
    const val IGNORED_COOLDOWN = "ignored_cooldown"
    const val IGNORED_RATE_LIMIT = "ignored_rate_limit"
    const val IGNORED_SHORT = "ignored_short"
    const val IGNORED_SCHEDULE = "ignored_schedule"
    const val IGNORED_NO_MATCH = "ignored_no_match"
    const val ERROR_NO_REPLY_ACTION = "error_no_reply_action"
    const val ERROR_SEND_FAILED = "error_send_failed"
}

data class Rule(
    val id: Long,
    val name: String,
    val category: String,
    val pattern: String,
    val matchType: String, // exact, contains_any, contains_all, starts_with, regex, fuzzy, fallback
    val fuzzyThreshold: Double,
    val responseText: String,
    val priority: Int,
    val caseSensitive: Boolean,
    val ignoreAccents: Boolean,
    val scope: String, // all, dm, group
    val targetApp: String, // all, whatsapp, whatsapp_business
    val scheduleMode: String, // always, business_hours, after_hours
    val requiredState: String?,
    val nextState: String?,
    val stateTtlSec: Int,
    val cooldownSec: Int,
    val delayMinMs: Int?,
    val delayMaxMs: Int?,
    val pauseChatSec: Int,
    val notifyHuman: Boolean,
    val stopProcessing: Boolean,
    val isActive: Boolean,
    val hitCount: Long,
    val createdAt: Long,
    val updatedAt: Long,
)

data class ContactFilter(
    val id: Long,
    val chatPattern: String,
    val matchType: String, // exact, contains, regex
    val mode: String, // allow, block
    val isGroup: Int, // 0 = any, 1 = group only, 2 = dm only
    val targetApp: String, // all, whatsapp, whatsapp_business
    val note: String?,
    val isActive: Boolean,
)

data class ScheduleWindow(
    val id: Long,
    val dayOfWeek: Int, // 1 = Monday .. 7 = Sunday
    val startMinute: Int, // 0..1439
    val endMinute: Int, // 0..1440
    val isActive: Boolean,
)

data class ChatSession(
    val chatKey: String,
    val packageName: String,
    val chatName: String,
    val isGroup: Boolean,
    val currentState: String?,
    val stateExpiresAt: Long?,
    val pausedUntil: Long?, // null = active, -1 = indefinite, >0 = epoch ms
    val pauseReason: String?,
    val lastBotReplyAt: Long?,
    val lastMessageHash: String?,
    val lastMessageAt: Long?,
    val updatedAt: Long,
)

data class BotSettings(
    val botEnabled: Boolean = true,
    val enableWhatsapp: Boolean = true,
    val enableWhatsappBusiness: Boolean = true,
    val replyInDm: Boolean = true,
    val replyInGroups: Boolean = false,
    val groupTriggerPrefix: String = "",
    val filterMode: String = "blocklist", // blocklist, allowlist
    val delayMinMs: Int = 1200,
    val delayMaxMs: Int = 2800,
    val bubbleIntervalMs: Int = 900,
    val globalCooldownSec: Int = 2,
    val maxRepliesPerHour: Int = 25,
    val dedupWindowSec: Int = 45,
    val minMessageChars: Int = 1,
    val maxMessageChars: Int = 1200,
    val resetKeywords: String = "menu|inicio|salir|cancelar|volver",
    val selfNames: String = "",
    val ignorePrefixes: String = "",
    val multiBubbleDelimiter: String = "<<<SPLIT>>>",
    val handoffNotifications: Boolean = true,
    val logIgnored: Boolean = true,
    val logRetentionDays: Int = 30,
) {
    companion object {
        fun fromMap(map: Map<String, String>): BotSettings {
            fun bool(key: String, default: Boolean): Boolean =
                when (map[key]?.trim()?.lowercase()) {
                    "true", "1", "yes", "si" -> true
                    "false", "0", "no" -> false
                    else -> default
                }

            fun int(key: String, default: Int, min: Int = 0, max: Int = Int.MAX_VALUE): Int =
                (map[key]?.trim()?.toIntOrNull() ?: default).coerceIn(min, max)

            val delayMin = int("delay_min_ms", 1200, 0, 30000)
            val delayMax = int("delay_max_ms", 2800, delayMin, 45000)

            return BotSettings(
                botEnabled = bool("bot_enabled", true),
                enableWhatsapp = bool("enable_whatsapp", true),
                enableWhatsappBusiness = bool("enable_whatsapp_business", true),
                replyInDm = bool("reply_in_dm", true),
                replyInGroups = bool("reply_in_groups", false),
                groupTriggerPrefix = map["group_trigger_prefix"]?.trim() ?: "",
                filterMode = if (map["filter_mode"] == "allowlist") "allowlist" else "blocklist",
                delayMinMs = delayMin,
                delayMaxMs = delayMax,
                bubbleIntervalMs = int("bubble_interval_ms", 900, 200, 10000),
                globalCooldownSec = int("global_cooldown_sec", 2, 0, 86400),
                maxRepliesPerHour = int("max_replies_per_hour", 25, 1, 500),
                dedupWindowSec = int("dedup_window_sec", 45, 0, 3600),
                minMessageChars = int("min_message_chars", 1, 1, 500),
                maxMessageChars = int("max_message_chars", 1200, 50, 8000),
                resetKeywords = map["reset_keywords"] ?: "menu|inicio|salir|cancelar|volver",
                selfNames = map["self_names"] ?: "",
                ignorePrefixes = map["ignore_prefixes"] ?: "",
                multiBubbleDelimiter = map["multi_bubble_delimiter"]?.takeIf { it.isNotEmpty() }
                    ?: "<<<SPLIT>>>",
                handoffNotifications = bool("handoff_notifications", true),
                logIgnored = bool("log_ignored", true),
                logRetentionDays = int("log_retention_days", 30, 1, 365),
            )
        }
    }
}

data class IncomingMessage(
    val packageName: String,
    val notificationKey: String,
    val chatName: String,
    val senderName: String,
    val text: String,
    val isGroup: Boolean,
    val timestampMs: Long,
) {
    val chatKey: String
        get() = "$packageName|${TextNormalizer.normalize(chatName, caseSensitive = false, ignoreAccents = true)}|$isGroup"
}

data class MatchResult(
    val rule: Rule,
    val score: Double,
    val captureGroups: List<String> = emptyList(),
)

data class PlannedReply(
    val rule: Rule,
    val bubbles: List<String>,
    val renderedFullText: String,
    val matchScore: Double,
    val delayMs: Int,
    val nextState: String?,
    val stateTtlSec: Int,
    val pauseChatSec: Int,
    val notifyHuman: Boolean,
)

data class EngineDecision(
    val shouldReply: Boolean,
    val status: String,
    val reason: String,
    val replies: List<PlannedReply> = emptyList(),
    val primaryRule: Rule? = null,
    val messageHash: String = "",
    val resetState: Boolean = false,
)
