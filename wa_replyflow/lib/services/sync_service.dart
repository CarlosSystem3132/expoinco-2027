import 'dart:async';

import 'package:flutter/foundation.dart';

import '../models/sync_models.dart';
import 'agente_service.dart';
import 'api_client.dart';
import 'chatbot_service.dart';
import 'database_service.dart';

/// Gestiona la sesión del ejecutivo y la sincronización periódica con `/v1/sync`
/// cada 30 segundos en primer plano (`docs/11 §2.11`, RF-18, RF-33).
class SyncService extends ChangeNotifier {
  SyncService._();
  static final SyncService instance = SyncService._();

  static const Duration syncInterval = Duration(seconds: 30);
  static const String apiUrlSettingKey = 'api_base_url';

  final ApiClient _api = ApiClient();
  Timer? _timer;

  bool _initialized = false;
  bool _syncing = false;
  bool _sinConexion = false;
  AuthSession? _session;
  String? _lastError;
  List<EmpresaSync> _empresas = const [];
  List<OperacionSync> _operaciones = const [];

  bool get initialized => _initialized;
  bool get syncing => _syncing;

  /// True cuando la última llamada a la API falló por falta de internet (RNF-06).
  /// Las pantallas muestran entonces la copia local y bloquean toda operación.
  bool get sinConexion => _sinConexion;

  /// Momento de la última sincronización exitosa con la API (ISO), o null.
  String? get ultimaSync => _session?.lastSyncAt;

  /// Las operaciones que cambian estados exigen conexión (docs/04, RNF-06).
  bool get puedeOperar => !_sinConexion && isAuthenticated;
  bool get isAuthenticated => _session != null;
  bool get mustChangePassword => _session?.user.debeCambiarPassword ?? false;
  AuthSession? get session => _session;
  String? get lastError => _lastError;
  String? get lastSyncAt => _session?.lastSyncAt;
  String get apiBaseUrl => _api.baseUrl;
  List<EmpresaSync> get empresas => _empresas;
  List<OperacionSync> get operaciones => _operaciones;

  /// Ejecuta una llamada autenticada contra la API y renueva el token una vez
  /// ante `401`. Usado por A2 Ventas: sin internet lanza `ApiException` y nunca
  /// registra operaciones offline.
  Future<T> runWithAuth<T>(
    Future<T> Function(ApiClient api, String accessToken) action,
  ) async {
    final current = _session;
    if (current == null) {
      throw const ApiException(
        statusCode: 401,
        codigo: 'no_autenticado',
        mensaje: 'Inicia sesión para continuar.',
      );
    }
    try {
      return await action(_api, current.accessToken);
    } on ApiException catch (e) {
      if (e.esSinConexion) _marcarSinConexion(true);
      if (!e.isUnauthorized) rethrow;
      final refreshed = await _api.refresh(current.refreshToken);
      final updated = current.copyWith(
        accessToken: refreshed.accessToken,
        refreshToken: refreshed.refreshToken,
      );
      await DatabaseService.instance.saveSession(updated);
      _session = updated;
      return action(_api, updated.accessToken);
    }
  }

  /// Genera una clave de idempotencia única para operaciones repetibles (RNF-02).
  static String newIdempotencyKey(String prefix) {
    final now = DateTime.now().microsecondsSinceEpoch;
    return '$prefix-$now';
  }

  Future<void> init() async {
    if (_initialized) return;
    final settings = await DatabaseService.instance.getSettings();
    final savedUrl = settings[apiUrlSettingKey];
    if (savedUrl != null && savedUrl.trim().isNotEmpty) {
      _api.baseUrl = savedUrl;
    }

    _session = await DatabaseService.instance.getSession();
    if (_session != null) {
      await _reloadLocalData();
      if (!mustChangePassword) {
        _startPolling();
        unawaited(syncNow());
      }
    }
    _initialized = true;
    notifyListeners();
  }

  Future<void> updateApiBaseUrl(String newUrl) async {
    final cleaned = newUrl.trim();
    if (cleaned.isEmpty) return;
    _api.baseUrl = cleaned;
    await DatabaseService.instance.setSetting(apiUrlSettingKey, _api.baseUrl);
    notifyListeners();
  }

  Future<void> login({
    required String correo,
    required String password,
    String? apiBaseUrl,
  }) async {
    if (apiBaseUrl != null && apiBaseUrl.trim().isNotEmpty) {
      await updateApiBaseUrl(apiBaseUrl);
    }
    final newSession = await _api.login(correo: correo, password: password);
    await DatabaseService.instance.saveSession(newSession);
    _session = newSession;
    _lastError = null;
    await _reloadLocalData();
    if (!mustChangePassword) {
      _startPolling();
      unawaited(syncNow());
    }
    notifyListeners();
  }

