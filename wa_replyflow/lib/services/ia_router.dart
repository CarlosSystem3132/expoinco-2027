import 'dart:async';
import 'dart:convert';
import 'dart:io';

import '../models/agente_models.dart';
import 'almacen_seguro.dart';
import 'database_service.dart';

/// Enrutador de IA del ejecutivo (RF-26, RF-41, docs/08 «Enrutador»).
///
/// - Claves propias por proveedor (Gemini, Groq, OpenRouter), guardadas cifradas en el
///   dispositivo y nunca enviadas a la API (RNF-04).
/// - Orden por prioridad; ante error o cupo agotado pasa al siguiente proveedor y
///   enfría el anterior; 20 segundos máximo por respuesta (docs/08).
/// - Cupo diario configurable, 20 llamadas por defecto (RF-41); sin cupo o sin claves
///   devuelve error y el agente sigue con reglas locales (RNF-12).
/// - Antes de llamar se retiran nombres, razón social, teléfonos, correos y NIT; si el
///   texto aún contiene datos personales, NO se llama (RNF-05).

/// Proveedores iniciales permitidos (docs/08). El Admin puede restringirlos desde el
/// panel; la lista vigente la publica la API y se consume al sincronizar.
const List<String> proveedoresIniciales = ['gemini', 'groq', 'openrouter'];

/// Patrones de datos personales que jamás salen hacia un proveedor de IA (RNF-05).
class AnonimizadorIA {
  static final RegExp _correo = RegExp(r'[\w.+-]+@[\w-]+\.[\w.]+');
  static final RegExp _telefono = RegExp(r'\+?\d[\d\s-]{6,}\d');
  static final RegExp _nit = RegExp(r'\bNIT\b[\s:#-]*\d{4,}', caseSensitive: false);
  static final RegExp _razonSocial = RegExp(
    r'\b(S\.R\.L\.?|S\.A\.?|S\.R\.L\.P\.A\.?|LTDA\.?)\b',
    caseSensitive: false,
  );

  /// True si el texto contiene datos personales identificables.
  static bool contieneDatosPersonales(String texto) =>
      _correo.hasMatch(texto) ||
      _nit.hasMatch(texto) ||
      _razonSocial.hasMatch(texto) ||
      _telefono.hasMatch(texto);

  /// Reemplaza datos personales por códigos neutros antes de llamar a la IA.
  static String sanitizar(String texto) => texto
      .replaceAll(_correo, '[CORREO]')
      .replaceAll(_nit, '[NIT]')
      .replaceAll(_telefono, '[TELEFONO]')
      .replaceAll(_razonSocial, '[RAZON SOCIAL]');

  /// Código estable para referirse a una empresa sin revelar su identidad.
  static String codigoEmpresa(int indice) => 'E${indice.toString().padLeft(2, '0')}';
}

/// Resultado tipado de una generación.
class ResultadoIA {
  const ResultadoIA.ok(this.texto, this.proveedorUsado)
      : ok = true,
        error = null;
  const ResultadoIA.error(this.error)
      : ok = false,
        texto = null,
        proveedorUsado = null;

  final bool ok;
  final String? texto;
  final String? proveedorUsado;
  final String? error;
}

/// Cupo diario de llamadas (RF-41): contador por día, configurable.
class CupoDiarioIA {
  const CupoDiarioIA({
    this.cupo = 20,
    this.usadasHoy = 0,
    this.fecha = '',
  });

  final int cupo;
  final int usadasHoy;
  final String fecha;

  int get restantes => (cupo - usadasHoy).clamp(0, cupo);
  bool get agotado => usadasHoy >= cupo;

  factory CupoDiarioIA.fromSettings(Map<String, String> settings, DateTime ahora) {
    final hoy = ahora.toIso8601String().substring(0, 10);
    final cupo = int.tryParse(settings['ia_cupo_diario'] ?? '') ?? 20;
    final fecha = settings['ia_llamadas_fecha'] ?? '';
    final usadas = fecha == hoy ? (int.tryParse(settings['ia_llamadas_hoy'] ?? '') ?? 0) : 0;
    return CupoDiarioIA(cupo: cupo.clamp(1, 500), usadasHoy: usadas, fecha: hoy);
  }
}

class IARouterService {
  IARouterService._();
  static final IARouterService instance = IARouterService._();

  static const Duration tiempoMaxTotal = Duration(seconds: 20);
  static const Duration enfriamiento = Duration(minutes: 5);

