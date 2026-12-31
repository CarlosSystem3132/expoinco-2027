import 'dart:convert';

import 'package:path/path.dart' as p;
import 'package:sqflite/sqflite.dart';

import '../models/bot_models.dart';
import '../models/sync_models.dart';

/// Servicio SQLite compartido con el servicio nativo Kotlin (`replyflow.db` en modo WAL).
class DatabaseService {
  DatabaseService._();
  static final DatabaseService instance = DatabaseService._();

  static const String dbName = 'replyflow.db';
  static const int dbVersion = 2;

  Database? _db;

  Future<Database> get database async {
    if (_db != null && _db!.isOpen) return _db!;
    final dbDir = await getDatabasesPath();
    final dbPath = p.join(dbDir, dbName);

    _db = await openDatabase(
      dbPath,
      version: dbVersion,
      onConfigure: (db) async {
        await db.execute('PRAGMA foreign_keys = ON;');
        await db.execute('PRAGMA busy_timeout = 5000;');
        // WAL permite que Kotlin lea mientras Flutter escribe sin bloquear
        await db.rawQuery('PRAGMA journal_mode = WAL;');
      },
      onCreate: (db, version) async {
        await _createSchema(db);
      },
      onUpgrade: (db, oldVersion, newVersion) async {
        await _createSchema(db);
      },
      onOpen: (db) async {
        await _createSchema(db);
      },
    );
    return _db!;
  }

  Future<void> _createSchema(Database db) async {
    await db.execute('''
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
    ''');

    await db.execute('''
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
    ''');

    await db.execute('''
      CREATE TABLE IF NOT EXISTS schedules (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        day_of_week INTEGER NOT NULL,
        start_minute INTEGER NOT NULL,
        end_minute INTEGER NOT NULL,
        is_active INTEGER NOT NULL DEFAULT 1
      );
    ''');

    await db.execute('''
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
    ''');

    await db.execute('''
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
    ''');

    await db.execute('''
      CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
      );
    ''');

    await db.execute('CREATE INDEX IF NOT EXISTS idx_rules_active_priority ON rules (is_active, priority DESC);');
    await db.execute('CREATE INDEX IF NOT EXISTS idx_logs_created_at ON reply_logs (created_at DESC);');
    await db.execute('CREATE INDEX IF NOT EXISTS idx_logs_chat_rule ON reply_logs (chat_key, rule_id, status, created_at DESC);');
    await db.execute('CREATE INDEX IF NOT EXISTS idx_sessions_paused ON chat_sessions (paused_until);');

    // Tablas locales de sesión y sincronización (A1 · RF-18, RF-33).
    await db.execute('''
      CREATE TABLE IF NOT EXISTS auth_session (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        access_token TEXT NOT NULL,
        refresh_token TEXT NOT NULL,
        user_id TEXT NOT NULL,
        correo TEXT NOT NULL,
        rol TEXT NOT NULL,
        nombre TEXT,
        apellido TEXT,
        whatsapp TEXT NOT NULL,
        debe_cambiar_password INTEGER NOT NULL DEFAULT 0,
        last_sync_at TEXT
      );
    ''');

    await db.execute('''
      CREATE TABLE IF NOT EXISTS sync_empresas (
        id TEXT PRIMARY KEY,
        razon_social TEXT NOT NULL,
        correo TEXT NOT NULL,
        whatsapp TEXT NOT NULL,
        estado TEXT NOT NULL,
        actualizado_en TEXT
      );
    ''');

    await db.execute('''
      CREATE TABLE IF NOT EXISTS sync_operaciones (
        id TEXT PRIMARY KEY,
        codigo TEXT NOT NULL,
        empresa_id TEXT NOT NULL,
        fase TEXT NOT NULL,
        total TEXT NOT NULL,
        vence_en TEXT,
        actualizado_en TEXT,
        stands_json TEXT NOT NULL DEFAULT '[]'
      );
    ''');

    await db.execute('''
      CREATE TABLE IF NOT EXISTS sync_notificaciones (
        id TEXT PRIMARY KEY,
        tipo TEXT NOT NULL,
        titulo TEXT NOT NULL,
        detalle TEXT,
        leida INTEGER NOT NULL DEFAULT 0,
        creado_en TEXT
      );
    ''');

    await db.execute('''
      CREATE TABLE IF NOT EXISTS sync_plano (
        id TEXT PRIMARY KEY,
        codigo TEXT NOT NULL,
        sector TEXT NOT NULL,
        estado_web TEXT NOT NULL
      );
    ''');

    await db.execute('''
      CREATE TABLE IF NOT EXISTS sync_paquetes (
        id TEXT PRIMARY KEY,
        nombre TEXT NOT NULL,
        precio TEXT NOT NULL,
        activo INTEGER NOT NULL DEFAULT 1
      );
    ''');

    await db.execute('''
      CREATE TABLE IF NOT EXISTS sync_cuentas (
        id TEXT PRIMARY KEY,
        banco TEXT NOT NULL,
        titular TEXT NOT NULL,
        numero TEXT NOT NULL,
        tipo TEXT NOT NULL,
        moneda TEXT NOT NULL,
        instrucciones TEXT
      );
    ''');

    await db.execute('''
      CREATE TABLE IF NOT EXISTS sync_conocimiento (
        id TEXT PRIMARY KEY,
        titulo TEXT NOT NULL,
        texto TEXT NOT NULL,
        obligatorio INTEGER NOT NULL DEFAULT 0
      );
    ''');

    await db.execute('CREATE INDEX IF NOT EXISTS idx_sync_empresas_nombre ON sync_empresas (razon_social COLLATE NOCASE);');
    await db.execute('CREATE INDEX IF NOT EXISTS idx_sync_operaciones_empresa ON sync_operaciones (empresa_id);');
  }

