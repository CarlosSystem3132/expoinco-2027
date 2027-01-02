import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import '../models/agente_models.dart';
import '../models/chatbot_models.dart';
import '../models/sales_models.dart';
import '../models/sync_models.dart';

/// Error tipado devuelto por la API de EMC (`{codigo, mensaje, detalles}`).
class ApiException implements Exception {
  const ApiException({
    required this.statusCode,
    required this.codigo,
    required this.mensaje,
  });

  final int statusCode;
  final String codigo;
  final String mensaje;

  bool get isUnauthorized => statusCode == 401;

  /// True cuando el fallo es de red (sin internet, timeout o servidor inalcanzable).
  bool get esSinConexion =>
      statusCode == 0 &&
      (codigo == 'sin_conexion' || codigo == 'timeout' || codigo == 'respuesta_invalida');

  @override
  String toString() => mensaje;
}

/// Cliente HTTP ligero para la API `/v1` de EXPOINCO (sin dependencias externas).
class ApiClient {
  ApiClient({String? baseUrl})
      : _baseUrl = _normalizeBaseUrl(baseUrl ?? defaultBaseUrl);

  /// URL por defecto para emulador Android; en producción o dispositivo real
  /// se configura con `--dart-define=API_URL=https://api.tu-dominio` o en Ajustes.
  static const String defaultBaseUrl = String.fromEnvironment(
    'API_URL',
    defaultValue: 'http://10.0.2.2:8000',
  );

  String _baseUrl;

  String get baseUrl => _baseUrl;

  set baseUrl(String value) {
    _baseUrl = _normalizeBaseUrl(value);
  }

  static String _normalizeBaseUrl(String raw) {
    final trimmed = raw.trim();
    if (trimmed.isEmpty) return defaultBaseUrl;
    return trimmed.endsWith('/')
        ? trimmed.substring(0, trimmed.length - 1)
        : trimmed;
  }

  Future<AuthSession> login({
    required String correo,
    required String password,
    String dispositivo = 'Android · EXPOINCO Ejecutivo',
  }) async {
    final json = await _request(
      'POST',
      '/v1/auth/login',
      body: {
        'correo': correo.trim(),
        'password': password,
        'dispositivo': dispositivo,
      },
    );
    final data = Map<String, dynamic>.from(json as Map);
    final usuario = UserProfile.fromJson(
      Map<String, dynamic>.from(data['usuario'] as Map),
    );
    return AuthSession(
      accessToken: (data['access_token'] ?? '').toString(),
      refreshToken: (data['refresh_token'] ?? '').toString(),
      user: usuario,
    );
  }

  Future<({String accessToken, String refreshToken})> refresh(
    String refreshToken,
  ) async {
    final json = await _request(
      'POST',
      '/v1/auth/refresh',
      body: {'refresh_token': refreshToken},
    );
    final data = Map<String, dynamic>.from(json as Map);
    return (
      accessToken: (data['access_token'] ?? '').toString(),
      refreshToken: (data['refresh_token'] ?? '').toString(),
    );
  }

  Future<void> logout(String refreshToken) async {
    await _request(
      'POST',
      '/v1/auth/logout',
      body: {'refresh_token': refreshToken},
    );
  }

  Future<void> cambiarPassword({
    required String accessToken,
    required String passwordActual,
    required String passwordNueva,
  }) async {
    await _request(
      'POST',
      '/v1/auth/password',
      accessToken: accessToken,
      body: {
        'password_actual': passwordActual,
        'password_nueva': passwordNueva,
      },
    );
  }

  Future<UserProfile> yo(String accessToken) async {
    final json = await _request('GET', '/v1/auth/yo', accessToken: accessToken);
    return UserProfile.fromJson(Map<String, dynamic>.from(json as Map));
  }

  Future<SyncPayload> sync({
    required String accessToken,
    String? desde,
  }) async {
    final query = (desde != null && desde.isNotEmpty)
        ? {'desde': desde}
        : null;
    final json = await _request(
      'GET',
      '/v1/sync',
      accessToken: accessToken,
      query: query,
    );
    return SyncPayload.fromJson(Map<String, dynamic>.from(json as Map));
  }

