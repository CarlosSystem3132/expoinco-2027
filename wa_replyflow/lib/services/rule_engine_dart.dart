import 'dart:convert';
import 'dart:math';

import '../models/bot_models.dart';
import 'database_service.dart';
import 'local_matcher.dart';

/// Motor de reglas en Dart para el ESCRITORIO (fase A5 · RF-24).
///
/// En Android el ChatBot responde con el motor nativo Kotlin (`RuleEngine.kt`). En
/// escritorio Windows no hay listener de notificaciones de WhatsApp —«responder
/// WhatsApp ocurre en el teléfono» (docs/03 §3)— pero el ejecutivo configura y
/// supervisa el ChatBot, y para eso el simulador necesita evaluar las MISMAS reglas,
/// filtros, horarios y estados guardados en `replyflow.db`. Este archivo porta con
/// fidelidad la lógica de `RuleEngine.kt` (docs/08 «Orden de respuesta», sin la parte
/// de Android) y deja el motor puro listo para pruebas unitarias.
class MotorReglasDart {
  MotorReglasDart({Random? random}) : _random = random ?? Random();

  final Random _random;

  static String chatKeyDe(String packageName, String chatName, bool isGroup) =>
      '$packageName|${LocalTextMatcher.normalize(chatName)}|$isGroup';