  // -------------------- SETTINGS --------------------

  Future<Map<String, String>> getSettings() async {
    final db = await database;
    final rows = await db.query('settings');
    final map = <String, String>{};
    for (final row in rows) {
      map[row['key'] as String] = row['value'] as String;
    }
    return map;
  }

  Future<void> setSetting(String key, String value) async {
    final db = await database;
    await db.insert(
      'settings',
      {'key': key, 'value': value},
      conflictAlgorithm: ConflictAlgorithm.replace,
    );
  }

  // -------------------- RULES --------------------

  Future<List<RuleItem>> getRules({String? search, String? category}) async {
    final db = await database;
    final rows = await db.query('rules', orderBy: 'priority DESC, id ASC');
    var items = rows.map(RuleItem.fromMap).toList();
    if (category != null && category != 'Todas') {
      items = items.where((r) => r.category == category).toList();
    }
    if (search != null && search.trim().isNotEmpty) {
      final q = search.trim().toLowerCase();
      items = items
          .where((r) =>
              r.name.toLowerCase().contains(q) ||
              r.pattern.toLowerCase().contains(q) ||
              r.responseText.toLowerCase().contains(q) ||
              r.category.toLowerCase().contains(q))
          .toList();
    }
    return items;
  }

  Future<List<String>> getCategories() async {
    final db = await database;
    final rows = await db.rawQuery('SELECT DISTINCT category FROM rules ORDER BY category ASC');
    return rows.map((r) => (r['category'] as String?) ?? 'General').toList();
  }

  Future<int> saveRule(RuleItem rule) async {
    final db = await database;
    final now = DateTime.now().millisecondsSinceEpoch;
    if (rule.id == null) {
      final copy = rule.copyWith(createdAt: now, updatedAt: now);
      return db.insert('rules', copy.toMap(includeId: false));
    }
    final copy = rule.copyWith(updatedAt: now);
    await db.update('rules', copy.toMap(includeId: false), where: 'id = ?', whereArgs: [rule.id]);
    return rule.id!;
  }

  Future<void> toggleRule(int id, bool active) async {
    final db = await database;
    await db.update(
      'rules',
      {
        'is_active': active ? 1 : 0,
        'updated_at': DateTime.now().millisecondsSinceEpoch,
      },
      where: 'id = ?',
      whereArgs: [id],
    );
  }

  Future<void> deleteRule(int id) async {
    final db = await database;
    await db.delete('rules', where: 'id = ?', whereArgs: [id]);
  }

  Future<void> duplicateRule(RuleItem rule) async {
    final now = DateTime.now().millisecondsSinceEpoch;
    await saveRule(rule.copyWith(
      id: null,
      name: '${rule.name} (copia)',
      hitCount: 0,
      createdAt: now,
      updatedAt: now,
    ));
  }

  // -------------------- FILTERS --------------------

  Future<List<ContactFilterItem>> getFilters() async {
    final db = await database;
    final rows = await db.query('contact_filters', orderBy: 'id DESC');
    return rows.map(ContactFilterItem.fromMap).toList();
  }