  // -------------------- A2 VENTAS (RF-19 a RF-23, RF-35, RF-36) --------------------

  Future<List<EmpresaDetalle>> listarEmpresas(String accessToken) async {
    final json = await _request('GET', '/v1/empresas', accessToken: accessToken);
    return _parseList(json, EmpresaDetalle.fromJson);
  }

  Future<EmpresaDetalle> crearEmpresa({
    required String accessToken,
    required String razonSocial,
    required String pais,
    String? correo,
    String? whatsapp,
    String? contactoNombre,
    String? nit,
    String? ciudad,
  }) async {
    final json = await _request(
      'POST',
      '/v1/empresas',
      accessToken: accessToken,
      body: {
        'razon_social': razonSocial.trim(),
        'pais': pais.trim(),
        if (correo != null && correo.trim().isNotEmpty) 'correo': correo.trim(),
        if (whatsapp != null && whatsapp.trim().isNotEmpty) 'whatsapp': whatsapp.trim(),
        if (contactoNombre != null && contactoNombre.trim().isNotEmpty)
          'contacto_nombre': contactoNombre.trim(),
        if (nit != null && nit.trim().isNotEmpty) 'nit': nit.trim(),
        if (ciudad != null && ciudad.trim().isNotEmpty) 'ciudad': ciudad.trim(),
        'origen': 'local',
      },
    );
    return EmpresaDetalle.fromJson(Map<String, dynamic>.from(json as Map));
  }

  Future<void> descartarEmpresa({
    required String accessToken,
    required String empresaId,
    required String motivo,
  }) async {
    await _request(
      'POST',
      '/v1/empresas/$empresaId/descartar',
      accessToken: accessToken,
      body: {'motivo': motivo.trim()},
    );
  }

  Future<void> limpiarSeguimiento({
    required String accessToken,
    required String empresaId,
  }) async {
    await _request(
      'POST',
      '/v1/empresas/$empresaId/limpiar-seguimiento',
      accessToken: accessToken,
    );
  }

  Future<List<StandDetalle>> listarStands(String accessToken) async {
    final json = await _request('GET', '/v1/stands', accessToken: accessToken);
    return _parseList(json, StandDetalle.fromJson);
  }

  Future<List<PaqueteDetalle>> listarPaquetes(String accessToken) async {
    final json = await _request('GET', '/v1/paquetes', accessToken: accessToken);
    return _parseList(json, PaqueteDetalle.fromJson);
  }

  Future<List<OperacionDetalle>> listarOperaciones(
    String accessToken, {
    String? fase,
  }) async {
    final json = await _request(
      'GET',
      '/v1/operaciones',
      accessToken: accessToken,
      query: fase == null ? null : {'fase': fase},
    );
    return _parseList(json, OperacionDetalle.fromJson);
  }

  Future<OperacionDetalle> iniciarNegociacion({
    required String accessToken,
    required String empresaId,
    required List<Map<String, String?>> stands,
    String? formaPago,
    String? descuentoPct,
    String? contactoNombre,
    String? contactoCargo,
    String? montoPrimeraCuota,
    String? fechaCompromisoSaldo,
    String? idempotencyKey,
  }) async {
    final json = await _request(
      'POST',
      '/v1/operaciones',
      accessToken: accessToken,
      idempotencyKey: idempotencyKey,
      body: {
        'empresa_id': empresaId,
        'stands': stands,
        'origen': 'local',
        'forma_pago': formaPago,
        if (descuentoPct != null && descuentoPct.trim().isNotEmpty)
          'descuento_pct': descuentoPct.trim(),
        if (contactoNombre != null && contactoNombre.trim().isNotEmpty)
          'contacto_nombre': contactoNombre.trim(),
        if (contactoCargo != null && contactoCargo.trim().isNotEmpty)
          'contacto_cargo': contactoCargo.trim(),
        if (montoPrimeraCuota != null && montoPrimeraCuota.trim().isNotEmpty)
          'monto_primera_cuota': montoPrimeraCuota.trim(),
        if (fechaCompromisoSaldo != null && fechaCompromisoSaldo.trim().isNotEmpty)
          'fecha_compromiso_saldo': fechaCompromisoSaldo.trim(),
      },
    );
    return OperacionDetalle.fromJson(Map<String, dynamic>.from(json as Map));
  }