  Future<void> cambiarPassword({
    required String passwordActual,
    required String passwordNueva,
  }) async {
    final current = _session;
    if (current == null) return;
    await _api.cambiarPassword(
      accessToken: current.accessToken,
      passwordActual: passwordActual,
      passwordNueva: passwordNueva,
    );
    final updated = current.copyWith(
      user: UserProfile(
        id: current.user.id,
        correo: current.user.correo,
        rol: current.user.rol,
        nombre: current.user.nombre,
        apellido: current.user.apellido,
        whatsapp: current.user.whatsapp,
        debeCambiarPassword: false,
      ),
    );
    await DatabaseService.instance.saveSession(updated);
    _session = updated;
    _startPolling();
    unawaited(syncNow());
    notifyListeners();
  }

  Future<void> logout() async {
    _stopPolling();
    final current = _session;
    if (current != null && current.refreshToken.isNotEmpty) {
      try {
        await _api.logout(current.refreshToken);
      } catch (_) {
        // Aunque no haya red, la sesión local y los datos se limpian siempre.
      }
    }
    await DatabaseService.instance.clearSessionAndSyncData();
    _session = null;
    _empresas = const [];
    _operaciones = const [];
    _lastError = null;
    notifyListeners();
  }

  Future<void> syncNow() async {
    final current = _session;
    if (current == null || mustChangePassword || _syncing) return;

    _syncing = true;
    notifyListeners();

    try {
      final payload = await _fetchSyncWithRefresh(current);
      await DatabaseService.instance.applySyncPayload(payload);
      _session = await DatabaseService.instance.getSession();
      await _reloadLocalData();
      _lastError = null;
      _marcarSinConexion(false);
      // Copias locales para trabajar sin conexión (docs/04): stands, plantillas y
      // documentos. Mejor esfuerzo: nunca rompen la sincronización general.
      unawaited(_copiarTodoLoLocal());
      // A3 ChatBot: contexto oficial y colas (conversaciones y acciones pendientes).
      // Nunca rompe la sincronización general si falla (p. ej. sin red a medias).
      unawaited(ChatbotService.instance.alSincronizar());
      // A4 Agente de IA: bandeja, notificaciones y planes (RF-27, RF-33, RF-60).
      unawaited(AgenteService.instance.alSincronizar());
    } on ApiException catch (e) {
      _lastError = e.mensaje;
      if (e.esSinConexion) _marcarSinConexion(true);
      if (e.isUnauthorized) {
        await logout();
        return;
      }
    } catch (_) {
      _lastError = 'No se pudo sincronizar con la API.';
      _marcarSinConexion(true);
    } finally {
      _syncing = false;
      notifyListeners();
    }
  }

  void _marcarSinConexion(bool valor) {
    if (_sinConexion == valor) return;
    _sinConexion = valor;
    notifyListeners();
  }

  /// Intenta una llamada de lectura contra la API; si no hay red, marca el estado
  /// sin conexión y relanza para que la pantalla use su copia local.
  Future<T> leerConRespaldoLocal<T>(Future<T> Function(ApiClient api, String token) accion) async {
    try {
      final resultado = await runWithAuth(accion);
      _marcarSinConexion(false);
      return resultado;
    } on ApiException catch (e) {
      if (e.esSinConexion) _marcarSinConexion(true);
      rethrow;
    }
  }

  /// Guarda en SQLite las copias que `docs/04` exige consultar sin conexión.
  Future<void> _copiarTodoLoLocal() async {
    if (!isAuthenticated) return;
    try {
      final stands = await runWithAuth((api, token) => api.listarStands(token));
      await DatabaseService.instance.guardarStandsDetalle(stands);
    } catch (_) {}
    try {
      final plantillas = await runWithAuth((api, token) => api.listarPlantillas(token));
      await DatabaseService.instance.guardarPlantillasPublicadas(plantillas);
    } catch (_) {}
  }

  Future<SyncPayload> _fetchSyncWithRefresh(AuthSession current) async {
    try {
      return await _api.sync(
        accessToken: current.accessToken,
        desde: current.lastSyncAt,
      );
    } on ApiException catch (e) {
      if (!e.isUnauthorized) rethrow;
      final refreshed = await _api.refresh(current.refreshToken);
      final updated = current.copyWith(
        accessToken: refreshed.accessToken,
        refreshToken: refreshed.refreshToken,
      );
      await DatabaseService.instance.saveSession(updated);
      _session = updated;
      return _api.sync(
        accessToken: updated.accessToken,
        desde: updated.lastSyncAt,
      );
    }
  }

  Future<void> _reloadLocalData() async {
    _empresas = await DatabaseService.instance.getEmpresas();
    _operaciones = await DatabaseService.instance.getOperaciones();
  }

  void _startPolling() {
    _stopPolling();
    _timer = Timer.periodic(syncInterval, (_) {
      unawaited(syncNow());
    });
  }

  void _stopPolling() {
    _timer?.cancel();
    _timer = null;
  }

  @override
  void dispose() {
    _stopPolling();
    super.dispose();
  }
}