  Future<int> saveFilter(ContactFilterItem filter) async {
    final db = await database;
    if (filter.id == null) {
      return db.insert('contact_filters', filter.toMap(includeId: false));
    }
    await db.update('contact_filters', filter.toMap(includeId: false), where: 'id = ?', whereArgs: [filter.id]);
    return filter.id!;
  }

  Future<void> deleteFilter(int id) async {
    final db = await database;
    await db.delete('contact_filters', where: 'id = ?', whereArgs: [id]);
  }

  // -------------------- SCHEDULES --------------------

  Future<List<ScheduleWindowItem>> getSchedules() async {
    final db = await database;
    final rows = await db.query('schedules', orderBy: 'day_of_week ASC, start_minute ASC');
    return rows.map(ScheduleWindowItem.fromMap).toList();
  }

  Future<int> saveSchedule(ScheduleWindowItem window) async {
    final db = await database;
    if (window.id == null) {
      return db.insert('schedules', window.toMap(includeId: false));
    }
    await db.update('schedules', window.toMap(includeId: false), where: 'id = ?', whereArgs: [window.id]);
    return window.id!;
  }

  Future<void> deleteSchedule(int id) async {
    final db = await database;
    await db.delete('schedules', where: 'id = ?', whereArgs: [id]);
  }

  // -------------------- SESSIONS & PAUSES --------------------

  Future<List<ChatSessionItem>> getPausedSessions() async {
    final db = await database;
    final now = DateTime.now().millisecondsSinceEpoch;
    final rows = await db.query(
      'chat_sessions',
      where: 'paused_until = -1 OR paused_until > ?',
      whereArgs: [now],
      orderBy: 'updated_at DESC',
    );
    return rows.map(ChatSessionItem.fromMap).toList();
  }

  Future<void> pauseChat({
    required String chatKey,
    required String packageName,
    required String chatName,
    required bool isGroup,
    required int durationSec, // -1 = indefinite
    String reason = 'Pausa manual',
  }) async {
    final db = await database;
    final now = DateTime.now().millisecondsSinceEpoch;
    final pausedUntil = durationSec == -1 ? -1 : now + durationSec * 1000;
    await db.insert(
      'chat_sessions',
      {
        'chat_key': chatKey,
        'package_name': packageName,
        'chat_name': chatName,
        'is_group': isGroup ? 1 : 0,
        'paused_until': pausedUntil,
        'pause_reason': reason,
        'updated_at': now,
      },
      conflictAlgorithm: ConflictAlgorithm.replace,
    );
  }

  Future<void> resumeChat(String chatKey) async {
    final db = await database;
    await db.update(
      'chat_sessions',
      {
        'paused_until': null,
        'pause_reason': null,
        'updated_at': DateTime.now().millisecondsSinceEpoch,
      },
      where: 'chat_key = ?',
      whereArgs: [chatKey],
    );
  }

  Future<void> clearChatState(String chatKey) async {
    final db = await database;
    await db.update(
      'chat_sessions',
      {
        'current_state': null,
        'state_expires_at': null,
        'updated_at': DateTime.now().millisecondsSinceEpoch,
      },
      where: 'chat_key = ?',
      whereArgs: [chatKey],
    );
  }

  // -------------------- LOGS & STATS --------------------

  Future<List<ReplyLogItem>> getLogs({String filter = 'all', String? search, int limit = 200}) async {
    final db = await database;
    String? where;
    List<Object?>? args;

    switch (filter) {
      case 'replied':
        where = 'status = ?';
        args = ['replied'];
        break;
      case 'simulated':
        where = 'status = ?';
        args = ['simulated'];
        break;
      case 'ignored':
        where = 'status LIKE ?';
        args = ['ignored_%'];
        break;
      case 'error':
        where = 'status LIKE ?';
        args = ['error_%'];
        break;
    }

    final rows = await db.query(
      'reply_logs',
      where: where,
      whereArgs: args,
      orderBy: 'created_at DESC',
      limit: limit,
    );
    var items = rows.map(ReplyLogItem.fromMap).toList();
    if (search != null && search.trim().isNotEmpty) {
      final q = search.trim().toLowerCase();
      items = items
          .where((l) =>
              l.chatName.toLowerCase().contains(q) ||
              l.incomingText.toLowerCase().contains(q) ||
              (l.ruleName?.toLowerCase().contains(q) ?? false) ||
              (l.replyText?.toLowerCase().contains(q) ?? false))
          .toList();
    }
    return items;
  }

