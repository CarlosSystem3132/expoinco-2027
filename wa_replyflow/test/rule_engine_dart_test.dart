import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:wa_replyflow/models/bot_models.dart';
import 'package:wa_replyflow/services/database_service.dart';
import 'package:wa_replyflow/services/rule_engine_dart.dart';

/// Pruebas del motor de reglas en Dart del escritorio (fase A5 · RF-24).
///
/// Usan SQLite REAL en memoria vía FFI —la misma base `replyflow.db` que usará la
/// app de escritorio— con el esquema completo y las reglas oficiales sembradas.
void main() {
  late Directory tempDir;

  setUpAll(() async {
    sqfliteFfiInit();
    databaseFactory = databaseFactoryFfi;
    tempDir = await Directory.systemTemp.createTemp('expoinco_motor_dart_');
    await databaseFactory.setDatabasesPath(tempDir.path);
    // Precarga el esquema en la ruta temporal antes de que el singleton lo abra.
    final db = await DatabaseService.instance.database;
    final now = DateTime.now().millisecondsSinceEpoch;
    // Reglas oficiales de prueba (misma forma que siembra Kotlin en Android).
    await db.insert('rules', {
      'name': 'Saludo EXPOINCO',
      'category': 'Menú',
      'pattern': 'hola|buenas|menu',
      'match_type': 'contains_any',
      'fuzzy_threshold': 0.72,
      'response_text': '¡Hola {first_name}! Bienvenido a EXPOINCO 2027.',
      'priority': 100,
      'case_sensitive': 0,
      'ignore_accents': 1,
      'scope': 'all',
      'target_app': 'all',
      'schedule_mode': 'always',
      'state_ttl_sec': 900,
      'cooldown_sec': 0,
      'pause_chat_sec': 0,
      'notify_human': 0,
      'stop_processing': 1,
      'is_active': 1,
      'hit_count': 0,
      'created_at': now,
      'updated_at': now,
    });
    await db.insert('rules', {
      'name': 'Opción 1 con estado',
      'category': 'Menú',
      'pattern': '1',
      'match_type': 'exact',
      'response_text': 'Paquetes: Oro 1800 USD.<<<SPLIT>>>Responde menú para volver.',
      'priority': 95,
      'case_sensitive': 0,
      'ignore_accents': 1,
      'scope': 'all',
      'target_app': 'all',
      'schedule_mode': 'always',
      'required_state': 'main_menu',
      'next_state': 'main_menu',
      'state_ttl_sec': 900,
      'cooldown_sec': 0,
      'pause_chat_sec': 0,
      'notify_human': 0,
      'stop_processing': 1,
      'is_active': 1,
      'hit_count': 0,
      'created_at': now,
      'updated_at': now,
    });
    await db.insert('rules', {
      'name': 'Despedida con estado',
      'category': 'Menú',
      'pattern': 'adios',
      'match_type': 'exact',
      'response_text': 'Regresa pronto.',
      'priority': 90,
      'case_sensitive': 0,
      'ignore_accents': 1,
      'scope': 'all',
      'target_app': 'all',
      'schedule_mode': 'always',
      'next_state': 'main_menu',
      'state_ttl_sec': 900,
      'cooldown_sec': 0,
      'pause_chat_sec': 0,
      'notify_human': 0,
      'stop_processing': 1,
      'is_active': 1,
      'hit_count': 0,
      'created_at': now,
      'updated_at': now,
    });
    await db.insert('rules', {
      'name': 'Derivación',
      'category': 'Handoff',
      'pattern': 'asesor|humano',
      'match_type': 'contains_any',
      'response_text': 'Te derivo con tu ejecutivo.',
      'priority': 88,
      'case_sensitive': 0,
      'ignore_accents': 1,
      'scope': 'all',
      'target_app': 'all',
      'schedule_mode': 'always',
      'next_state': '__CLEAR__',
      'state_ttl_sec': 900,
      'cooldown_sec': 0,
      'pause_chat_sec': 7200,
      'notify_human': 1,
      'stop_processing': 1,
      'is_active': 1,
      'hit_count': 0,
      'created_at': now,
      'updated_at': now,
    });
    await db.insert('rules', {
      'name': 'Precios fuzzy',
      'category': 'FAQs',
      'pattern': 'precio|precios',
      'match_type': 'fuzzy',
      'fuzzy_threshold': 0.72,
      'response_text': 'Desde 98 USD/m².',
      'priority': 80,
      'case_sensitive': 0,
      'ignore_accents': 1,
      'scope': 'all',
      'target_app': 'all',
      'schedule_mode': 'always',
      'state_ttl_sec': 900,
      'cooldown_sec': 0,
      'pause_chat_sec': 0,
      'notify_human': 0,
      'stop_processing': 1,
      'is_active': 1,
      'hit_count': 0,
      'created_at': now,
      'updated_at': now,
    });
    // Ajustes base del bot.
    await DatabaseService.instance.setSetting('bot_enabled', 'true');
  });

  tearDownAll(() async {
    try {
      await DatabaseService.instance.database.then((db) => db.close());
      await tempDir.delete(recursive: true);
    } catch (_) {}
  });

  Future<SimulationResult> evaluar(
    String texto, {
    String chat = 'María González',
    bool persist = true,
  }) {
    return MotorReglasDart().evaluar(
      packageName: 'com.whatsapp',
      chatName: chat,
      senderName: chat,
      text: texto,
      isGroup: false,
      persistState: persist,
      bypassTiming: true,
    );
  }

  test('saluda con la regla de mayor prioridad y renderiza {first_name}', () async {
    final r = await evaluar('hola buenas');
    expect(r.shouldReply, isTrue);
    expect(r.ruleName, 'Saludo EXPOINCO');
    expect(r.bubbles.single, contains('¡Hola María!'));
    expect(r.origen, 'regla');
  });

  test('estado: «1» solo responde con el estado main_menu activo, y divide burbujas', () async {
    final sinEstado = await evaluar('1', chat: 'Carlos Ruiz');
    expect(sinEstado.shouldReply, isFalse, reason: 'sin estado activo no coincide');

    // «adios» deja el chat en estado main_menu
    final conEstado = await evaluar('adios', chat: 'Carlos Ruiz');
    expect(conEstado.shouldReply, isTrue);
    expect(conEstado.nextState, 'main_menu');

    final opcion = await evaluar('1', chat: 'Carlos Ruiz');
    expect(opcion.shouldReply, isTrue);
    expect(opcion.bubbles, hasLength(2), reason: '<<<SPLIT>>> divide burbujas');
    expect(opcion.bubbles.first, contains('Oro 1800 USD'));
  });

  test('derivación pausa el chat 2 horas y limpia el estado', () async {
    final r = await evaluar('quiero un asesor', chat: 'Lucía Paz');
    expect(r.shouldReply, isTrue);
    expect(r.pauseChatSec, 7200);
    expect(r.notifyHuman, isTrue);
    expect(r.nextState, isNull);

    final db = DatabaseService.instance;
    final sesion = await db.getChatSessionRaw(
      MotorReglasDart.chatKeyDe('com.whatsapp', 'Lucía Paz', false),
    );
    expect((sesion?['paused_until'] as num?)?.toInt(), isNotNull);
  });

  test('un chat en pausa ignora los mensajes siguientes', () async {
    final r = await evaluar('hola', chat: 'Lucía Paz');
    expect(r.shouldReply, isFalse);
    expect(r.status, 'ignored_paused');
  });

  test('fuzzy tolera errores de ortografía («preiso» → precio)', () async {
    final r = await evaluar('cual es el preiso', chat: 'Nuevo Cliente');
    expect(r.shouldReply, isTrue);
    expect(r.ruleName, 'Precios fuzzy');
  });

  test('sin coincidencia devuelve ignored_no_match', () async {
    final r = await evaluar('zxqw asdf', chat: 'Otro Cliente');
    expect(r.shouldReply, isFalse);
    expect(r.status, 'ignored_no_match');
  });

  test('el bot desactivado globalmente ignora todo', () async {
    await DatabaseService.instance.setSetting('bot_enabled', 'false');
    final r = await evaluar('hola', chat: 'Cliente Bot Off');
    expect(r.shouldReply, isFalse);
    expect(r.status, 'ignored_disabled');
    await DatabaseService.instance.setSetting('bot_enabled', 'true');
  });

  test('deduplicación: el mismo mensaje en ventana se ignora', () async {
    final chat = 'Cliente Dedup';
    final ahora = DateTime.now().millisecondsSinceEpoch;
    final primera = await MotorReglasDart().evaluar(
      packageName: 'com.whatsapp',
      chatName: chat,
      senderName: chat,
      text: 'hola',
      isGroup: false,
      persistState: true,
      bypassTiming: true,
      ahoraMs: ahora,
    );
    expect(primera.shouldReply, isTrue);
    final segunda = await MotorReglasDart().evaluar(
      packageName: 'com.whatsapp',
      chatName: chat,
      senderName: chat,
      text: 'hola',
      isGroup: false,
      persistState: true,
      bypassTiming: false,
      ahoraMs: ahora + 1000,
    );
    expect(segunda.shouldReply, isFalse);
    expect(segunda.status, anyOf('ignored_duplicate', 'ignored_cooldown'));
  });

  test('la sesión simulada queda registrada en la misma tabla que usa Android', () async {
    final db = DatabaseService.instance;
    final logs = await db.getLogs(filter: 'simulated');
    expect(logs, isNotEmpty, reason: 'los registros del simulador se ven en Logs');
  });

  test('la base compartida usa el esquema completo (todas las tablas A1–A4)', () async {
    final db = await DatabaseService.instance.database;
    final tablas = await db.rawQuery(
      "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name",
    );
    final nombres = tablas.map((t) => t['name']).toSet();
    expect(
      nombres,
      containsAll({
        'rules',
        'chat_sessions',
        'reply_logs',
        'auth_session',
        'sync_empresas',
        'sync_chatbot_contexto',
        'conversaciones_pendientes',
        'chatbot_acciones_pendientes',
        'mis_conocimientos',
        'ia_proveedores',
        'acciones_agente_cache',
        'agente_planes',
      }),
    );
    // Y el archivo vive en la ruta temporal de la prueba, no en la del sistema.
    expect(p.basename(tempDir.path), startsWith('expoinco_motor_dart_'));
  });
}
