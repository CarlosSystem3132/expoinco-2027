class RuleItem {
  final int? id;
  final String name;
  final String category;
  final String pattern;
  final String matchType; // exact, contains_any, contains_all, starts_with, regex, fuzzy, fallback
  final double fuzzyThreshold;
  final String responseText;
  final int priority;
  final bool caseSensitive;
  final bool ignoreAccents;
  final String scope; // all, dm, group
  final String targetApp; // all, whatsapp, whatsapp_business
  final String scheduleMode; // always, business_hours, after_hours
  final String? requiredState;
  final String? nextState;
  final int stateTtlSec;
  final int cooldownSec;
  final int? delayMinMs;
  final int? delayMaxMs;
  final int pauseChatSec;
  final bool notifyHuman;
  final bool stopProcessing;
  final bool isActive;
  final int hitCount;
  final int createdAt;
  final int updatedAt;

  const RuleItem({
    this.id,
    required this.name,
    this.category = 'General',
    required this.pattern,
    this.matchType = 'contains_any',
    this.fuzzyThreshold = 0.72,
    required this.responseText,
    this.priority = 10,
    this.caseSensitive = false,
    this.ignoreAccents = true,
    this.scope = 'all',
    this.targetApp = 'all',
    this.scheduleMode = 'always',
    this.requiredState,
    this.nextState,
    this.stateTtlSec = 900,
    this.cooldownSec = 0,
    this.delayMinMs,
    this.delayMaxMs,
    this.pauseChatSec = 0,
    this.notifyHuman = false,
    this.stopProcessing = true,
    this.isActive = true,
    this.hitCount = 0,
    required this.createdAt,
    required this.updatedAt,
  });

  static const String clearStateToken = '__CLEAR__';

  Map<String, Object?> toMap({bool includeId = true}) {
    final map = <String, Object?>{
      'name': name,
      'category': category,
      'pattern': pattern,
      'match_type': matchType,
      'fuzzy_threshold': fuzzyThreshold,
      'response_text': responseText,
      'priority': priority,
      'case_sensitive': caseSensitive ? 1 : 0,
      'ignore_accents': ignoreAccents ? 1 : 0,
      'scope': scope,
      'target_app': targetApp,
      'schedule_mode': scheduleMode,
      'required_state': (requiredState?.trim().isEmpty ?? true) ? null : requiredState!.trim(),
      'next_state': (nextState?.trim().isEmpty ?? true) ? null : nextState!.trim(),
      'state_ttl_sec': stateTtlSec,
      'cooldown_sec': cooldownSec,
      'delay_min_ms': delayMinMs,
      'delay_max_ms': delayMaxMs,
      'pause_chat_sec': pauseChatSec,
      'notify_human': notifyHuman ? 1 : 0,
      'stop_processing': stopProcessing ? 1 : 0,
      'is_active': isActive ? 1 : 0,
      'hit_count': hitCount,
      'created_at': createdAt,
      'updated_at': updatedAt,
    };
    if (includeId && id != null) {
      map['id'] = id;
    }
    return map;
  }

  factory RuleItem.fromMap(Map<String, Object?> map) {
    return RuleItem(
      id: (map['id'] as num?)?.toInt(),
      name: (map['name'] as String?) ?? '',
      category: (map['category'] as String?) ?? 'General',
      pattern: (map['pattern'] as String?) ?? '',
      matchType: (map['match_type'] as String?) ?? 'contains_any',
      fuzzyThreshold: ((map['fuzzy_threshold'] as num?) ?? 0.72).toDouble(),
      responseText: (map['response_text'] as String?) ?? '',
      priority: ((map['priority'] as num?) ?? 10).toInt(),
      caseSensitive: ((map['case_sensitive'] as num?) ?? 0) == 1,
      ignoreAccents: ((map['ignore_accents'] as num?) ?? 1) == 1,
      scope: (map['scope'] as String?) ?? 'all',
      targetApp: (map['target_app'] as String?) ?? 'all',
      scheduleMode: (map['schedule_mode'] as String?) ?? 'always',
      requiredState: map['required_state'] as String?,
      nextState: map['next_state'] as String?,
      stateTtlSec: ((map['state_ttl_sec'] as num?) ?? 900).toInt(),
      cooldownSec: ((map['cooldown_sec'] as num?) ?? 0).toInt(),
      delayMinMs: (map['delay_min_ms'] as num?)?.toInt(),
      delayMaxMs: (map['delay_max_ms'] as num?)?.toInt(),
      pauseChatSec: ((map['pause_chat_sec'] as num?) ?? 0).toInt(),
      notifyHuman: ((map['notify_human'] as num?) ?? 0) == 1,
      stopProcessing: ((map['stop_processing'] as num?) ?? 1) == 1,
      isActive: ((map['is_active'] as num?) ?? 1) == 1,
      hitCount: ((map['hit_count'] as num?) ?? 0).toInt(),
      createdAt: ((map['created_at'] as num?) ?? 0).toInt(),
      updatedAt: ((map['updated_at'] as num?) ?? 0).toInt(),
    );
  }

  RuleItem copyWith({
    int? id,
    String? name,
    String? category,
    String? pattern,
    String? matchType,
    double? fuzzyThreshold,
    String? responseText,
    int? priority,
    bool? caseSensitive,
    bool? ignoreAccents,
    String? scope,
    String? targetApp,
    String? scheduleMode,
    String? requiredState,
    bool clearRequiredState = false,
    String? nextState,
    bool clearNextState = false,
    int? stateTtlSec,
    int? cooldownSec,
    int? delayMinMs,
    int? delayMaxMs,
    bool clearCustomDelay = false,
    int? pauseChatSec,
    bool? notifyHuman,
    bool? stopProcessing,
    bool? isActive,
    int? hitCount,
    int? createdAt,
    int? updatedAt,
  }) {
    return RuleItem(
      id: id ?? this.id,
      name: name ?? this.name,
      category: category ?? this.category,
      pattern: pattern ?? this.pattern,
      matchType: matchType ?? this.matchType,
      fuzzyThreshold: fuzzyThreshold ?? this.fuzzyThreshold,
      responseText: responseText ?? this.responseText,
      priority: priority ?? this.priority,
      caseSensitive: caseSensitive ?? this.caseSensitive,
      ignoreAccents: ignoreAccents ?? this.ignoreAccents,
      scope: scope ?? this.scope,
      targetApp: targetApp ?? this.targetApp,
      scheduleMode: scheduleMode ?? this.scheduleMode,
      requiredState: clearRequiredState ? null : (requiredState ?? this.requiredState),
      nextState: clearNextState ? null : (nextState ?? this.nextState),
      stateTtlSec: stateTtlSec ?? this.stateTtlSec,
      cooldownSec: cooldownSec ?? this.cooldownSec,
      delayMinMs: clearCustomDelay ? null : (delayMinMs ?? this.delayMinMs),
      delayMaxMs: clearCustomDelay ? null : (delayMaxMs ?? this.delayMaxMs),
      pauseChatSec: pauseChatSec ?? this.pauseChatSec,
      notifyHuman: notifyHuman ?? this.notifyHuman,
      stopProcessing: stopProcessing ?? this.stopProcessing,
      isActive: isActive ?? this.isActive,
      hitCount: hitCount ?? this.hitCount,
      createdAt: createdAt ?? this.createdAt,
      updatedAt: updatedAt ?? this.updatedAt,
    );
  }
}