  Future<void> clearLogs() async {
    final db = await database;
    await db.delete('reply_logs');
  }

  Future<DashboardStats> getDashboardStats() async {
    final db = await database;
    final now = DateTime.now();
    final startOfDay = DateTime(now.year, now.month, now.day).millisecondsSinceEpoch;
    final sevenDaysAgo = now.subtract(const Duration(days: 7)).millisecondsSinceEpoch;
    final nowMs = now.millisecondsSinceEpoch;

    int countQuery(List<Map<String, Object?>> r) =>
        r.isEmpty ? 0 : ((r.first.values.first as num?)?.toInt() ?? 0);

    final repliesToday = countQuery(await db.rawQuery(
      "SELECT COUNT(*) FROM reply_logs WHERE status = 'replied' AND created_at >= ?",
      [startOfDay],
    ));
    final replies7d = countQuery(await db.rawQuery(
      "SELECT COUNT(*) FROM reply_logs WHERE status = 'replied' AND created_at >= ?",
      [sevenDaysAgo],
    ));
    final ignoredToday = countQuery(await db.rawQuery(
      "SELECT COUNT(*) FROM reply_logs WHERE status LIKE 'ignored_%' AND created_at >= ?",
      [startOfDay],
    ));
    final totalRules = countQuery(await db.rawQuery('SELECT COUNT(*) FROM rules'));
    final activeRules = countQuery(await db.rawQuery('SELECT COUNT(*) FROM rules WHERE is_active = 1'));
    final pausedChats = countQuery(await db.rawQuery(
      'SELECT COUNT(*) FROM chat_sessions WHERE paused_until = -1 OR paused_until > ?',
      [nowMs],
    ));
    final topRows = await db.query(
      'rules',
      where: 'hit_count > 0',
      orderBy: 'hit_count DESC',
      limit: 5,
    );

    return DashboardStats(
      repliesToday: repliesToday,
      replies7d: replies7d,
      totalRules: totalRules,
      activeRules: activeRules,
      pausedChats: pausedChats,
      ignoredToday: ignoredToday,
      topRules: topRows.map(RuleItem.fromMap).toList(),
    );
  }

  // -------------------- EXPORT / IMPORT JSON --------------------

  Future<String> exportBackupJson() async {
    final db = await database;
    final rules = await db.query('rules', orderBy: 'priority DESC, id ASC');
    final filters = await db.query('contact_filters', orderBy: 'id ASC');
    final schedules = await db.query('schedules', orderBy: 'day_of_week ASC, start_minute ASC');
    final settings = await getSettings();

    final payload = <String, Object?>{
      'format': 'replyflow_backup',
      'version': 1,
      'exported_at': DateTime.now().toIso8601String(),
      'settings': settings,
      'rules': rules,
      'contact_filters': filters,
      'schedules': schedules,
    };
    return const JsonEncoder.withIndent('  ').convert(payload);
  }

  Future<Map<String, int>> importBackupJson(String jsonString, {bool replaceExisting = true}) async {
    final decoded = jsonDecode(jsonString) as Map<String, Object?>;
    if (decoded['format'] != 'replyflow_backup') {
      throw const FormatException('El archivo no es un respaldo válido de ReplyFlow.');
    }

    final db = await database;
    var importedRules = 0;
    var importedFilters = 0;
    var importedSchedules = 0;

    await db.transaction((txn) async {
      if (replaceExisting) {
        await txn.delete('rules');
        await txn.delete('contact_filters');
        await txn.delete('schedules');
      }

      final settings = decoded['settings'];
      if (settings is Map) {
        for (final entry in settings.entries) {
          await txn.insert(
            'settings',
            {'key': entry.key.toString(), 'value': entry.value.toString()},
            conflictAlgorithm: ConflictAlgorithm.replace,
          );
        }
      }

      final rules = decoded['rules'];
      if (rules is List) {
        final now = DateTime.now().millisecondsSinceEpoch;
        for (final raw in rules) {
          if (raw is Map) {
            final item = RuleItem.fromMap(Map<String, Object?>.from(raw));
            await txn.insert(
              'rules',
              item.copyWith(createdAt: item.createdAt > 0 ? item.createdAt : now, updatedAt: now).toMap(includeId: false),
            );
            importedRules++;
          }
        }
      }

      final filters = decoded['contact_filters'];
      if (filters is List) {
        for (final raw in filters) {
          if (raw is Map) {
            final item = ContactFilterItem.fromMap(Map<String, Object?>.from(raw));
            await txn.insert('contact_filters', item.toMap(includeId: false));
            importedFilters++;
          }
        }
      }

      final schedules = decoded['schedules'];
      if (schedules is List) {
        for (final raw in schedules) {
          if (raw is Map) {
            final item = ScheduleWindowItem.fromMap(Map<String, Object?>.from(raw));
            await txn.insert('schedules', item.toMap(includeId: false));
            importedSchedules++;
          }
        }
      }
    });

    return {
      'rules': importedRules,
      'filters': importedFilters,
      'schedules': importedSchedules,
    };
  }