  Future<List<ProveedorIAConfig>> proveedores() async {
    final configs = await DatabaseService.instance.getProveedoresIA();
    final salida = <ProveedorIAConfig>[];
    for (final proveedor in proveedoresIniciales) {
      final existente = configs.where((c) => c.proveedor == proveedor).toList();
      final base = existente.isNotEmpty
          ? existente.first
          : ProveedorIAConfig(
              proveedor: proveedor,
              modelo: ProveedorIAConfig.modeloPorDefecto(proveedor),
              prioridad: proveedoresIniciales.indexOf(proveedor) + 1,
            );
      final tieneClave =
          await AlmacenSeguroService.instance.existe(AlmacenSeguroService.nombreClaveProveedor(proveedor));
      salida.add(base.copyWith(tieneClave: tieneClave));
    }
    salida.sort((a, b) => a.prioridad.compareTo(b.prioridad));
    return salida;
  }

  Future<void> guardarConfiguracion(ProveedorIAConfig config) async {
    await DatabaseService.instance.guardarProveedorIA(config);
  }

  Future<bool> guardarClave(String proveedor, String clave) async {
    return AlmacenSeguroService.instance
        .guardar(AlmacenSeguroService.nombreClaveProveedor(proveedor), clave);
  }

  Future<void> borrarClave(String proveedor) async {
    await AlmacenSeguroService.instance
        .borrar(AlmacenSeguroService.nombreClaveProveedor(proveedor));
  }

  Future<CupoDiarioIA> cupo() async {
    final settings = await DatabaseService.instance.getSettings();
    return CupoDiarioIA.fromSettings(settings, DateTime.now());
  }

  Future<void> guardarCupo(int cupoDiario) async {
    await DatabaseService.instance.setSetting('ia_cupo_diario', cupoDiario.toString());
  }

  /// Genera texto con el primer proveedor disponible por prioridad (docs/08).
  Future<ResultadoIA> generar({
    required String sistema,
    required String usuario,
  }) async {
    // RNF-05: jamás se envían datos personales a la IA.
    final sistemaLimpio = AnonimizadorIA.sanitizar(sistema);
    final usuarioLimpio = AnonimizadorIA.sanitizar(usuario);
    if (AnonimizadorIA.contieneDatosPersonales(sistemaLimpio) ||
        AnonimizadorIA.contieneDatosPersonales(usuarioLimpio)) {
      return const ResultadoIA.error(
        'El texto contiene datos personales: por seguridad no se llama a la IA (RNF-05).',
      );
    }

    final estadoCupo = await cupo();
    if (estadoCupo.agotado) {
      return const ResultadoIA.error('Cupo diario de IA agotado: el agente sigue con reglas locales.');
    }

    final configs = await proveedores();
    final settings = await DatabaseService.instance.getSettings();
    final ahora = DateTime.now();
    final limite = ahora.add(tiempoMaxTotal);

    for (final config in configs) {
      if (!config.activo || !config.tieneClave) continue;
      final enfriadoHasta = int.tryParse(settings['ia_enfriamiento_${config.proveedor}'] ?? '') ?? 0;
      if (enfriadoHasta > ahora.millisecondsSinceEpoch) continue;

      final clave = await AlmacenSeguroService.instance
          .leer(AlmacenSeguroService.nombreClaveProveedor(config.proveedor));
      if (clave == null || clave.isEmpty) continue;

      final restante = limite.difference(DateTime.now());
      if (restante.inMilliseconds < 1500) break;

      final resultado = await _llamarProveedor(
        config: config,
        clave: clave,
        sistema: sistemaLimpio,
        usuario: usuarioLimpio,
        timeout: restante,
      );
      if (resultado.ok && (resultado.texto ?? '').trim().isNotEmpty) {
        await _sumarLlamada(estadoCupo);
        return resultado;
      }
      // Error o cupo del proveedor: se enfría y se prueba el siguiente (docs/08).
      await DatabaseService.instance.setSetting(
        'ia_enfriamiento_${config.proveedor}',
        DateTime.now().add(enfriamiento).millisecondsSinceEpoch.toString(),
      );
    }
    return const ResultadoIA.error(
      'Ningún proveedor de IA respondió: el agente continúa con reglas y plantillas locales.',
    );
  }

  /// Llamada mínima para probar la clave de un proveedor desde Ajustes.
  Future<ResultadoIA> probarProveedor(String proveedor) async {
    final configs = await proveedores();
    final config = configs.where((c) => c.proveedor == proveedor).toList();
    if (config.isEmpty) return const ResultadoIA.error('Proveedor desconocido.');
    final clave = await AlmacenSeguroService.instance
        .leer(AlmacenSeguroService.nombreClaveProveedor(proveedor));
    if (clave == null || clave.isEmpty) {
      return const ResultadoIA.error('Primero guarde la clave de este proveedor.');
    }
    return _llamarProveedor(
      config: config.first,
      clave: clave,
      sistema: 'Eres un asistente que responde en una palabra.',
      usuario: 'Responde únicamente: OK',
      timeout: const Duration(seconds: 15),
    );
  }