class ContactFilterItem {
  final int? id;
  final String chatPattern;
  final String matchType; // exact, contains, regex
  final String mode; // allow, block
  final int isGroup; // 0 any, 1 group, 2 dm
  final String targetApp; // all, whatsapp, whatsapp_business
  final String? note;
  final bool isActive;
  final int createdAt;

  const ContactFilterItem({
    this.id,
    required this.chatPattern,
    this.matchType = 'exact',
    this.mode = 'block',
    this.isGroup = 0,
    this.targetApp = 'all',
    this.note,
    this.isActive = true,
    required this.createdAt,
  });

  Map<String, Object?> toMap({bool includeId = true}) {
    final map = <String, Object?>{
      'chat_pattern': chatPattern,
      'match_type': matchType,
      'mode': mode,
      'is_group': isGroup,
      'target_app': targetApp,
      'note': note,
      'is_active': isActive ? 1 : 0,
      'created_at': createdAt,
    };
    if (includeId && id != null) map['id'] = id;
    return map;
  }

  factory ContactFilterItem.fromMap(Map<String, Object?> map) => ContactFilterItem(
        id: (map['id'] as num?)?.toInt(),
        chatPattern: (map['chat_pattern'] as String?) ?? '',
        matchType: (map['match_type'] as String?) ?? 'exact',
        mode: (map['mode'] as String?) ?? 'block',
        isGroup: ((map['is_group'] as num?) ?? 0).toInt(),
        targetApp: (map['target_app'] as String?) ?? 'all',
        note: map['note'] as String?,
        isActive: ((map['is_active'] as num?) ?? 1) == 1,
        createdAt: ((map['created_at'] as num?) ?? 0).toInt(),
      );
}

