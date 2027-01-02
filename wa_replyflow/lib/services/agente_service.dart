import 'dart:async';
import 'dart:io';

import 'package:flutter/foundation.dart';

import '../models/agente_models.dart';
import '../models/sync_models.dart';
import 'api_client.dart';
import 'chatbot_service.dart';
import 'database_service.dart';
import 'ia_router.dart';
import 'native_bridge.dart';
import 'sync_service.dart';

/// Agente de ventas del ejecutivo (fase A4 · RF-26, RF-27, RF-31, RF-32, RF-37,
/// RF-41, RF-43, RF-58, RF-60; docs/08 «Agente de ventas del ejecutivo», docs/05 §7).
///
/// «El código decide qué hay que hacer; la IA ayuda a ordenar y redactar» (docs/08):
/// - La detección de pendientes y la lista base de acciones se calculan SIN IA (RNF-12).
/// - La IA (claves propias del ejecutivo, en su dispositivo) solo ordena y redacta, con
///   cupo diario; sin cupo o sin claves el agente sigue con reglas y plantillas.
/// - Toda acción nace propuesta; el ejecutivo aprueba, edita o descarta; la app ejecuta
///   por la API y la API garantza idempotencia: una acción no se ejecuta dos veces (RNF-11).
/// - El agente nunca registra pagos, reserva, vende, cambia estados o precios, da
///   descuentos ni publica; ningún correo sale sin el ejecutivo (RF-59).
class AgenteService extends ChangeNotifier {
  AgenteService._();
  static final AgenteService instance = AgenteService._();

  bool _initialized = false;
  bool _ocupado = false;
  String? _ultimoError;
  EstrategiaPersonal _estrategia = const EstrategiaPersonal();
  List<AccionAgenteItem> _acciones = const [];
  List<PlanOTarea> _planes = const [];
  int _notificacionesNoLeidas = 0;
  String? _ultimaRevision;

  bool get initialized => _initialized;
  bool get ocupado => _ocupado;
  String? get ultimoError => _ultimoError;
  EstrategiaPersonal get estrategia => _estrategia;
  List<AccionAgenteItem> get acciones => _acciones;
  List<PlanOTarea> get planes => _planes;
  int get notificacionesNoLeidas => _notificacionesNoLeidas;
  String? get ultimaRevision => _ultimaRevision;

  /// RF-32 (docs/02, docs/05 §7): «en escritorio propone y aprueba, en Android
  /// además ejecuta». Lo aprobado en escritorio lo ejecuta el teléfono al sincronizar.
  bool get puedeEjecutarAqui => !kIsWeb && Platform.isAndroid;

  List<AccionAgenteItem> get accionesPropuestas =>
      _acciones.where((a) => a.estado == 'propuesta').toList();
  List<AccionAgenteItem> get accionesAprobadas =>
      _acciones.where((a) => a.estado == 'aprobada').toList();

  Future<void> init() async {
    if (_initialized) return;
    final settings = await DatabaseService.instance.getSettings();
    _estrategia = EstrategiaPersonal(
      nivelAutonomia: nivelesAutonomia.contains(settings['agente_nivel'])
          ? settings['agente_nivel']!
          : 'preparar',
    );
    _acciones = await DatabaseService.instance.getAccionesCache();
    _planes = await DatabaseService.instance.getPlanesYTareas();
    _ultimaRevision = settings['agente_ultima_revision'];
    _initialized = true;
    notifyListeners();
  }

  Future<void> cargarDesdeApi() async {
    if (!SyncService.instance.isAuthenticated) return;
    _ocupado = true;
    notifyListeners();
    try {
      await _traerPerfilIa();
      final acciones = await SyncService.instance.runWithAuth(
        (api, token) => api.agenteAcciones(token),
      );
      _acciones = acciones;
      await DatabaseService.instance.reemplazarAccionesCache(acciones);
      _notificacionesNoLeidas = await SyncService.instance.runWithAuth(
        (api, token) => api.contadorNotificaciones(token),
      );
      _ultimoError = null;
    } on ApiException catch (e) {
      _ultimoError = e.mensaje;
      _acciones = await DatabaseService.instance.getAccionesCache();
    } finally {
      _ocupado = false;
      notifyListeners();
    }
  }

