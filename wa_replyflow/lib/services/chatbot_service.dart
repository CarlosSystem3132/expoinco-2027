import 'dart:async';

import 'package:flutter/foundation.dart';

import '../models/chatbot_models.dart';
import 'api_client.dart';
import 'database_service.dart';
import 'sync_service.dart';

/// Servicio del ChatBot EXPOINCO en Flutter (fase A3 · RF-24, RF-25, RF-52 a RF-55).
///
/// El ChatBot responde desde el teléfono (motor Kotlin); este servicio es quien:
/// - sincroniza el contexto oficial (`/v1/chatbot/contexto`) que el motor consume,
/// - sube la cola de conversaciones de empresas registradas (`/v1/conversaciones`),
/// - reintenta las acciones pendientes (derivaciones hechas sin conexión),
/// - gestiona los conocimientos propios del ejecutivo (RF-25) y los sincroniza con
///   `perfil_ia` (privados, solo visibles para él).
class ChatbotService extends ChangeNotifier {
  ChatbotService._();
  static final ChatbotService instance = ChatbotService._();

  bool _initialized = false;
  bool _ocupado = false;
  String? _ultimoError;
  ContextoChatbot? _contexto;
  String? _contextoActualizadoEn;
  int _conversacionesPendientes = 0;
  int _accionesPendientes = 0;
  List<ConocimientoPropio> _conocimientos = const [];

  bool get initialized => _initialized;
  bool get ocupado => _ocupado;
  String? get ultimoError => _ultimoError;
  ContextoChatbot? get contexto => _contexto;
  String? get contextoActualizadoEn => _contextoActualizadoEn;
  int get conversacionesPendientes => _conversacionesPendientes;
  int get accionesPendientes => _accionesPendientes;
  List<ConocimientoPropio> get conocimientos => _conocimientos;

  Future<void> init() async {
    if (_initialized) return;
    await recargarDesdeLocal();
    _initialized = true;
    notifyListeners();
  }

  Future<void> recargarDesdeLocal() async {
    final local = await DatabaseService.instance.getContextoChatbot();
    _contexto = local?.contexto;
    _contextoActualizadoEn = local?.actualizadoEn;
    _conversacionesPendientes = await DatabaseService.instance.contarConversacionesPendientes();
    _accionesPendientes = await DatabaseService.instance.contarAccionesPendientes();
    _conocimientos = await DatabaseService.instance.getMisConocimientos();
    notifyListeners();
  }

  /// Contexto oficial: reglas obligatorias, conocimiento y guiones en vivo (docs/08).
  Future<void> sincronizarContexto() async {
    final contexto = await SyncService.instance.runWithAuth(
      (api, token) => api.chatbotContexto(token),
    );
    await DatabaseService.instance.guardarContextoChatbot(contexto.toRawJson());
    _contexto = contexto;
    _contextoActualizadoEn = DateTime.now().toUtc().toIso8601String();
    _ultimoError = null;
    notifyListeners();
  }

  /// Sube la cola de conversaciones de empresas registradas (docs/04, docs/08).
  Future<int> subirConversacionesPendientes() async {
    final pendientes = await DatabaseService.instance.getConversacionesPendientes();
    if (pendientes.isEmpty) return 0;
    final resultado = await SyncService.instance.runWithAuth(
      (api, token) => api.subirConversaciones(accessToken: token, conversaciones: pendientes),
    );
    // Se retiran todas las enviadas: las rechazadas (empresa ajena o no registrada)
    // no deben reintentarse en bucle (docs/08: los chats personales no se suben).
    final ids = pendientes.where((c) => c.id != null).map((c) => c.id!).toList();
    await DatabaseService.instance.eliminarConversacionesPendientes(ids);
    final guardadas = (resultado['guardadas'] as num?)?.toInt() ?? 0;
    _conversacionesPendientes = await DatabaseService.instance.contarConversacionesPendientes();
    notifyListeners();
    return guardadas;
  }