  Future<OperacionDetalle> extenderOperacion({
    required String accessToken,
    required String operacionId,
    String? motivo,
  }) async {
    final json = await _request(
      'POST',
      '/v1/operaciones/$operacionId/extender',
      accessToken: accessToken,
      body: motivo == null || motivo.trim().isEmpty
          ? null
          : {'motivo': motivo.trim()},
    );
    return OperacionDetalle.fromJson(Map<String, dynamic>.from(json as Map));
  }

  Future<OperacionDetalle> cancelarOperacion({
    required String accessToken,
    required String operacionId,
    required String motivo,
  }) async {
    final json = await _request(
      'POST',
      '/v1/operaciones/$operacionId/cancelar',
      accessToken: accessToken,
      body: {'motivo': motivo.trim()},
    );
    return OperacionDetalle.fromJson(Map<String, dynamic>.from(json as Map));
  }

  Future<OperacionDetalle> cambiarStand({
    required String accessToken,
    required String operacionId,
    required String standActualId,
    required String standNuevoId,
    String? motivo,
  }) async {
    final json = await _request(
      'POST',
      '/v1/operaciones/$operacionId/cambiar-stand',
      accessToken: accessToken,
      body: {
        'stand_actual_id': standActualId,
        'stand_nuevo_id': standNuevoId,
        if (motivo != null && motivo.trim().isNotEmpty) 'motivo': motivo.trim(),
      },
    );
    return OperacionDetalle.fromJson(Map<String, dynamic>.from(json as Map));
  }

  Future<List<PagoDetalle>> listarPagos({
    required String accessToken,
    required String operacionId,
  }) async {
    final json = await _request(
      'GET',
      '/v1/operaciones/$operacionId/pagos',
      accessToken: accessToken,
    );
    return _parseList(json, PagoDetalle.fromJson);
  }

  Future<SaldoOperacion> saldoOperacion({
    required String accessToken,
    required String operacionId,
  }) async {
    final json = await _request(
      'GET',
      '/v1/operaciones/$operacionId/saldo',
      accessToken: accessToken,
    );
    return SaldoOperacion.fromJson(Map<String, dynamic>.from(json as Map));
  }

  Future<PagoDetalle> registrarPago({
    required String accessToken,
    required String operacionId,
    required String monto,
    required String moneda,
    required String numeroTransaccion,
    String? formaPago,
    String? cuentaPagoId,
    String? comprobanteId,
    required String idempotencyKey,
  }) async {
    final json = await _request(
      'POST',
      '/v1/operaciones/$operacionId/pagos',
      accessToken: accessToken,
      idempotencyKey: idempotencyKey,
      body: {
        'monto': monto.trim(),
        'moneda': moneda,
        'numero_transaccion': numeroTransaccion.trim(),
        'forma_pago': formaPago,
        'cuenta_pago_id': cuentaPagoId,
        'comprobante_id': comprobanteId,
      },
    );
    return PagoDetalle.fromJson(Map<String, dynamic>.from(json as Map));
  }

  /// Documento con el detalle de la negociación (stands, montos, cuotas y fechas).
  Future<void> generarDocumentoNegociacion({
    required String accessToken,
    required String operacionId,
  }) async {
    await _request(
      'POST',
      '/v1/operaciones/$operacionId/documento-negociacion',
      accessToken: accessToken,
    );
  }

  /// Porcentaje máximo de descuento que el Admin permite a los ejecutivos (docs/07).
  Future<String> descuentoPermitido({required String accessToken}) async {
    final json = await _request(
      'GET',
      '/v1/descuento-permitido',
      accessToken: accessToken,
    );
    return '${(json as Map)['descuento_max_pct'] ?? '0'}';
  }