  Future<void> _traerPerfilIa() async {
    final perfiles = await SyncService.instance.runWithAuth(
      (api, token) => api.verPerfilIA(token),
    );
    for (final perfil in perfiles) {
      switch (perfil.tipo) {
        case 'estrategia':
          _estrategia = EstrategiaPersonal.fromContenido(perfil.contenido);
          await DatabaseService.instance.setSetting('agente_nivel', _estrategia.nivelAutonomia);
          break;
        case 'plan':
        case 'tarea':
          final crudos = perfil.contenido['items'];
          if (crudos is List) {
            final items = crudos
                .whereType<Map>()
                .map((e) => PlanOTarea.fromJson(Map<String, dynamic>.from(e)))
                .toList();
            for (final item in items) {
              await DatabaseService.instance.guardarPlanOTarea(
                PlanOTarea(
                  id: item.id,
                  tipo: perfil.tipo,
                  titulo: item.titulo,
                  texto: item.texto,
                  estado: item.estado,
                  fecha: item.fecha,
                  updatedAt: DateTime.now().millisecondsSinceEpoch,
                ),
              );
            }
          }
          break;
      }
    }
    _planes = await DatabaseService.instance.getPlanesYTareas();
  }

  // -------------------- Estrategia y nivel (RF-32, RF-37) --------------------

  Future<void> guardarEstrategia(EstrategiaPersonal nueva) async {
    _estrategia = nueva;
    await DatabaseService.instance.setSetting('agente_nivel', nueva.nivelAutonomia);
    notifyListeners();
    // Se sincroniza privada vía perfil_ia entre los dispositivos del ejecutivo (RF-33).
    await SyncService.instance.runWithAuth(
      (api, token) => api.guardarPerfilIA(
        accessToken: token,
        tipo: 'estrategia',
        contenido: nueva.toContenido(),
      ),
    );
  }

  // -------------------- Detección y preparación de acciones --------------------

  /// Lista base por empresa nueva, generada por la API SIN IA (RF-58).
  Future<EstrategiaEmpresaResultado> prepararEstrategiaEmpresa(String empresaId) async {
    final resultado = await SyncService.instance.runWithAuth(
      (api, token) => api.prepararEstrategiaEmpresa(accessToken: token, empresaId: empresaId),
    );
    await cargarDesdeApi();
    return resultado;
  }

  /// Revisión de cartera en la API: deja preparada la acción de cada empresa (RF-43, RF-60).
  Future<RevisionCarteraResultado> priorizarCartera() async {
    final resultado = await SyncService.instance.runWithAuth(
      (api, token) => api.revisarCartera(token),
    );
    final hoy = DateTime.now().toIso8601String();
    _ultimaRevision = hoy;
    await DatabaseService.instance.setSetting('agente_ultima_revision', hoy);
    await cargarDesdeApi();
    return resultado;
  }

  // -------------------- Ciclo de vida de una acción (RNF-11) --------------------

  Future<void> aprobarAccion(AccionAgenteItem accion) async {
    await SyncService.instance.runWithAuth(
      (api, token) => api.aprobarAccion(accessToken: token, accionId: accion.id),
    );
    await cargarDesdeApi();
  }

  Future<void> descartarAccion(AccionAgenteItem accion) async {
    await SyncService.instance.runWithAuth(
      (api, token) => api.descartarAccion(accessToken: token, accionId: accion.id),
    );
    await cargarDesdeApi();
  }

  Future<void> _marcarEjecutada(AccionAgenteItem accion, String resultado) async {
    await SyncService.instance.runWithAuth(
      (api, token) => api.marcarAccionEjecutada(
        accessToken: token,
        accionId: accion.id,
        resultado: resultado,
      ),
    );
    await cargarDesdeApi();
  }