  /// Evalúa un mensaje simulado contra las reglas locales. Espejo de `RuleEngine.evaluate`.
  Future<SimulationResult> evaluar({
    required String packageName,
    required String chatName,
    required String senderName,
    required String text,
    required bool isGroup,
    required bool persistState,
    required bool bypassTiming,
    int? ahoraMs,
  }) async {
    final db = DatabaseService.instance;
    final nowMs = ahoraMs ?? DateTime.now().millisecondsSinceEpoch;
    final chatKey = chatKeyDe(packageName, chatName, isGroup);
    final settings = await db.getSettings();
    final reglas = await db.getReglasActivas();
    final filtros = await db.getFilters();
    final horarios = await db.getSchedules();
    final sesion = await db.getChatSessionRaw(chatKey);
    final repliesLastHour = await db.countRepliesSinceMs(chatKey, nowMs - 3600000);
    final msgHash = _fingerprint(chatKey, text);

    String s(String key, String def) => settings[key] ?? def;
    bool b(String key, bool def) {
      final v = settings[key]?.toLowerCase();
      if (v == null) return def;
      return v == 'true' || v == '1' || v == 'yes' || v == 'si';
    }

    int i(String key, int def) => int.tryParse(settings[key] ?? '') ?? def;

    SimulationResult ignora(String status, String reason) => SimulationResult(
          shouldReply: false,
          status: status,
          reason: reason,
          nextState: sesion?['current_state'] as String?,
          origen: status.startsWith('ignored') ? 'guarda' : 'ninguno',
        );

    // 1. Bot global y app
    if (!b('bot_enabled', true)) {
      return ignora('ignored_disabled', 'Bot desactivado globalmente');
    }
    if (packageName == 'com.whatsapp' && !b('enable_whatsapp', true)) {
      return ignora('ignored_app', 'WhatsApp normal desactivado');
    }
    if (packageName == 'com.whatsapp.w4b' && !b('enable_whatsapp_business', true)) {
      return ignora('ignored_app', 'WhatsApp Business desactivado');
    }

    // 2. Nombres propios
    final selfNames = _splitPatterns(s('self_names', ''))
        .map((e) => LocalTextMatcher.normalize(e))
        .where((e) => e.isNotEmpty)
        .toSet();
    final normalizedSender = LocalTextMatcher.normalize(senderName);
    if (selfNames.contains(normalizedSender)) {
      return ignora('ignored_filter', 'Remitente configurado como propio');
    }

    // 3. Longitud y prefijos ignorados
    final trimmed = text.trim();
    if (trimmed.length < i('min_message_chars', 1) || trimmed.length > i('max_message_chars', 1200)) {
      return ignora('ignored_short', 'Longitud fuera de rango (${trimmed.length})');
    }
    final ignorePrefixes = _splitPatterns(s('ignore_prefixes', ''));
    if (ignorePrefixes.any((p) => trimmed.toLowerCase().startsWith(p.toLowerCase()))) {
      return ignora('ignored_filter', 'Prefijo ignorado');
    }

    // 4. Scope
    if (isGroup) {
      if (!b('reply_in_groups', false)) {
        return ignora('ignored_scope', 'Respuestas en grupos desactivadas');
      }
      final prefijo = s('group_trigger_prefix', '').trim();
      if (prefijo.isNotEmpty && !trimmed.toLowerCase().startsWith(prefijo.toLowerCase())) {
        return ignora('ignored_scope', 'Falta prefijo de grupo ($prefijo)');
      }
    } else if (!b('reply_in_dm', true)) {
      return ignora('ignored_scope', 'Respuestas en chats individuales desactivadas');
    }

    // 5. Filtros de contactos
    final filterMode = s('filter_mode', 'blocklist');
    final appAlias = packageName == 'com.whatsapp'
        ? 'whatsapp'
        : packageName == 'com.whatsapp.w4b'
            ? 'whatsapp_business'
            : 'unknown';
    if (!_pasaFiltros(chatName, isGroup, appAlias, filtros, filterMode)) {
      return ignora('ignored_filter', 'Bloqueado por filtro de contactos/grupos');
    }

    // 6. Pausa del chat
    final pausedUntil = (sesion?['paused_until'] as num?)?.toInt();
    if (pausedUntil != null && (pausedUntil == -1 || pausedUntil > nowMs)) {
      return ignora('ignored_paused', (sesion?['pause_reason'] as String?) ?? 'Chat en pausa');
    }

    // 7. Dedup, cooldown y límite por hora
    if (!bypassTiming) {
      final lastHash = sesion?['last_message_hash'] as String?;
      final lastAt = (sesion?['last_message_at'] as num?)?.toInt();
      final dedupSec = i('dedup_window_sec', 45);
      if (dedupSec > 0 && lastHash == msgHash && lastAt != null && (nowMs - lastAt) < dedupSec * 1000) {
        return ignora('ignored_duplicate', 'Mensaje duplicado en ventana');
      }
      final lastReplyAt = (sesion?['last_bot_reply_at'] as num?)?.toInt();
      final cooldownSec = i('global_cooldown_sec', 2);
      if (cooldownSec > 0 && lastReplyAt != null && (nowMs - lastReplyAt) < cooldownSec * 1000) {
        return ignora('ignored_cooldown', 'Cooldown global activo');
      }
      if (repliesLastHour >= i('max_replies_per_hour', 25)) {
        return ignora('ignored_rate_limit', 'Límite horario alcanzado');
      }
    }

    // 8. Estado activo
    String? activeState;
    final currentState = sesion?['current_state'] as String?;
    final stateExpiresAt = (sesion?['state_expires_at'] as num?)?.toInt();
    if (currentState != null && currentState.isNotEmpty && stateExpiresAt != null && stateExpiresAt > nowMs) {
      activeState = currentState;
    }
    final normReset = LocalTextMatcher.normalize(trimmed);
    final resetKeywords =
        _splitPatterns(s('reset_keywords', 'menu|inicio|salir|cancelar|volver'))
            .map((e) => LocalTextMatcher.normalize(e))
            .toSet();
    final shouldReset = activeState != null && resetKeywords.contains(normReset);
    if (shouldReset) activeState = null;

    // 9. Horario laboral
    final inBusinessHours = _enHorarioLaboral(nowMs, horarios);

    // 10. Evaluación de reglas por prioridad
    final sorted = reglas.toList()
      ..sort((a, b) {
        final c = b.priority.compareTo(a.priority);
        return c != 0 ? c : (a.id ?? 0).compareTo(b.id ?? 0);
      });
    final normales = sorted.where((r) => r.matchType != 'fallback').toList();
    final fallbacks = sorted.where((r) => r.matchType == 'fallback').toList();

    final workingText = (isGroup &&
            s('group_trigger_prefix', '').trim().isNotEmpty &&
            trimmed.toLowerCase().startsWith(s('group_trigger_prefix', '').trim().toLowerCase()))
        ? trimmed.substring(s('group_trigger_prefix', '').trim().length).trim()
        : trimmed;

    RuleItem? elegida;
    double? score;
    List<String> captures = const [];
    var hitScheduleSkip = false;
    var hitCooldownSkip = false;

    for (final regla in normales) {
      if (!_matchesScopeApp(regla, isGroup, appAlias)) continue;
      if (!_matchesState(regla, activeState)) continue;
      final match = _evaluatePattern(regla, workingText);
      if (match == null) continue;
      if (!_matchesSchedule(regla, inBusinessHours)) {
        hitScheduleSkip = true;
        continue;
      }
      if (!bypassTiming && regla.cooldownSec > 0) {
        final lastSent = regla.id == null ? null : await db.getLastRuleReplyTimeMs(chatKey, regla.id!);
        if (lastSent != null && (nowMs - lastSent) < regla.cooldownSec * 1000) {
          hitCooldownSkip = true;
          continue;
        }
      }
      elegida = regla;
      score = match.$1;
      captures = match.$2;
      break; // stop_processing por defecto
    }

    if (elegida == null && !hitCooldownSkip) {
      for (final regla in fallbacks) {
        if (!_matchesScopeApp(regla, isGroup, appAlias)) continue;
        if (!_matchesState(regla, activeState)) continue;
        if (!_matchesSchedule(regla, inBusinessHours)) {
          hitScheduleSkip = true;
          continue;
        }
        elegida = regla;
        score = 0;
        break;
      }
    }

    if (elegida == null) {
      final status = hitCooldownSkip
          ? 'ignored_cooldown'
          : hitScheduleSkip
              ? 'ignored_schedule'
              : 'ignored_no_match';
      final reason = switch (status) {
        'ignored_cooldown' => 'Regla coincidente en cooldown',
        'ignored_schedule' => 'Regla coincidente fuera de su horario',
        _ => 'Sin regla coincidente',
      };
      if (shouldReset && persistState) {
        await db.clearChatState(chatKey);
      }
      return SimulationResult(
        shouldReply: false,
        status: status,
        reason: reason,
        nextState: shouldReset ? null : (sesion?['current_state'] as String?),
        inBusinessHours: inBusinessHours,
        origen: 'ninguno',
      );
    }

    // Construir respuesta
    final variant = _pickVariant(elegida.responseText);
    final rendered = _renderTemplate(variant, senderName, chatName, captures, nowMs);
    final delimitador = s('multi_bubble_delimiter', '<<<SPLIT>>>');
    final bubbles = rendered
        .split(delimitador.isEmpty ? '<<<SPLIT>>>' : delimitador)
        .map((e) => e.trim())
        .where((e) => e.isNotEmpty)
        .toList();
    if (bubbles.isEmpty) {
      return const SimulationResult(
        shouldReply: false,
        status: 'error_no_reply_action',
        reason: 'La regla no tiene respuesta',
        origen: 'ninguno',
      );
    }

    final minDelay = elegida.delayMinMs ?? i('delay_min_ms', 1200);
    final maxDelay = elegida.delayMaxMs ?? i('delay_max_ms', 2800);
    final delay = maxDelay > minDelay ? minDelay + _random.nextInt(maxDelay - minDelay + 1) : minDelay;

    String? nextState;
    int? nextStateExpires;
    switch (elegida.nextState) {
      case '__CLEAR__':
        nextState = null;
        nextStateExpires = null;
      case null:
      case '':
        if (stateExpiresAt != null && stateExpiresAt > nowMs) {
          nextState = currentState;
          nextStateExpires = stateExpiresAt;
        }
      default:
        nextState = elegida.nextState;
        nextStateExpires = nowMs + max(60, elegida.stateTtlSec) * 1000;
    }
    int? nuevoPausedUntil = (sesion?['paused_until'] as num?)?.toInt();
    String? pauseReason = sesion?['pause_reason'] as String?;
    if (elegida.pauseChatSec > 0) {
      nuevoPausedUntil = nowMs + elegida.pauseChatSec * 1000;
      pauseReason = 'Simulación: ${elegida.name}';
    }

    if (persistState) {
      await db.guardarSesionSimulada(
        chatKey: chatKey,
        packageName: packageName,
        chatName: chatName,
        isGroup: isGroup,
        currentState: nextState,
        stateExpiresAt: nextStateExpires,
        pausedUntil: nuevoPausedUntil,
        pauseReason: pauseReason,
        lastBotReplyAt: nowMs,
        lastMessageHash: msgHash,
      );
      await db.insertarLogSimulado(
        packageName: packageName,
        chatKey: chatKey,
        chatName: chatName,
        senderName: senderName,
        isGroup: isGroup,
        incomingText: text,
        ruleId: elegida.id,
        ruleName: elegida.name,
        replyText: bubbles.join('\n\n'),
        matchType: elegida.matchType,
        matchScore: score,
        status: 'simulated',
        nowMs: nowMs,
      );
    }

    return SimulationResult(
      shouldReply: true,
      status: 'simulated',
      reason: 'Coincidencia: ${elegida.name}',
      ruleId: elegida.id,
      ruleName: elegida.name,
      matchType: elegida.matchType,
      matchScore: score,
      delayMs: delay,
      bubbles: bubbles,
      nextState: nextState,
      pauseChatSec: elegida.pauseChatSec,
      notifyHuman: elegida.notifyHuman,
      inBusinessHours: inBusinessHours,
      origen: 'regla',
    );
  }

