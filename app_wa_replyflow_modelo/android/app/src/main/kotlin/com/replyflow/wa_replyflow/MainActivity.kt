package com.replyflow.wa_replyflow

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.os.PowerManager
import android.provider.Settings
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {

    companion object {
        private const val CHANNEL = "com.replyflow.wa_replyflow/native"
        private const val REQ_POST_NOTIFICATIONS = 1001
        private const val REQ_EXPORT_JSON = 1002
        private const val REQ_IMPORT_JSON = 1003
    }

    private var pendingExportResult: MethodChannel.Result? = null
    private var pendingExportJson: String? = null
    private var pendingImportResult: MethodChannel.Result? = null
    private var pendingNotifResult: MethodChannel.Result? = null
    private val engine = RuleEngine()

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        // Inicializar/verificar esquema SQLite WAL al arrancar
        ReplyFlowDatabase.getInstance(applicationContext).writableDatabase
        HandoffNotifier.ensureChannel(applicationContext)

        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, CHANNEL)
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "getSystemStatus" -> result.success(buildSystemStatus())

                    "openNotificationListenerSettings" -> {
                        val intent = Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS).apply {
                            flags = Intent.FLAG_ACTIVITY_NEW_TASK
                        }
                        startActivity(intent)
                        result.success(true)
                    }

                    "openAppDetailsSettings" -> {
                        val intent = Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS).apply {
                            data = Uri.fromParts("package", packageName, null)
                            flags = Intent.FLAG_ACTIVITY_NEW_TASK
                        }
                        startActivity(intent)
                        result.success(true)
                    }

                    "requestIgnoreBatteryOptimization" -> {
                        val pm = getSystemService(POWER_SERVICE) as PowerManager
                        if (pm.isIgnoringBatteryOptimizations(packageName)) {
                            result.success(true)
                        } else {
                            runCatching {
                                val intent = Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS).apply {
                                    data = Uri.parse("package:$packageName")
                                }
                                startActivity(intent)
                            }.onFailure {
                                startActivity(Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS))
                            }
                            result.success(true)
                        }
                    }

                    "requestPostNotificationsPermission" -> {
                        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                            if (checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) ==
                                PackageManager.PERMISSION_GRANTED
                            ) {
                                result.success(true)
                            } else {
                                pendingNotifResult = result
                                requestPermissions(
                                    arrayOf(Manifest.permission.POST_NOTIFICATIONS),
                                    REQ_POST_NOTIFICATIONS,
                                )
                            }
                        } else {
                            result.success(true)
                        }
                    }

                    "rebindListener" -> {
                        ReplyFlowNotificationListener.requestRebindSafe(applicationContext)
                        result.success(true)
                    }

                    "getDatabasePath" -> {
                        result.success(getDatabasePath(ReplyFlowDatabase.DB_NAME).absolutePath)
                    }

                    "simulateMessage" -> {
                        val pkg = call.argument<String>("packageName") ?: WaPackages.WHATSAPP
                        val chatName = call.argument<String>("chatName") ?: "Cliente Demo"
                        val senderName = call.argument<String>("senderName") ?: chatName
                        val text = call.argument<String>("text") ?: ""
                        val isGroup = call.argument<Boolean>("isGroup") ?: false
                        val persistState = call.argument<Boolean>("persistState") ?: true
                        val bypassTiming = call.argument<Boolean>("bypassTiming") ?: true
                        val timestampMs = call.argument<Long>("timestampMs") ?: System.currentTimeMillis()
                        result.success(
                            runSimulation(pkg, chatName, senderName, text, isGroup, persistState, bypassTiming, timestampMs),
                        )
                    }

                    "exportJsonToFile" -> {
                        val fileName = call.argument<String>("fileName") ?: "replyflow_backup.json"
                        val content = call.argument<String>("content") ?: "{}"
                        pendingExportResult = result
                        pendingExportJson = content
                        val intent = Intent(Intent.ACTION_CREATE_DOCUMENT).apply {
                            addCategory(Intent.CATEGORY_OPENABLE)
                            type = "application/json"
                            putExtra(Intent.EXTRA_TITLE, fileName)
                        }
                        @Suppress("DEPRECATION")
                        startActivityForResult(intent, REQ_EXPORT_JSON)
                    }

                    "importJsonFromFile" -> {
                        pendingImportResult = result
                        val intent = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
                            addCategory(Intent.CATEGORY_OPENABLE)
                            type = "*/*"
                            putExtra(Intent.EXTRA_MIME_TYPES, arrayOf("application/json", "text/plain"))
                        }
                        @Suppress("DEPRECATION")
                        startActivityForResult(intent, REQ_IMPORT_JSON)
                    }

                    "sendTestHandoffNotification" -> {
                        HandoffNotifier.showHandoffAlert(
                            context = applicationContext,
                            chatKey = "demo|test|false",
                            chatName = "Cliente de prueba",
                            appName = "WhatsApp",
                            incomingText = "Hola, quiero hablar con un asesor",
                            pausedMinutes = 120,
                        )
                        result.success(true)
                    }

                    else -> result.notImplemented()
                }
            }
    }

    override fun onRequestPermissionsResult(
        requestCode: Int,
        permissions: Array<out String>,
        grantResults: IntArray,
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == REQ_POST_NOTIFICATIONS) {
            val granted = grantResults.isNotEmpty() && grantResults[0] == PackageManager.PERMISSION_GRANTED
            pendingNotifResult?.success(granted)
            pendingNotifResult = null
        }
    }

    @Deprecated("Deprecated in Java")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        @Suppress("DEPRECATION")
        super.onActivityResult(requestCode, resultCode, data)

        if (requestCode == REQ_EXPORT_JSON) {
            val res = pendingExportResult
            val json = pendingExportJson
            pendingExportResult = null
            pendingExportJson = null
            if (res == null) return
            if (resultCode != Activity.RESULT_OK || data?.data == null || json == null) {
                res.success(false)
                return
            }
            val ok = runCatching {
                contentResolver.openOutputStream(data.data!!)?.use { os ->
                    os.write(json.toByteArray(Charsets.UTF_8))
                } != null
            }.getOrDefault(false)
            res.success(ok)
        } else if (requestCode == REQ_IMPORT_JSON) {
            val res = pendingImportResult
            pendingImportResult = null
            if (res == null) return
            if (resultCode != Activity.RESULT_OK || data?.data == null) {
                res.success(null)
                return
            }
            val content = runCatching {
                contentResolver.openInputStream(data.data!!)?.use { ins ->
                    ins.bufferedReader(Charsets.UTF_8).readText()
                }
            }.getOrNull()
            res.success(content)
        }
    }

    private fun buildSystemStatus(): Map<String, Any> {
        val enabledListeners = Settings.Secure.getString(
            contentResolver,
            "enabled_notification_listeners",
        ).orEmpty()
        val listenerEnabled = enabledListeners.contains(packageName)

        val pm = getSystemService(POWER_SERVICE) as PowerManager
        val ignoringBattery = pm.isIgnoringBatteryOptimizations(packageName)

        val notifPermission = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED
        } else {
            true
        }

        val waInstalled = isPackageInstalled(WaPackages.WHATSAPP)
        val waBusinessInstalled = isPackageInstalled(WaPackages.WHATSAPP_BUSINESS)

        return mapOf(
            "listenerEnabled" to listenerEnabled,
            "listenerConnected" to ReplyFlowNotificationListener.isConnected,
            "ignoringBattery" to ignoringBattery,
            "postNotificationsGranted" to notifPermission,
            "whatsappInstalled" to waInstalled,
            "whatsappBusinessInstalled" to waBusinessInstalled,
            "sdkInt" to Build.VERSION.SDK_INT,
            "manufacturer" to Build.MANUFACTURER,
            "model" to Build.MODEL,
            "lastEventAtMs" to ReplyFlowNotificationListener.lastEventAtMs,
            "lastEventSummary" to ReplyFlowNotificationListener.lastEventSummary,
        )
    }

    private fun isPackageInstalled(pkg: String): Boolean = runCatching {
        packageManager.getPackageInfo(pkg, 0)
        true
    }.getOrDefault(false)

    private fun runSimulation(
        pkg: String,
        chatName: String,
        senderName: String,
        text: String,
        isGroup: Boolean,
        persistState: Boolean,
        bypassTiming: Boolean,
        nowMs: Long,
    ): Map<String, Any?> {
        val db = ReplyFlowDatabase.getInstance(applicationContext)
        val settings = db.getSettings()
        val rules = db.getActiveRules()
        val filters = db.getActiveFilters()
        val schedules = db.getActiveSchedules()

        val incoming = IncomingMessage(
            packageName = pkg,
            notificationKey = "sim:$chatName",
            chatName = chatName,
            senderName = senderName,
            text = text,
            isGroup = isGroup,
            timestampMs = nowMs,
        )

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
            bypassTimingGuards = bypassTiming,
        )

        var newState: String? = session?.currentState
        if (persistState) {
            if (decision.shouldReply) {
                for (plan in decision.replies) {
                    db.updateSessionAfterReply(
                        message = incoming,
                        messageHash = decision.messageHash,
                        nextState = plan.nextState,
                        stateTtlSec = plan.stateTtlSec,
                        pauseChatSec = plan.pauseChatSec,
                        pauseReason = if (plan.pauseChatSec > 0) "Simulación: ${plan.rule.name}" else null,
                        nowMs = nowMs,
                    )
                }
                newState = db.getChatSession(incoming.chatKey)?.currentState
                val first = decision.replies.first()
                db.insertLog(
                    message = incoming,
                    status = LogStatus.SIMULATED,
                    ruleId = first.rule.id,
                    ruleName = first.rule.name,
                    replyText = first.renderedFullText,
                    matchType = first.rule.matchType,
                    matchScore = first.matchScore,
                    nowMs = nowMs,
                )
            } else if (decision.resetState) {
                db.clearChatState(incoming.chatKey, nowMs)
                newState = null
            }
        }

        val bubbles = decision.replies.flatMap { it.bubbles }
        val first = decision.replies.firstOrNull()
        return mapOf(
            "shouldReply" to decision.shouldReply,
            "status" to decision.status,
            "reason" to decision.reason,
            "ruleId" to first?.rule?.id,
            "ruleName" to first?.rule?.name,
            "matchType" to first?.rule?.matchType,
            "matchScore" to first?.matchScore,
            "delayMs" to (first?.delayMs ?: 0),
            "bubbles" to bubbles,
            "nextState" to newState,
            "pauseChatSec" to (first?.pauseChatSec ?: 0),
            "notifyHuman" to (first?.notifyHuman ?: false),
            "inBusinessHours" to engine.isInBusinessHours(nowMs, schedules),
        )
    }
}