  /// Ejecuta por la API una acción aprobada según su tipo (docs/05 §7). Devuelve un
  /// mensaje para el ejecutivo; jamás envía correos por su cuenta sin este paso manual.
  Future<String> ejecutarAccion(
    AccionAgenteItem accion, {
    String? textoEditado,
  }) async {
    if (!accion.enCatalogoCerrado) {
      throw const ApiException(
        statusCode: 0,
        codigo: 'fuera_de_catalogo',
        mensaje: 'Esta acción no está en el catálogo cerrado: no se ejecuta (docs/08).',
      );
    }
    if (accion.esInformativa) {
      throw const ApiException(
        statusCode: 0,
        codigo: 'solo_informativa',
        mensaje: 'Nivel Sugerir: esta acción solo informa; aplícala tú manualmente.',
      );
    }
    final empresaId = accion.codigoReferencia;
    final motivo = accion.motivo.toLowerCase();

    switch (accion.tipo) {
      case 'preparar_mensaje':
        if (empresaId == null || empresaId.isEmpty) {
          throw const ApiException(
            statusCode: 0,
            codigo: 'sin_empresa',
            mensaje: 'La acción no tiene empresa asociada.',
          );
        }
        if (motivo.contains('nutricion')) {
          // RF-31: el envío es MANUAL y sale del buzón de EMC.
          final r = await SyncService.instance.runWithAuth(
            (api, token) => api.enviarNutricion(accessToken: token, empresaId: empresaId),
          );
          final estado = (r['estado'] ?? 'enviado').toString();
          await _marcarEjecutada(accion, 'Nutrición $estado por el buzón de EMC');
          return 'Nutrición enviada desde el buzón de EMC ($estado).';
        }
        if (accion.canal == 'whatsapp' || motivo.contains('whatsapp') || motivo.contains('vencer')) {
          // RF-31: el agente prepara el texto; el ejecutivo lo envía con el botón.
          final recordatorio = await SyncService.instance.runWithAuth(
            (api, token) => api.prepararRecordatorio(accessToken: token, empresaId: empresaId),
          );
          final texto = textoEditado ?? recordatorio.texto;
          // La acción se marca ejecutada cuando el ejecutivo abre WhatsApp (paso manual).
          await _marcarEjecutada(accion, 'Recordatorio preparado y enviado por WhatsApp por el ejecutivo');
          return 'RECORDATORIO|${recordatorio.whatsappUrl}|$texto';
        }
        // Correo con plantilla publicada (invitación u otra).
        final plantillas = await SyncService.instance.runWithAuth(
          (api, token) => api.listarPlantillas(token),
        );
        final tipoPlantilla = accion.plantilla ?? 'invitacion';
        final candidatas = plantillas
            .where((p) => p.tipo.toLowerCase().contains(tipoPlantilla) && p.versionPublicada != null)
            .toList();
        if (candidatas.isEmpty) {
          throw ApiException(
            statusCode: 0,
            codigo: 'sin_plantilla',
            mensaje:
                'No hay una plantilla «$tipoPlantilla» publicada: publíquela desde el panel o comparta el mensaje manualmente.',
          );
        }
        await SyncService.instance.runWithAuth(
          (api, token) => api.enviarCorreoPlantilla(
            accessToken: token,
            empresaId: empresaId,
            plantillaVersionId: candidatas.first.versionPublicada!.id,
          ),
        );
        await _marcarEjecutada(accion, 'Correo «$tipoPlantilla» enviado desde el buzón de EMC');
        return 'Correo enviado desde el buzón de EMC.';
      case 'enviar_correo':
        if (empresaId == null || empresaId.isEmpty) {
          throw const ApiException(
            statusCode: 0,
            codigo: 'sin_empresa',
            mensaje: 'La acción no tiene empresa asociada.',
          );
        }
        final plantillas = await SyncService.instance.runWithAuth(
          (api, token) => api.listarPlantillas(token),
        );
        final publicadas = plantillas.where((p) => p.versionPublicada != null).toList();
        if (publicadas.isEmpty) {
          throw const ApiException(
            statusCode: 0,
            codigo: 'sin_plantilla',
            mensaje: 'No hay plantillas publicadas para enviar.',
          );
        }
        await SyncService.instance.runWithAuth(
          (api, token) => api.enviarCorreoPlantilla(
            accessToken: token,
            empresaId: empresaId,
            plantillaVersionId: publicadas.first.versionPublicada!.id,
          ),
        );
        await _marcarEjecutada(accion, 'Correo enviado desde el buzón de EMC');
        return 'Correo enviado desde el buzón de EMC.';
      case 'crear_tarea':
        await agregarTarea(
          titulo: accion.tarea ?? etiquetaTipoAccion(accion.tipo),
          texto: textoEditado ?? accion.motivo,
        );
        await _marcarEjecutada(accion, 'Tarea creada en el plan del ejecutivo');
        return 'Tarea creada.';
      case 'programar_seguimiento':
        final dias = (accion.contenido['en_dias'] as num?)?.toInt() ?? 2;
        final fecha = DateTime.now().add(Duration(days: dias));
        await agregarTarea(
          titulo: 'Seguimiento programado',
          texto: textoEditado ?? accion.motivo,
          fecha: fecha.toIso8601String().substring(0, 10),
        );
        await _marcarEjecutada(accion, 'Seguimiento programado a $dias días');
        return 'Seguimiento programado para el ${fecha.toIso8601String().substring(0, 10)}.';
      case 'avisar_ejecutivo':
        await _marcarEjecutada(accion, 'Aviso mostrado al ejecutivo');
        return 'Aviso registrado.';
      case 'generar_documento':
        if (empresaId == null || empresaId.isEmpty) {
          throw const ApiException(
            statusCode: 0,
            codigo: 'sin_empresa',
            mensaje: 'La acción no tiene empresa asociada.',
          );
        }
        final plantillas = await SyncService.instance.runWithAuth(
          (api, token) => api.listarPlantillas(token),
        );
        final tipoPlantilla = accion.plantilla ?? 'propuesta';
        final candidatas = plantillas
            .where((p) => p.tipo.toLowerCase().contains(tipoPlantilla) && p.versionPublicada != null)
            .toList();
        if (candidatas.isEmpty) {
          throw ApiException(
            statusCode: 0,
            codigo: 'sin_plantilla',
            mensaje: 'No hay una plantilla «$tipoPlantilla» publicada.',
          );
        }
        final documento = await SyncService.instance.runWithAuth(
          (api, token) => api.generarDocumento(
            accessToken: token,
            plantillaVersionId: candidatas.first.versionPublicada!.id,
            empresaId: empresaId,
          ),
        );
        await _marcarEjecutada(accion, 'Documento ${documento.id} generado');
        return 'Documento generado. Puedes compartirlo desde la ficha de la empresa.';
      case 'sugerir_liberacion':
        // El agente solo sugiere; liberar es siempre una decisión del ejecutivo (docs/07).
        await _marcarEjecutada(accion, 'Sugerencia de liberación revisada por el ejecutivo');
        return 'Sugerencia revisada. Libera el stand desde «Reservas y ventas» si corresponde.';
      case 'proponer_estrategia':
        if (empresaId != null && empresaId.isNotEmpty) {
          await prepararEstrategiaEmpresa(empresaId);
        }
        await _marcarEjecutada(accion, 'Estrategia base preparada para la empresa');
        return 'Estrategia base preparada: revisa sus acciones en la bandeja.';
      default:
        throw ApiException(
          statusCode: 0,
          codigo: 'tipo_desconocido',
          mensaje: 'Tipo de acción no reconocido: ${accion.tipo}.',
        );
    }
  }