  // ------------------------------------------------------------------ helpers

  static List<String> _splitPatterns(String raw) => raw
      .split(RegExp(r'[\n|]'))
      .map((e) => e.trim())
      .where((e) => e.isNotEmpty)
      .toList();

  static String _fingerprint(String chatKey, String text) {
    final canonical = '$chatKey|${LocalTextMatcher.normalize(text)}';
    // Hash estable y ligero (FNV-1a de 64 bits en dos mitades de 32).
    var hash = 0x811c9dc5;
    for (final byte in utf8.encode(canonical)) {
      hash ^= byte;
      hash = (hash * 0x01000193) & 0xFFFFFFFF;
    }
    return hash.toRadixString(16).padLeft(8, '0');
  }

  bool _pasaFiltros(
    String chatName,
    bool isGroup,
    String appAlias,
    List<ContactFilterItem> filtros,
    String filterMode,
  ) {
    final relevant = filtros
        .where((f) =>
            f.isActive &&
            (f.targetApp == 'all' || f.targetApp == appAlias) &&
            (f.isGroup == 0 || (f.isGroup == 1 && isGroup) || (f.isGroup == 2 && !isGroup)))
        .toList();
    if (filterMode == 'allowlist') {
      final allow = relevant.where((f) => f.mode == 'allow');
      final block = relevant.where((f) => f.mode == 'block');
      if (block.any((f) => _filterMatches(f, chatName))) return false;
      return allow.any((f) => _filterMatches(f, chatName));
    }
    return !relevant.where((f) => f.mode == 'block').any((f) => _filterMatches(f, chatName));
  }