  /// Sube un comprobante (PDF/JPG/PNG ≤ 5 MB, RNF-10) a `POST /v1/archivos` y
  /// devuelve el id del archivo para adjuntarlo al pago (RF-36).
  Future<String> subirArchivo({
    required String accessToken,
    required String ruta,
    required String nombre,
  }) async {
    final archivo = File(ruta);
    if (!await archivo.exists()) {
      throw const ApiException(
        statusCode: 0,
        codigo: 'archivo_no_encontrado',
        mensaje: 'El comprobante ya no está en el teléfono. Vuelve a adjuntarlo.',
      );
    }
    final bytes = await archivo.readAsBytes();
    final limite = 5 * 1024 * 1024;
    if (bytes.length > limite) {
      throw const ApiException(
        statusCode: 0,
        codigo: 'archivo_muy_grande',
        mensaje: 'El comprobante supera 5 MB. Usa una foto más ligera o un PDF comprimido.',
      );
    }
    final limiteFecha = DateTime.now().millisecondsSinceEpoch;
    final frontera = '----expoinco$limiteFecha';
    final tipoMime = switch (nombre.split('.').last.toLowerCase()) {
      'pdf' => 'application/pdf',
      'png' => 'image/png',
      _ => 'image/jpeg',
    };
    final cuerpo = BytesBuilder();
    void escribir(String texto) => cuerpo.add(utf8.encode(texto));
    escribir('--$frontera\r\n');
    escribir('Content-Disposition: form-data; name="archivo"; filename="$nombre"\r\n');
    escribir('Content-Type: $tipoMime\r\n\r\n');
    cuerpo.add(bytes);
    escribir('\r\n--$frontera--\r\n');
    final datos = cuerpo.toBytes();

    final uri = Uri.parse('$_baseUrl/v1/archivos');
    final client = HttpClient()..connectionTimeout = const Duration(seconds: 12);
    try {
      final request = await client.postUrl(uri).timeout(const Duration(seconds: 20));
      request.headers.set(HttpHeaders.authorizationHeader, 'Bearer $accessToken');
      request.headers.set(
        HttpHeaders.contentTypeHeader,
        'multipart/form-data; boundary=$frontera',
      );
      request.contentLength = datos.length;
      request.add(datos);
      final response = await request.close().timeout(const Duration(seconds: 40));
      final text = await response.transform(utf8.decoder).join();
      if (response.statusCode >= 200 && response.statusCode < 300) {
        final parsed = jsonDecode(text);
        if (parsed is Map && parsed['id'] != null) return parsed['id'].toString();
      }
      String mensaje = 'No se pudo subir el comprobante (${response.statusCode}).';
      try {
        final parsed = jsonDecode(text);
        if (parsed is Map && parsed['mensaje'] != null) mensaje = parsed['mensaje'].toString();
      } catch (_) {}
      throw ApiException(statusCode: response.statusCode, codigo: 'subida_fallida', mensaje: mensaje);
    } on SocketException {
      throw const ApiException(
        statusCode: 0,
        codigo: 'sin_conexion',
        mensaje: 'No hay conexión: el comprobante se adjunta cuando vuelva el internet.',
      );
    } finally {
      client.close(force: true);
    }
  }

  /// Crea un enlace temporal público para compartir un documento (RF-56, docs/09).
  Future<EnlaceCreado> crearEnlaceTemporal({
    required String accessToken,
    required String tipo,
    required String recurso,
    int validezHoras = 72,
  }) async {
    final json = await _request(
      'POST',
      '/v1/enlaces',
      accessToken: accessToken,
      body: {'tipo': tipo, 'recurso': recurso, 'validez_horas': validezHoras},
    );
    return EnlaceCreado.fromJson(Map<String, dynamic>.from(json as Map));
  }

  Future<List<PlantillaItem>> listarPlantillas(String accessToken) async {
    final json = await _request('GET', '/v1/plantillas', accessToken: accessToken);
    return _parseList(json, PlantillaItem.fromJson);
  }

  Future<List<DocumentoGenerado>> documentosEmpresa({
    required String accessToken,
    required String empresaId,
  }) async {
    final json = await _request(
      'GET',
      '/v1/empresas/$empresaId/documentos',
      accessToken: accessToken,
    );
    return _parseList(json, DocumentoGenerado.fromJson);
  }