  /// Reintenta las acciones que quedaron pendientes sin conexión (derivaciones).
  Future<int> procesarAccionesPendientes() async {
    final acciones = await DatabaseService.instance.getAccionesPendientes();
    var aplicadas = 0;
    for (final accion in acciones) {
      try {
        if (accion.tipo == 'derivar') {
          final motivo = accion.payload['motivo']?.toString();
          final respuesta = await SyncService.instance.runWithAuth(
            (api, token) => api.chatbotDerivar(accessToken: token, motivo: motivo),
          );
          await DatabaseService.instance.setSetting(
            'pausa_derivacion_horas',
            respuesta.pausaHoras.toString(),
          );
        }
        await DatabaseService.instance.eliminarAccionPendiente(accion.id);
        aplicadas++;
      } on ApiException {
        break; // sin conexión: se reintenta en la próxima sincronización
      } catch (_) {
        await DatabaseService.instance.eliminarAccionPendiente(accion.id);
      }
    }
    if (aplicadas > 0) {
      _accionesPendientes = await DatabaseService.instance.contarAccionesPendientes();
      notifyListeners();
    }
    return aplicadas;
  }

  /// Enganche con la sincronización general: contexto + colas, sin romper nunca `/v1/sync`.
  Future<void> alSincronizar() async {
    if (_ocupado || !SyncService.instance.isAuthenticated) return;
    _ocupado = true;
    try {
      await procesarAccionesPendientes();
      await subirConversacionesPendientes();
      // El contexto se refresca en cada sincronización ligera (barato e idempotente).
      await sincronizarContexto();
    } on ApiException catch (e) {
      _ultimoError = e.mensaje;
    } catch (_) {
      _ultimoError = 'No se pudo actualizar el ChatBot.';
    } finally {
      _ocupado = false;
      await recargarDesdeLocal();
    }
  }

  // -------------------- Conocimientos propios (RF-25) --------------------

  Future<void> guardarConocimiento(ConocimientoPropio item) async {
    final actualizado = ConocimientoPropio(
      id: item.id.isEmpty ? nuevoIdConocimiento() : item.id,
      titulo: item.titulo.trim(),
      texto: item.texto.trim(),
      activo: item.activo,
      updatedAt: DateTime.now().millisecondsSinceEpoch,
    );
    await DatabaseService.instance.guardarMiConocimiento(actualizado);
    _conocimientos = await DatabaseService.instance.getMisConocimientos();
    notifyListeners();
  }

  Future<void> eliminarConocimiento(String id) async {
    await DatabaseService.instance.eliminarMiConocimiento(id);
    _conocimientos = await DatabaseService.instance.getMisConocimientos();
    notifyListeners();
  }

  String nuevoIdConocimiento() => 'con-${DateTime.now().microsecondsSinceEpoch}';

  /// Baja los conocimientos propios desde `perfil_ia` (privados del ejecutivo).
  Future<void> traerConocimientosDeLaApi() async {
    final perfiles = await SyncService.instance.runWithAuth(
      (api, token) => api.verPerfilIA(token),
    );
    final conocimientos = perfiles.where((p) => p.tipo == 'conocimiento').toList();
    if (conocimientos.isEmpty) return;
    final conocimiento = conocimientos.first;
    final crudos = conocimiento.contenido['conocimientos'];
    if (crudos is! List) return;
    final items = crudos
        .whereType<Map>()
        .map((e) => ConocimientoPropio.fromJson(Map<String, dynamic>.from(e)))
        .toList();
    await DatabaseService.instance.reemplazarMisConocimientos(items);
    _conocimientos = items;
    _ultimoError = null;
    notifyListeners();
  }

  /// Sube los conocimientos propios a `perfil_ia` (privados; nunca los ve otro ejecutivo).
  Future<void> subirConocimientosAApi() async {
    final items = await DatabaseService.instance.getMisConocimientos();
    await SyncService.instance.runWithAuth(
      (api, token) => api.guardarPerfilIA(
        accessToken: token,
        tipo: 'conocimiento',
        contenido: {'conocimientos': items.map((c) => c.toJson()).toList()},
      ),
    );
    _ultimoError = null;
    notifyListeners();
  }

  Future<void> sincronizarConocimientos() async {
    if (_ocupado) return;
    _ocupado = true;
    notifyListeners();
    try {
      final locales = await DatabaseService.instance.getMisConocimientos();
      if (locales.isEmpty) {
        await traerConocimientosDeLaApi();
      } else {
        await subirConocimientosAApi();
      }
    } on ApiException catch (e) {
      _ultimoError = e.mensaje;
      rethrow;
    } finally {
      _ocupado = false;
      notifyListeners();
    }
  }
}