class ScheduleWindowItem {
  final int? id;
  final int dayOfWeek; // 1 = Lun .. 7 = Dom
  final int startMinute;
  final int endMinute;
  final bool isActive;

  const ScheduleWindowItem({
    this.id,
    required this.dayOfWeek,
    required this.startMinute,
    required this.endMinute,
    this.isActive = true,
  });

  Map<String, Object?> toMap({bool includeId = true}) {
    final map = <String, Object?>{
      'day_of_week': dayOfWeek,
      'start_minute': startMinute,
      'end_minute': endMinute,
      'is_active': isActive ? 1 : 0,
    };
    if (includeId && id != null) map['id'] = id;
    return map;
  }

  factory ScheduleWindowItem.fromMap(Map<String, Object?> map) => ScheduleWindowItem(
        id: (map['id'] as num?)?.toInt(),
        dayOfWeek: ((map['day_of_week'] as num?) ?? 1).toInt(),
        startMinute: ((map['start_minute'] as num?) ?? 540).toInt(),
        endMinute: ((map['end_minute'] as num?) ?? 1080).toInt(),
        isActive: ((map['is_active'] as num?) ?? 1) == 1,
      );

  static String formatMinute(int totalMinutes) {
    final h = (totalMinutes ~/ 60).clamp(0, 24).toString().padLeft(2, '0');
    final m = (totalMinutes % 60).clamp(0, 59).toString().padLeft(2, '0');
    return '$h:$m';
  }

  static String dayName(int day) => switch (day) {
        1 => 'Lunes',
        2 => 'Martes',
        3 => 'Miércoles',
        4 => 'Jueves',
        5 => 'Viernes',
        6 => 'Sábado',
        7 => 'Domingo',
        _ => 'Día $day',
      };
}

class ChatSessionItem {
  final String chatKey;
  final String packageName;
  final String chatName;
  final bool isGroup;
  final String? currentState;
  final int? stateExpiresAt;
  final int? pausedUntil;
  final String? pauseReason;
  final int? lastBotReplyAt;
  final int updatedAt;

  const ChatSessionItem({
    required this.chatKey,
    required this.packageName,
    required this.chatName,
    required this.isGroup,
    this.currentState,
    this.stateExpiresAt,
    this.pausedUntil,
    this.pauseReason,
    this.lastBotReplyAt,
    required this.updatedAt,
  });

  bool isPausedNow(int nowMs) {
    if (pausedUntil == null) return false;
    return pausedUntil == -1 || pausedUntil! > nowMs;
  }

  bool hasActiveState(int nowMs) {
    return currentState != null &&
        currentState!.isNotEmpty &&
        stateExpiresAt != null &&
        stateExpiresAt! > nowMs;
  }