  Future<DocumentoGenerado> generarDocumento({
    required String accessToken,
    required String plantillaVersionId,
    required String empresaId,
    String? operacionId,
    String pagina = 'letter',
  }) async {
    final json = await _request(
      'POST',
      '/v1/documentos',
      accessToken: accessToken,
      body: {
        'plantilla_version_id': plantillaVersionId,
        'empresa_id': empresaId,
        'operacion_id': operacionId,
        'pagina': pagina,
      },
    );
    return DocumentoGenerado.fromJson(Map<String, dynamic>.from(json as Map));
  }

  Future<MisReportes> misReportes(String accessToken) async {
    final json = await _request('GET', '/v1/mis-reportes', accessToken: accessToken);
    return MisReportes.fromJson(Map<String, dynamic>.from(json as Map));
  }

  Future<String> exportarMisVentasCsv(String accessToken) async {
    final json = await _request(
      'GET',
      '/v1/mis-reportes/exportar',
      accessToken: accessToken,
      rawText: true,
    );
    return (json ?? '').toString();
  }

  // -------------------- A3 CHATBOT (RF-24, RF-25, RF-52 a RF-55) --------------------

  /// Reglas obligatorias, conocimiento oficial y guiones con datos en vivo (docs/08).
  Future<ContextoChatbot> chatbotContexto(String accessToken) async {
    final json = await _request('GET', '/v1/chatbot/contexto', accessToken: accessToken);
    return ContextoChatbot.fromJson(Map<String, dynamic>.from(json as Map));
  }

  /// Lee o pide el código de constancia; nunca envía imágenes ni PDF (RF-54, RF-55).
  Future<ConsultaChatbotRespuesta> chatbotConsulta({
    required String accessToken,
    required String telefono,
    String tipo = 'texto',
    String? texto,
  }) async {
    final json = await _request(
      'POST',
      '/v1/chatbot/consulta',
      accessToken: accessToken,
      body: {
        'telefono': telefono,
        'tipo': tipo,
        'texto': ?texto,
      },
    );
    return ConsultaChatbotRespuesta.fromJson(Map<String, dynamic>.from(json as Map));
  }

  /// Elegir pago: negociación con precio congelado, cuentas y enlaces (RF-52).
  Future<PagoChatbotRespuesta> chatbotPago({
    required String accessToken,
    required String codigo,
    required String telefono,
    required String formaPago,
  }) async {
    final json = await _request(
      'POST',
      '/v1/chatbot/pago',
      accessToken: accessToken,
      body: {'codigo': codigo, 'telefono': telefono, 'forma_pago': formaPago},
    );
    return PagoChatbotRespuesta.fromJson(Map<String, dynamic>.from(json as Map));
  }

  /// Enlace de propuesta solo con plantilla oficial publicada (RF-53).
  Future<PropuestaChatbotRespuesta> chatbotPropuesta({
    required String accessToken,
    required String empresaId,
  }) async {
    final json = await _request(
      'POST',
      '/v1/chatbot/propuesta',
      accessToken: accessToken,
      body: {'empresa_id': empresaId},
    );
    return PropuestaChatbotRespuesta.fromJson(Map<String, dynamic>.from(json as Map));
  }

  /// Cliente que escribe directo (docs/05 §4): duplicados y cartera.
  Future<EmpresaDirectaRespuesta> chatbotEmpresa({
    required String accessToken,
    required String razonSocial,
    required String whatsapp,
    required String pais,
    String? correo,
    String? contactoNombre,
  }) async {
    final json = await _request(
      'POST',
      '/v1/chatbot/empresa',
      accessToken: accessToken,
      body: {
        'razon_social': razonSocial.trim(),
        'whatsapp': whatsapp.trim(),
        'pais': pais.trim(),
        if (correo != null && correo.trim().isNotEmpty) 'correo': correo.trim(),
        if (contactoNombre != null && contactoNombre.trim().isNotEmpty)
          'contacto_nombre': contactoNombre.trim(),
        'origen': 'whatsapp',
      },
    );
    return EmpresaDirectaRespuesta.fromJson(Map<String, dynamic>.from(json as Map));
  }