  bool _filterMatches(ContactFilterItem filter, String chatName) {
    final normChat = LocalTextMatcher.normalize(chatName);
    final normPat = LocalTextMatcher.normalize(filter.chatPattern);
    return switch (filter.matchType) {
      'exact' => normChat == normPat,
      'contains' => normPat.isNotEmpty && normChat.contains(normPat),
      'regex' => () {
          try {
            return RegExp(filter.chatPattern, caseSensitive: false).hasMatch(chatName);
          } catch (_) {
            return false;
          }
        }(),
      _ => false,
    };
  }

  bool _matchesScopeApp(RuleItem rule, bool isGroup, String appAlias) {
    if (rule.targetApp != 'all' && rule.targetApp != appAlias) return false;
    return switch (rule.scope) {
      'dm' => !isGroup,
      'group' => isGroup,
      _ => true,
    };
  }

  bool _matchesState(RuleItem rule, String? activeState) {
    final req = rule.requiredState?.trim() ?? '';
    if (req.isEmpty) return true;
    return activeState != null && activeState.toLowerCase() == req.toLowerCase();
  }

  bool _matchesSchedule(RuleItem rule, bool inBusinessHours) => switch (rule.scheduleMode) {
        'business_hours' => inBusinessHours,
        'after_hours' => !inBusinessHours,
        _ => true,
      };