  factory ChatSessionItem.fromMap(Map<String, Object?> map) => ChatSessionItem(
        chatKey: (map['chat_key'] as String?) ?? '',
        packageName: (map['package_name'] as String?) ?? '',
        chatName: (map['chat_name'] as String?) ?? '',
        isGroup: ((map['is_group'] as num?) ?? 0) == 1,
        currentState: map['current_state'] as String?,
        stateExpiresAt: (map['state_expires_at'] as num?)?.toInt(),
        pausedUntil: (map['paused_until'] as num?)?.toInt(),
        pauseReason: map['pause_reason'] as String?,
        lastBotReplyAt: (map['last_bot_reply_at'] as num?)?.toInt(),
        updatedAt: ((map['updated_at'] as num?) ?? 0).toInt(),
      );
}

class ReplyLogItem {
  final int id;
  final String packageName;
  final String chatKey;
  final String chatName;
  final String senderName;
  final bool isGroup;
  final String incomingText;
  final int? ruleId;
  final String? ruleName;
  final String? replyText;
  final String? matchType;
  final double? matchScore;
  final String status;
  final int createdAt;

  const ReplyLogItem({
    required this.id,
    required this.packageName,
    required this.chatKey,
    required this.chatName,
    required this.senderName,
    required this.isGroup,
    required this.incomingText,
    this.ruleId,
    this.ruleName,
    this.replyText,
    this.matchType,
    this.matchScore,
    required this.status,
    required this.createdAt,
  });

  factory ReplyLogItem.fromMap(Map<String, Object?> map) => ReplyLogItem(
        id: ((map['id'] as num?) ?? 0).toInt(),
        packageName: (map['package_name'] as String?) ?? '',
        chatKey: (map['chat_key'] as String?) ?? '',
        chatName: (map['chat_name'] as String?) ?? '',
        senderName: (map['sender_name'] as String?) ?? '',
        isGroup: ((map['is_group'] as num?) ?? 0) == 1,
        incomingText: (map['incoming_text'] as String?) ?? '',
        ruleId: (map['rule_id'] as num?)?.toInt(),
        ruleName: map['rule_name'] as String?,
        replyText: map['reply_text'] as String?,
        matchType: map['match_type'] as String?,
        matchScore: (map['match_score'] as num?)?.toDouble(),
        status: (map['status'] as String?) ?? '',
        createdAt: ((map['created_at'] as num?) ?? 0).toInt(),
      );
}

class SystemStatus {
  final bool listenerEnabled;
  final bool listenerConnected;
  final bool ignoringBattery;
  final bool postNotificationsGranted;
  final bool whatsappInstalled;
  final bool whatsappBusinessInstalled;
  final int sdkInt;
  final String manufacturer;
  final String model;
  final int lastEventAtMs;
  final String lastEventSummary;

  const SystemStatus({
    this.listenerEnabled = false,
    this.listenerConnected = false,
    this.ignoringBattery = false,
    this.postNotificationsGranted = false,
    this.whatsappInstalled = false,
    this.whatsappBusinessInstalled = false,
    this.sdkInt = 0,
    this.manufacturer = '',
    this.model = '',
    this.lastEventAtMs = 0,
    this.lastEventSummary = 'Sin eventos aún',
  });

  bool get isHealthy => listenerEnabled && ignoringBattery;

  factory SystemStatus.fromMap(Map<Object?, Object?> map) => SystemStatus(
        listenerEnabled: map['listenerEnabled'] == true,
        listenerConnected: map['listenerConnected'] == true,
        ignoringBattery: map['ignoringBattery'] == true,
        postNotificationsGranted: map['postNotificationsGranted'] == true,
        whatsappInstalled: map['whatsappInstalled'] == true,
        whatsappBusinessInstalled: map['whatsappBusinessInstalled'] == true,
        sdkInt: ((map['sdkInt'] as num?) ?? 0).toInt(),
        manufacturer: (map['manufacturer'] as String?) ?? '',
        model: (map['model'] as String?) ?? '',
        lastEventAtMs: ((map['lastEventAtMs'] as num?) ?? 0).toInt(),
        lastEventSummary: (map['lastEventSummary'] as String?) ?? 'Sin eventos aún',
      );
}