  /// Derivación: avisa al ejecutivo y devuelve la pausa configurable (docs/08).
  Future<DerivarRespuesta> chatbotDerivar({
    required String accessToken,
    String? motivo,
    String? empresaId,
  }) async {
    final json = await _request(
      'POST',
      '/v1/chatbot/derivar',
      accessToken: accessToken,
      body: {
        if (motivo != null && motivo.trim().isNotEmpty) 'motivo': motivo.trim(),
        if (empresaId != null && empresaId.isNotEmpty) 'empresa_id': empresaId,
      },
    );
    return DerivarRespuesta.fromJson(Map<String, dynamic>.from(json as Map));
  }

  /// Sube la cola de conversaciones de empresas registradas (docs/04, docs/08).
  Future<Map<String, Object?>> subirConversaciones({
    required String accessToken,
    required List<ConversacionPendiente> conversaciones,
  }) async {
    final json = await _request(
      'POST',
      '/v1/conversaciones',
      accessToken: accessToken,
      body: {
        'conversaciones': conversaciones.map((c) => c.toApiJson()).toList(),
      },
    );
    return json is Map ? Map<String, Object?>.from(json) : <String, Object?>{};
  }

  /// Reglas, conocimientos, estrategia y planes propios del ejecutivo (RF-25, RF-33).
  Future<List<PerfilIARegistro>> verPerfilIA(String accessToken) async {
    final json = await _request('GET', '/v1/perfil-ia', accessToken: accessToken);
    return _parseList(json, PerfilIARegistro.fromJson);
  }

  Future<PerfilIARegistro> guardarPerfilIA({
    required String accessToken,
    required String tipo,
    required Map<String, Object?> contenido,
  }) async {
    final json = await _request(
      'PUT',
      '/v1/perfil-ia/$tipo',
      accessToken: accessToken,
      body: {'contenido': contenido},
    );
    return PerfilIARegistro.fromJson(Map<String, dynamic>.from(json as Map));
  }

  // -------------------- A4 AGENTE DE IA (RF-27, RF-31, RF-32, RF-37, RF-43, RF-58, RF-60) ----

  /// Bandeja de acciones del agente (propuesta, aprobada, ejecutada…).
  Future<List<AccionAgenteItem>> agenteAcciones(String accessToken, {String? estado}) async {
    final json = await _request(
      'GET',
      '/v1/agente/acciones',
      accessToken: accessToken,
      query: estado == null ? null : {'estado': estado},
    );
    return _parseList(json, AccionAgenteItem.fromJson);
  }

  /// Lista base de acciones para una empresa nueva, sin IA (RF-58).
  Future<EstrategiaEmpresaResultado> prepararEstrategiaEmpresa({
    required String accessToken,
    required String empresaId,
  }) async {
    final json = await _request(
      'POST',
      '/v1/agente/acciones/estrategia/$empresaId',
      accessToken: accessToken,
    );
    return EstrategiaEmpresaResultado.fromJson(Map<String, dynamic>.from(json as Map));
  }

  /// Revisión de cartera: deja preparada la acción que corresponde (RF-43, RF-60).
  Future<RevisionCarteraResultado> revisarCartera(String accessToken) async {
    final json = await _request(
      'POST',
      '/v1/agente/acciones/revision-cartera',
      accessToken: accessToken,
    );
    return RevisionCarteraResultado.fromJson(Map<String, dynamic>.from(json as Map));
  }

  Future<AccionAgenteItem> aprobarAccion({
    required String accessToken,
    required String accionId,
  }) async {
    final json = await _request(
      'POST',
      '/v1/agente/acciones/$accionId/aprobar',
      accessToken: accessToken,
    );
    return AccionAgenteItem.fromJson(Map<String, dynamic>.from(json as Map));
  }

  Future<AccionAgenteItem> descartarAccion({
    required String accessToken,
    required String accionId,
  }) async {
    final json = await _request(
      'POST',
      '/v1/agente/acciones/$accionId/descartar',
      accessToken: accessToken,
    );
    return AccionAgenteItem.fromJson(Map<String, dynamic>.from(json as Map));
  }