  // -------------------- Planes y tareas (RF-33, RNF-12) --------------------

  Future<void> agregarTarea({
    required String titulo,
    required String texto,
    String tipo = 'tarea',
    String fecha = '',
  }) async {
    final item = PlanOTarea(
      id: 'pl-${DateTime.now().microsecondsSinceEpoch}',
      tipo: tipo,
      titulo: titulo.trim(),
      texto: texto.trim(),
      fecha: fecha,
      updatedAt: DateTime.now().millisecondsSinceEpoch,
    );
    await DatabaseService.instance.guardarPlanOTarea(item);
    _planes = await DatabaseService.instance.getPlanesYTareas();
    notifyListeners();
    await _subirPlanesYTareas();
  }

  Future<void> cambiarEstadoPlan(PlanOTarea item, String estado) async {
    await DatabaseService.instance.guardarPlanOTarea(
      item.copyWith(estado: estado, updatedAt: DateTime.now().millisecondsSinceEpoch),
    );
    _planes = await DatabaseService.instance.getPlanesYTareas();
    notifyListeners();
    await _subirPlanesYTareas();
  }

  Future<void> eliminarPlan(PlanOTarea item) async {
    await DatabaseService.instance.eliminarPlanOTarea(item.id);
    _planes = await DatabaseService.instance.getPlanesYTareas();
    notifyListeners();
    await _subirPlanesYTareas();
  }