  // -------------------- AUTH SESSION & SYNC (A1 · RF-18, RF-33) --------------------

  Future<AuthSession?> getSession() async {
    final db = await database;
    final rows = await db.query('auth_session', where: 'id = 1', limit: 1);
    if (rows.isEmpty) return null;
    return AuthSession.fromMap(rows.first);
  }

  Future<void> saveSession(AuthSession session) async {
    final db = await database;
    await db.insert(
      'auth_session',
      session.toMap(),
      conflictAlgorithm: ConflictAlgorithm.replace,
    );
  }

  /// Al cerrar sesión se limpian los tokens y toda la cartera sincronizada
  /// para que otro ejecutivo en el mismo teléfono nunca vea datos ajenos.
  Future<void> clearSessionAndSyncData() async {
    final db = await database;
    await db.transaction((txn) async {
      await txn.delete('auth_session');
      await txn.delete('sync_empresas');
      await txn.delete('sync_operaciones');
      await txn.delete('sync_notificaciones');
      await txn.delete('sync_plano');
      await txn.delete('sync_paquetes');
      await txn.delete('sync_cuentas');
      await txn.delete('sync_conocimiento');
    });
  }

  Future<void> applySyncPayload(SyncPayload payload) async {
    final db = await database;
    await db.transaction((txn) async {
      for (final empresa in payload.empresas) {
        await txn.insert(
          'sync_empresas',
          empresa.toMap(),
          conflictAlgorithm: ConflictAlgorithm.replace,
        );
      }
      for (final op in payload.operaciones) {
        await txn.insert(
          'sync_operaciones',
          op.toMap(),
          conflictAlgorithm: ConflictAlgorithm.replace,
        );
      }
      for (final notif in payload.notificaciones) {
        await txn.insert(
          'sync_notificaciones',
          notif.toMap(),
          conflictAlgorithm: ConflictAlgorithm.replace,
        );
      }

      // Catálogos y plano se reemplazan completos porque /v1/sync los envía íntegros.
      await txn.delete('sync_plano');
      for (final stand in payload.plano) {
        await txn.insert('sync_plano', stand.toMap());
      }
      await txn.delete('sync_paquetes');
      for (final paquete in payload.paquetes) {
        await txn.insert('sync_paquetes', paquete.toMap());
      }
      await txn.delete('sync_cuentas');
      for (final cuenta in payload.cuentasActivas) {
        await txn.insert('sync_cuentas', cuenta.toMap());
      }
      await txn.delete('sync_conocimiento');
      for (final item in payload.conocimiento) {
        await txn.insert('sync_conocimiento', item.toMap());
      }

      if (payload.servidor.isNotEmpty) {
        await txn.update(
          'auth_session',
          {'last_sync_at': payload.servidor},
          where: 'id = 1',
        );
      }
    });
  }

  Future<List<EmpresaSync>> getEmpresas({String? search}) async {
    final db = await database;
    final rows = await db.query(
      'sync_empresas',
      where: 'estado = ?',
      whereArgs: ['activa'],
      orderBy: 'razon_social COLLATE NOCASE ASC',
    );
    var items = rows.map(EmpresaSync.fromMap).toList();
    if (search != null && search.trim().isNotEmpty) {
      final q = search.trim().toLowerCase();
      items = items
          .where((e) =>
              e.razonSocial.toLowerCase().contains(q) ||
              e.correo.toLowerCase().contains(q) ||
              e.whatsapp.toLowerCase().contains(q))
          .toList();
    }
    return items;
  }

  Future<List<OperacionSync>> getOperaciones() async {
    final db = await database;
    final rows = await db.query(
      'sync_operaciones',
      orderBy: 'actualizado_en DESC',
    );
    return rows.map(OperacionSync.fromMap).toList();
  }
}
