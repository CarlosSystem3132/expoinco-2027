import 'dart:async';
import 'dart:convert';
import 'dart:io';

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
      },
    );
    return PagoDetalle.fromJson(Map<String, dynamic>.from(json as Map));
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