  /// Marca la acción como ejecutada; la API rechaza ejecutarla dos veces (RNF-11).
  Future<AccionAgenteItem> marcarAccionEjecutada({
    required String accessToken,
    required String accionId,
    String? resultado,
  }) async {
    final json = await _request(
      'POST',
      '/v1/agente/acciones/$accionId/ejecutada',
      accessToken: accessToken,
      body: {'resultado': ?resultado},
    );
    return AccionAgenteItem.fromJson(Map<String, dynamic>.from(json as Map));
  }

  /// El agente propone la nutrición si corresponde (docs/09: 7 días, máx. 3).
  Future<Map<String, Object?>> proponerNutricion({
    required String accessToken,
    required String empresaId,
  }) async {
    final json = await _request(
      'POST',
      '/v1/agente/nutricion/$empresaId/proponer',
      accessToken: accessToken,
    );
    return json is Map ? Map<String, Object?>.from(json) : <String, Object?>{};
  }

  /// Envío MANUAL de la nutrición por el buzón de EMC (RF-31, RF-59).
  Future<Map<String, Object?>> enviarNutricion({
    required String accessToken,
    required String empresaId,
  }) async {
    final json = await _request(
      'POST',
      '/v1/agente/nutricion/$empresaId/enviar',
      accessToken: accessToken,
    );
    return json is Map ? Map<String, Object?>.from(json) : <String, Object?>{};
  }

  /// Texto y enlace wa.me del recordatorio; lo envía el ejecutivo (RF-31).
  Future<RecordatorioWhatsapp> prepararRecordatorio({
    required String accessToken,
    required String empresaId,
  }) async {
    final json = await _request(
      'POST',
      '/v1/agente/recordatorio/$empresaId',
      accessToken: accessToken,
    );
    return RecordatorioWhatsapp.fromJson(Map<String, dynamic>.from(json as Map));
  }

  /// Correo de texto plano desde plantilla publicada, por el buzón de EMC (RF-57, RF-59).
  Future<Map<String, Object?>> enviarCorreoPlantilla({
    required String accessToken,
    required String empresaId,
    required String plantillaVersionId,
  }) async {
    final json = await _request(
      'POST',
      '/v1/correos/enviar',
      accessToken: accessToken,
      body: {'empresa_id': empresaId, 'plantilla_version_id': plantillaVersionId},
    );
    return json is Map ? Map<String, Object?>.from(json) : <String, Object?>{};
  }

  /// Envío manual de un PDF generado por el buzón de EMC (RF-21, RF-30).
  Future<Map<String, Object?>> enviarDocumentoPorCorreo({
    required String accessToken,
    required String documentoId,
    String? destinatario,
    String? asunto,
  }) async {
    final json = await _request(
      'POST',
      '/v1/documentos/$documentoId/enviar',
      accessToken: accessToken,
      body: {
        'destinatario': ?destinatario,
        'asunto': ?asunto,
      },
    );
    return json is Map ? Map<String, Object?>.from(json) : <String, Object?>{};
  }

  // -------------------- Notificaciones (RF-27) --------------------

  Future<List<NotificacionDetalle>> notificaciones(
    String accessToken, {
    bool soloNoLeidas = false,
  }) async {
    final json = await _request(
      'GET',
      '/v1/notificaciones',
      accessToken: accessToken,
      query: soloNoLeidas ? {'solo_no_leidas': 'true'} : null,
    );
    return _parseList(json, NotificacionDetalle.fromJson);
  }

  Future<int> contadorNotificaciones(String accessToken) async {
    final json = await _request('GET', '/v1/notificaciones/contador', accessToken: accessToken);
    if (json is Map) {
      final total = json['no_leidas'] ?? json['total'] ?? json['contador'];
      if (total is num) return total.toInt();
    }
    return 0;
  }

  Future<void> marcarNotificacionLeida({
    required String accessToken,
    required String notificacionId,
  }) async {
    await _request(
      'POST',
      '/v1/notificaciones/$notificacionId/leida',
      accessToken: accessToken,
    );
  }

  Future<void> marcarTodasNotificacionesLeidas(String accessToken) async {
    await _request('POST', '/v1/notificaciones/leer-todas', accessToken: accessToken);
  }