  Future<void> _subirPlanesYTareas() async {
    if (!SyncService.instance.isAuthenticated) return;
    try {
      final items = await DatabaseService.instance.getPlanesYTareas();
      for (final tipo in ['plan', 'tarea']) {
        final delTipo = items.where((p) => p.tipo == tipo).map((p) => p.toJson()).toList();
        await SyncService.instance.runWithAuth(
          (api, token) => api.guardarPerfilIA(
            accessToken: token,
            tipo: tipo,
            contenido: {'items': delTipo},
          ),
        );
      }
    } catch (_) {
      // Sin conexión: queda en local y se sube en la próxima sincronización.
    }
  }

  Future<void> sincronizarPlanes() => _subirPlanesYTareas();

  // -------------------- Generación con IA (con reglas de respaldo, RNF-12) --------

  /// Plan de la semana. Con IA y cupo, la IA ordena; sin ellos, reglas locales (RNF-12).
  Future<({String texto, bool conIa})> generarPlanSemana() async {
    final contexto = await _contextoAnonimizado();
    final sistema =
        'Eres el asistente comercial de una feria inmobiliaria. Respondes en español, en texto '
        'plano, sin prometer resultados ni inventar cifras de mercado. Máximo 10 líneas.';
    final usuario =
        'Con esta cartera anonimizada, propone un plan de la semana en lista numerada '
        '(usa solo los códigos de empresa, nunca nombres):\n$contexto\n'
        'Estrategia del ejecutivo: objetivos «${_estrategia.objetivos}», público «${_estrategia.publico}», '
        'tono «${_estrategia.tono}».';
    final r = await IARouterService.instance.generar(sistema: sistema, usuario: usuario);
    if (r.ok && r.texto != null) {
      await agregarTarea(
        titulo: 'Plan de la semana (con IA · ${r.proveedorUsado})',
        texto: r.texto!,
        tipo: 'plan',
        fecha: DateTime.now().toIso8601String().substring(0, 10),
      );
      return (texto: r.texto!, conIa: true);
    }
    final local = await planLocalSinIa();
    await agregarTarea(
      titulo: 'Plan de la semana (reglas locales)',
      texto: local,
      tipo: 'plan',
      fecha: DateTime.now().toIso8601String().substring(0, 10),
    );
    return (texto: local, conIa: false);
  }

  /// Plan determinista SIN IA a partir de los datos sincronizados (RNF-12).
  Future<String> planLocalSinIa() async {
    final sync = SyncService.instance;
    final operaciones = await DatabaseService.instance.getOperaciones();
    final empresas = sync.empresas;
    final lineas = <String>['Plan generado con reglas locales (sin IA):'];
    final ahora = DateTime.now();

    final porVencer = operaciones.where((o) {
      if (o.fase != 'negociacion' || o.venceEn == null) return false;
      final vence = DateTime.tryParse(o.venceEn!);
      return vence != null && vence.difference(ahora).inHours <= 24;
    }).toList();
    if (porVencer.isNotEmpty) {
      lineas.add('1. Negociaciones por vencer (${porVencer.length}): envía un recordatorio hoy.');
    }
    final bloqueos = operaciones.where((o) => o.fase == 'bloqueo').toList();
    if (bloqueos.isNotEmpty) {
      lineas.add('2. Stands bloqueados (${bloqueos.length}): revisa y libera o aplica estrategia.');
    }
    final sinOperacion =
        empresas.where((e) => !operaciones.any((o) => o.empresaId == e.id)).toList();
    if (sinOperacion.isNotEmpty) {
      lineas.add('3. Empresas sin operaciones (${sinOperacion.length}): prepara la invitación.');
    }
    final reservadas = operaciones.where((o) => o.fase == 'reserva').toList();
    if (reservadas.isNotEmpty) {
      lineas.add('4. Reservas con saldo pendiente (${reservadas.length}): recuerda la 2.ª cuota.');
    }
    if (lineas.length == 1) {
      lineas.add('1. Al día: revisa el plano y contacta empresas nuevas.');
    }
    lineas.add('5. Revisa la bandeja del agente y aprueba o descarta las acciones preparadas.');
    return lineas.join('\n');
  }