class SimulationResult {
  final bool shouldReply;
  final String status;
  final String reason;
  final int? ruleId;
  final String? ruleName;
  final String? matchType;
  final double? matchScore;
  final int delayMs;
  final List<String> bubbles;
  final String? nextState;
  final int pauseChatSec;
  final bool notifyHuman;
  final bool inBusinessHours;

  /// A3: quién resolvió el mensaje (`flujo`, `regla`, `guarda`, `ninguno`).
  final String origen;

  /// A3: intención del flujo EXPOINCO (constancia, guion_precios, derivacion…).
  final String? intencion;

  const SimulationResult({
    required this.shouldReply,
    required this.status,
    required this.reason,
    this.ruleId,
    this.ruleName,
    this.matchType,
    this.matchScore,
    this.delayMs = 0,
    this.bubbles = const [],
    this.nextState,
    this.pauseChatSec = 0,
    this.notifyHuman = false,
    this.inBusinessHours = true,
    this.origen = 'ninguno',
    this.intencion,
  });

  factory SimulationResult.fromMap(Map<Object?, Object?> map) => SimulationResult(
        shouldReply: map['shouldReply'] == true,
        status: (map['status'] as String?) ?? '',
        reason: (map['reason'] as String?) ?? '',
        ruleId: (map['ruleId'] as num?)?.toInt(),
        ruleName: map['ruleName'] as String?,
        matchType: map['matchType'] as String?,
        matchScore: (map['matchScore'] as num?)?.toDouble(),
        delayMs: ((map['delayMs'] as num?) ?? 0).toInt(),
        bubbles: (map['bubbles'] as List<Object?>?)?.map((e) => e.toString()).toList() ?? const [],
        nextState: map['nextState'] as String?,
        pauseChatSec: ((map['pauseChatSec'] as num?) ?? 0).toInt(),
        notifyHuman: map['notifyHuman'] == true,
        inBusinessHours: map['inBusinessHours'] == true,
        origen: (map['origen'] as String?) ?? 'ninguno',
        intencion: map['intencion'] as String?,
      );
}

class DashboardStats {
  final int repliesToday;
  final int replies7d;
  final int totalRules;
  final int activeRules;
  final int pausedChats;
  final int ignoredToday;
  final List<RuleItem> topRules;

  const DashboardStats({
    this.repliesToday = 0,
    this.replies7d = 0,
    this.totalRules = 0,
    this.activeRules = 0,
    this.pausedChats = 0,
    this.ignoredToday = 0,
    this.topRules = const [],
  });
}

String matchTypeLabel(String type) => switch (type) {
      'exact' => 'Exacta',
      'contains_any' => 'Contiene alguna',
      'contains_all' => 'Contiene todas',
      'starts_with' => 'Empieza con',
      'regex' => 'Regex',
      'fuzzy' => 'Fuzzy (typos)',
      'fallback' => 'Fallback',
      _ => type,
    };

String appLabel(String targetApp) => switch (targetApp) {
      'whatsapp' || 'com.whatsapp' => 'WhatsApp',
      'whatsapp_business' || 'com.whatsapp.w4b' => 'WA Business',
      _ => 'Ambas apps',
    };

String statusLabel(String status) => switch (status) {
      'replied' => 'Respondido',
      'replied_flow' => 'Respondido (ChatBot EXPOINCO)',
      'flow_aviso' => 'Aviso al ejecutivo',
      'simulated' => 'Simulado',
      'ignored_disabled' => 'Bot apagado',
      'ignored_app' => 'App desactivada',
      'ignored_scope' => 'Scope DM/Grupo',
      'ignored_filter' => 'Filtro contacto',
      'ignored_paused' => 'Chat en pausa',
      'ignored_duplicate' => 'Duplicado',
      'ignored_cooldown' => 'Cooldown',
      'ignored_rate_limit' => 'Límite/hora',
      'ignored_short' => 'Longitud',
      'ignored_schedule' => 'Horario',
      'ignored_no_match' => 'Sin coincidencia',
      'error_no_reply_action' => 'Sin acción responder',
      'error_send_failed' => 'Error al enviar',
      _ => status,
    };