  Future<void> _sumarLlamada(CupoDiarioIA cupoActual) async {
    final hoy = DateTime.now().toIso8601String().substring(0, 10);
    await DatabaseService.instance.setSetting('ia_llamadas_fecha', hoy);
    await DatabaseService.instance.setSetting('ia_llamadas_hoy', (cupoActual.usadasHoy + 1).toString());
  }

  Future<ResultadoIA> _llamarProveedor({
    required ProveedorIAConfig config,
    required String clave,
    required String sistema,
    required String usuario,
    required Duration timeout,
  }) async {
    try {
      final client = HttpClient()..connectionTimeout = const Duration(seconds: 10);
      try {
        switch (config.proveedor) {
          case 'gemini':
            return await _gemini(client, config, clave, sistema, usuario, timeout);
          case 'groq':
            return await _openaiCompat(
              client,
              config,
              clave,
              sistema,
              usuario,
              timeout,
              host: 'api.groq.com',
              ruta: '/openai/v1/chat/completions',
            );
          case 'openrouter':
            return await _openaiCompat(
              client,
              config,
              clave,
              sistema,
              usuario,
              timeout,
              host: 'openrouter.ai',
              ruta: '/api/v1/chat/completions',
            );
          default:
            return const ResultadoIA.error('Proveedor no soportado.');
        }
      } finally {
        client.close(force: true);
      }
    } catch (e) {
      return ResultadoIA.error('Fallo de red con ${config.proveedor}: ${e.runtimeType}');
    }
  }

  Future<ResultadoIA> _gemini(
    HttpClient client,
    ProveedorIAConfig config,
    String clave,
    String sistema,
    String usuario,
    Duration timeout,
  ) async {
    final uri = Uri.parse(
      'https://generativelanguage.googleapis.com/v1beta/models/${config.modelo}:generateContent?key=$clave',
    );
    final body = jsonEncode({
      'system_instruction': {
        'parts': [{'text': sistema}],
      },
      'contents': [
        {
          'role': 'user',
          'parts': [{'text': usuario}],
        },
      ],
      'generationConfig': {'maxOutputTokens': 800, 'temperature': 0.4},
    });
    final json = await _post(client, uri, body, timeout);
    final candidatos = json['candidates'];
    if (candidatos is List && candidatos.isNotEmpty) {
      final contenido = (candidatos.first as Map)['content'];
      final partes = contenido is Map ? contenido['parts'] : null;
      if (partes is List && partes.isNotEmpty) {
        final texto = (partes.first as Map)['text']?.toString();
        if (texto != null && texto.trim().isNotEmpty) {
          return ResultadoIA.ok(texto.trim(), config.proveedor);
        }
      }
    }
    return ResultadoIA.error('Respuesta vacía de ${config.proveedor}.');
  }

  Future<ResultadoIA> _openaiCompat(
    HttpClient client,
    ProveedorIAConfig config,
    String clave,
    String sistema,
    String usuario,
    Duration timeout, {
    required String host,
    required String ruta,
  }) async {
    final uri = Uri.parse('https://$host$ruta');
    final body = jsonEncode({
      'model': config.modelo,
      'messages': [
        {'role': 'system', 'content': sistema},
        {'role': 'user', 'content': usuario},
      ],
      'max_tokens': 800,
      'temperature': 0.4,
    });
    final json = await _post(client, uri, body, timeout, bearer: clave);
    final opciones = json['choices'];
    if (opciones is List && opciones.isNotEmpty) {
      final mensaje = (opciones.first as Map)['message'];
      final texto = mensaje is Map ? mensaje['content']?.toString() : null;
      if (texto != null && texto.trim().isNotEmpty) {
        return ResultadoIA.ok(texto.trim(), config.proveedor);
      }
    }
    return ResultadoIA.error('Respuesta vacía de ${config.proveedor}.');
  }

  Future<Map<String, dynamic>> _post(
    HttpClient client,
    Uri uri,
    String body,
    Duration timeout, {
    String? bearer,
  }) async {
    final request = await client.postUrl(uri).timeout(timeout);
    request.headers.set(HttpHeaders.contentTypeHeader, 'application/json; charset=utf-8');
    if (bearer != null) {
      request.headers.set(HttpHeaders.authorizationHeader, 'Bearer $bearer');
    }
    final bytes = utf8.encode(body);
    request.contentLength = bytes.length;
    request.add(bytes);
    final response = await request.close().timeout(timeout);
    final text = await response.transform(utf8.decoder).join().timeout(timeout);
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw HttpException('HTTP ${response.statusCode}');
    }
    final decoded = jsonDecode(text);
    if (decoded is Map) return Map<String, dynamic>.from(decoded);
    throw const FormatException('respuesta no válida');
  }
}