  Future<({String texto, bool conIa})> propuestaCampana() async {
    final contexto = await _contextoAnonimizado();
    final sistema =
        'Eres el asistente de marketing de una feria inmobiliaria. Redactas en español, sin '
        'prometer resultados ni inventar cifras. Máximo 8 líneas.';
    final usuario =
        'Propón una campaña corta para esta semana dirigida a los rubros prioritarios '
        '${_estrategia.rubrosPrioritarios.join(", ")} con tono «${_estrategia.tono}». '
        'Cartera anonimizada:\n$contexto';
    final r = await IARouterService.instance.generar(sistema: sistema, usuario: usuario);
    if (r.ok && r.texto != null) {
      await agregarTarea(titulo: 'Propuesta de campaña (con IA)', texto: r.texto!, tipo: 'plan');
      return (texto: r.texto!, conIa: true);
    }
    final local =
        'Campaña base (sin IA): contacto directo a empresas sin seguimiento con la invitación '
        'oficial, recordatorio a negociaciones por vencer y difusión de las promociones vigentes '
        'por los canales: ${_estrategia.canales.join(", ")}.';
    await agregarTarea(titulo: 'Propuesta de campaña (reglas locales)', texto: local, tipo: 'plan');
    return (texto: local, conIa: false);
  }

  /// Redacta un mensaje para una empresa usando SOLO códigos (RNF-05).
  Future<({String texto, bool conIa})> redactarMensaje({
    required String codigoEmpresa,
    required String canal,
    required String objetivo,
  }) async {
    final sistema =
        'Redactas mensajes comerciales breves en español para una feria inmobiliaria, con tono '
        '«${_estrategia.tono}». No prometas resultados ni inventes cifras. Máximo 6 líneas. '
        'Dirígete a la empresa por su código.';
    final usuario =
        'Canal: $canal. Objetivo: $objetivo. Empresa: $codigoEmpresa. Oferta: ${_estrategia.oferta}.';
    final r = await IARouterService.instance.generar(sistema: sistema, usuario: usuario);
    if (r.ok && r.texto != null) return (texto: r.texto!, conIa: true);
    final local = canal == 'whatsapp'
        ? 'Hola, le escribimos de EXPOINCO 2027. ${objetivo.isEmpty ? "Su participación sigue disponible" : objetivo}. ¿Podemos ayudarle a continuar? — tu ejecutivo · EMC Producciones'
        : 'Estimados señores de $codigoEmpresa:\n${objetivo.isEmpty ? "Nos ponemos en contacto para acompañar su participación en EXPOINCO 2027." : objetivo}\nQuedamos atentos.\nEMC Producciones';
    return (texto: local, conIa: false);
  }