  // -------------------- A5: mi perfil (docs/03 §3) --------------------

  Future<PerfilEjecutivo> verMiPerfil(String accessToken) async {
    final json = await _request('GET', '/v1/perfil', accessToken: accessToken);
    return PerfilEjecutivo.fromJson(Map<String, dynamic>.from(json as Map));
  }

  Future<PerfilEjecutivo> editarMiPerfil({
    required String accessToken,
    String? nombre,
    String? apellido,
    String? experiencia,
    String? metaMonto,
    int? metaVentas,
    String? direccion,
  }) async {
    final json = await _request(
      'PATCH',
      '/v1/perfil',
      accessToken: accessToken,
      body: {
        'nombre': ?nombre,
        'apellido': ?apellido,
        'experiencia': ?experiencia,
        'meta_monto': ?metaMonto,
        'meta_ventas': ?metaVentas,
        'direccion': ?direccion,
      },
    );
    return PerfilEjecutivo.fromJson(Map<String, dynamic>.from(json as Map));
  }

  List<T> _parseList<T>(Object? raw, T Function(Map<String, dynamic>) builder) {
    if (raw is! List) return const [];
    return raw
        .whereType<Map>()
        .map((item) => builder(Map<String, dynamic>.from(item)))
        .toList();
  }

  Future<Object?> _request(
    String method,
    String path, {
    String? accessToken,
    String? idempotencyKey,
    Map<String, String>? query,
    Map<String, Object?>? body,
    bool rawText = false,
  }) async {
    final baseUri = Uri.parse('$_baseUrl$path');
    final uri = query == null ? baseUri : baseUri.replace(queryParameters: query);

    final client = HttpClient()..connectionTimeout = const Duration(seconds: 12);
    try {
      final request = await client
          .openUrl(method, uri)
          .timeout(const Duration(seconds: 15));
      request.headers.set(
        HttpHeaders.acceptHeader,
        rawText ? 'text/csv, text/plain' : 'application/json',
      );
      if (accessToken != null && accessToken.isNotEmpty) {
        request.headers.set(HttpHeaders.authorizationHeader, 'Bearer $accessToken');
      }
      if (idempotencyKey != null && idempotencyKey.isNotEmpty) {
        request.headers.set('Idempotency-Key', idempotencyKey);
      }
      if (body != null) {
        final encoded = utf8.encode(jsonEncode(body));
        request.headers.contentType = ContentType.json;
        request.contentLength = encoded.length;
        request.add(encoded);
      }

      final response = await request.close().timeout(const Duration(seconds: 15));
      final text = await response.transform(utf8.decoder).join();

      if (response.statusCode >= 200 && response.statusCode < 300) {
        if (response.statusCode == 204 || text.trim().isEmpty) return null;
        return rawText ? text : jsonDecode(text);
      }

      String codigo = 'error_http';
      String mensaje = 'Error del servidor (${response.statusCode}).';
      if (text.trim().isNotEmpty) {
        try {
          final parsed = jsonDecode(text);
          if (parsed is Map) {
            codigo = (parsed['codigo'] ?? codigo).toString();
            mensaje = (parsed['mensaje'] ?? parsed['detail'] ?? mensaje).toString();
          }
        } catch (_) {}
      }
      throw ApiException(
        statusCode: response.statusCode,
        codigo: codigo,
        mensaje: mensaje,
      );
    } on ApiException {
      rethrow;
    } on TimeoutException {
      throw const ApiException(
        statusCode: 0,
        codigo: 'timeout',
        mensaje: 'La API tardó demasiado en responder. Verifica tu conexión.',
      );
    } on SocketException {
      throw const ApiException(
        statusCode: 0,
        codigo: 'sin_conexion',
        mensaje: 'No se pudo conectar con la API. Revisa tu red o la dirección del servidor.',
      );
    } on FormatException {
      throw const ApiException(
        statusCode: 0,
        codigo: 'respuesta_invalida',
        mensaje: 'La respuesta del servidor no es válida.',
      );
    } finally {
      client.close(force: true);
    }
  }
}