  bool _enHorarioLaboral(int nowMs, List<ScheduleWindowItem> horarios) {
    final activos = horarios.where((h) => h.isActive).toList();
    if (activos.isEmpty) return true;
    final fecha = DateTime.fromMillisecondsSinceEpoch(nowMs);
    final dia = fecha.weekday; // 1 = lunes … 7 = domingo, igual que el esquema
    final minuto = fecha.hour * 60 + fecha.minute;
    return activos.any((h) => h.dayOfWeek == dia && minuto >= h.startMinute && minuto < h.endMinute);
  }

  /// Devuelve (puntaje, capturas) o null si la regla no coincide.
  (double, List<String>)? _evaluatePattern(RuleItem rule, String rawText) {
    final candidates = _splitPatterns(rule.pattern);
    if (rule.matchType != 'regex' && candidates.isEmpty) return null;
    final normMsg = LocalTextMatcher.normalize(
      rawText,
      caseSensitive: rule.caseSensitive,
      ignoreAccents: rule.ignoreAccents,
    );

    String norm(String s) => LocalTextMatcher.normalize(
          s,
          caseSensitive: rule.caseSensitive,
          ignoreAccents: rule.ignoreAccents,
        );

    switch (rule.matchType) {
      case 'exact':
        final hit = candidates.any((c) => norm(c) == normMsg);
        return hit ? (1.0, const []) : null;
      case 'contains_any':
        final hit = candidates.any((c) {
          final np = norm(c);
          return np.isNotEmpty && (' $normMsg '.contains(' $np ') || normMsg.contains(np));
        });
        return hit ? (1.0, const []) : null;
      case 'contains_all':
        final all = candidates.every((c) {
          final np = norm(c);
          return np.isNotEmpty && normMsg.contains(np);
        });
        return all ? (1.0, const []) : null;
      case 'starts_with':
        final hit = candidates.any((c) {
          final np = norm(c);
          return np.isNotEmpty && normMsg.startsWith(np);
        });
        return hit ? (1.0, const []) : null;
      case 'regex':
        try {
          final target = rule.ignoreAccents
              ? LocalTextMatcher.normalize(rawText, caseSensitive: rule.caseSensitive, ignoreAccents: true)
              : rawText;
          final m = RegExp(rule.pattern, caseSensitive: rule.caseSensitive ? true : false).firstMatch(target);
          if (m == null) return null;
          return (1.0, [for (var g = 1; g <= m.groupCount; g++) m.group(g) ?? '']);
        } catch (_) {
          return null;
        }
      case 'fuzzy':
        var best = 0.0;
        for (final cand in candidates) {
          final score = LocalTextMatcher.fuzzySimilarity(normMsg, norm(cand));
          if (score > best) best = score;
        }
        return best >= rule.fuzzyThreshold ? (best, const []) : null;
      default:
        return null;
    }
  }

  String _pickVariant(String raw) {
    final variantes = raw
        .split(RegExp(r'^\s*---\s*$', multiLine: true))
        .map((e) => e.trim())
        .where((e) => e.isNotEmpty)
        .toList();
    if (variantes.isEmpty) return '';
    if (variantes.length == 1) return variantes.first;
    return variantes[_random.nextInt(variantes.length)];
  }

  String _renderTemplate(
    String template,
    String senderName,
    String chatName,
    List<String> captures,
    int nowMs,
  ) {
    final fecha = DateTime.fromMillisecondsSinceEpoch(nowMs);
    final hora = '${fecha.hour.toString().padLeft(2, '0')}:${fecha.minute.toString().padLeft(2, '0')}';
    final firstName = senderName.trim().split(' ').first;
    var out = template
        .replaceAll('{first_name}', firstName.isEmpty ? chatName : firstName)
        .replaceAll('{name}', senderName)
        .replaceAll('{chat}', chatName)
        .replaceAll('{time}', hora);
    for (var i = 0; i < captures.length; i++) {
      out = out.replaceAll('{${i + 1}}', captures[i]);
    }
    return out;
  }
}