  /// Contexto de cartera anonimizado con códigos, jamás con datos personales (RNF-05).
  Future<String> _contextoAnonimizado() async {
    final sync = SyncService.instance;
    final operaciones = await DatabaseService.instance.getOperaciones();
    final empresas = sync.empresas;
    final buffer = StringBuffer();
    var indice = 1;
    final codigoPorEmpresa = <String, String>{};
    for (final empresa in empresas) {
      final codigo = AnonimizadorIA.codigoEmpresa(indice++);
      codigoPorEmpresa[empresa.id] = codigo;
      final ops = operaciones.where((o) => o.empresaId == empresa.id).toList();
      final resumen = ops.isEmpty
          ? 'sin operaciones'
          : ops.map((o) => '${o.fase} (${o.stands.join("+")})').join(', ');
      buffer.writeln('- $codigo: $resumen');
    }
    if (buffer.isEmpty) buffer.writeln('- (cartera vacía)');
    return buffer.toString();
  }

  // -------------------- Notificaciones (RF-27) --------------------

  Future<List<NotificacionDetalle>> notificaciones({bool soloNoLeidas = false}) async {
    return SyncService.instance.runWithAuth(
      (api, token) => api.notificaciones(token, soloNoLeidas: soloNoLeidas),
    );
  }

  Future<void> marcarLeida(NotificacionDetalle n) async {
    await SyncService.instance.runWithAuth(
      (api, token) => api.marcarNotificacionLeida(accessToken: token, notificacionId: n.id),
    );
    if (_notificacionesNoLeidas > 0) {
      _notificacionesNoLeidas--;
      notifyListeners();
    }
  }

  Future<void> marcarTodasLeidas() async {
    await SyncService.instance.runWithAuth(
      (api, token) => api.marcarTodasNotificacionesLeidas(token),
    );
    _notificacionesNoLeidas = 0;
    notifyListeners();
  }

  Future<void> refrescarContador() async {
    if (!SyncService.instance.isAuthenticated) return;
    try {
      _notificacionesNoLeidas = await SyncService.instance.runWithAuth(
        (api, token) => api.contadorNotificaciones(token),
      );
      notifyListeners();
    } catch (_) {
      // sin conexión: se conserva el último contador
    }
  }

  /// Enganche con la sincronición general: bandeja, contador y planes, sin romper /v1/sync.
  Future<void> alSincronizar() async {
    if (_ocupado || !SyncService.instance.isAuthenticated) return;
    try {
      await cargarDesdeApi();
      await _subirPlanesYTareas();
      if (puedeEjecutarAqui) {
        // «Lo aprobado en escritorio lo ejecuta el teléfono al sincronizar» (docs/05 §7).
        await ejecutarAprobadasPendientes();
      }
      await ChatbotService.instance.recargarDesdeLocal();
    } catch (_) {
      // silencioso: la sincronización general nunca se rompe por el agente
    }
  }

  /// Ejecuta en el teléfono las acciones aprobadas (aquí o en escritorio) que no
  /// requieren interacción. Los recordatorios por WhatsApp exigen envío manual y
  /// quedan avisados (RF-31, RF-32).
  Future<int> ejecutarAprobadasPendientes() async {
    if (!puedeEjecutarAqui) return 0;
    final aprobadas = accionesAprobadas.where((a) => !a.esInformativa).toList();
    var ejecutadas = 0;
    var whatsappPendientes = 0;
    for (final accion in aprobadas) {
      final motivo = accion.motivo.toLowerCase();
      final esWhatsapp = accion.tipo == 'preparar_mensaje' &&
          (accion.canal == 'whatsapp' || motivo.contains('whatsapp') || motivo.contains('vencer'));
      if (esWhatsapp) {
        // El envío por WhatsApp es siempre manual: se avisa al ejecutivo.
        whatsappPendientes++;
        continue;
      }
      try {
        await ejecutarAccion(accion);
        ejecutadas++;
      } catch (_) {
        // Queda aprobada para aplicarla manualmente desde la bandeja.
      }
    }
    if (whatsappPendientes > 0) {
      unawaited(NativeBridge.instance.mostrarAviso(
        titulo: 'Acciones aprobadas pendientes de envío',
        detalle:
            'Tienes $whatsappPendientes recordatorio(s) por WhatsApp aprobados: envíalos tú desde Agentes IA.',
      ));
    }
    return ejecutadas;
  }
}

/// Evita importaciones circulares: el modelo de empresa sincronizada se usa solo tipado.
typedef EmpresaCartera = EmpresaSync;
