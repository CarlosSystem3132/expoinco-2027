import 'dart:convert';

/// Modelos del ChatBot EXPOINCO (fase A3 · RF-24, RF-25, RF-52 a RF-55).

/// Texto oficial (regla obligatoria o conocimiento publicado por el Admin).
class TextoOficial {
  const TextoOficial({required this.titulo, required this.texto});

  final String titulo;
  final String texto;

  factory TextoOficial.fromJson(Map<String, dynamic> json) => TextoOficial(
        titulo: (json['titulo'] ?? '').toString(),
        texto: (json['texto'] ?? '').toString(),
      );

  Map<String, Object?> toJson() => {'titulo': titulo, 'texto': texto};
}

class GuionEvento {
  const GuionEvento({
    required this.nombre,
    required this.fechaInicio,
    required this.fechaFin,
    required this.lugar,
  });

  final String nombre;
  final String fechaInicio;
  final String fechaFin;
  final String lugar;

  factory GuionEvento.fromJson(Map<String, dynamic> json) => GuionEvento(
        nombre: (json['nombre'] ?? '').toString(),
        fechaInicio: (json['fecha_inicio'] ?? '').toString(),
        fechaFin: (json['fecha_fin'] ?? '').toString(),
        lugar: (json['lugar'] ?? '').toString(),
      );

  Map<String, Object?> toJson() => {
        'nombre': nombre,
        'fecha_inicio': fechaInicio,
        'fecha_fin': fechaFin,
        'lugar': lugar,
      };
}

class GuionStand {
  const GuionStand({required this.codigo, required this.sector, required this.areaM2});

  final String codigo;
  final String sector;
  final String areaM2;

  factory GuionStand.fromJson(Map<String, dynamic> json) => GuionStand(
        codigo: (json['codigo'] ?? '').toString(),
        sector: (json['sector'] ?? '').toString(),
        areaM2: (json['area_m2'] ?? '').toString(),
      );

  Map<String, Object?> toJson() => {'codigo': codigo, 'sector': sector, 'area_m2': areaM2};
}

class GuionPaquete {
  const GuionPaquete({
    required this.nombre,
    required this.precio,
    required this.standsIncluidos,
    required this.beneficios,
  });

  final String nombre;
  final String precio;
  final int standsIncluidos;
  final List<String> beneficios;

  factory GuionPaquete.fromJson(Map<String, dynamic> json) => GuionPaquete(
        nombre: (json['nombre'] ?? '').toString(),
        precio: (json['precio'] ?? '').toString(),
        standsIncluidos: ((json['stands_incluidos'] as num?) ?? 1).toInt(),
        beneficios: (json['beneficios'] as List?)?.map((e) => e.toString()).toList() ?? const [],
      );

  Map<String, Object?> toJson() => {
        'nombre': nombre,
        'precio': precio,
        'stands_incluidos': standsIncluidos,
        'beneficios': beneficios,
      };
}

class GuionPromocion {
  const GuionPromocion({required this.nombre, required this.tipo, required this.valor});

  final String nombre;
  final String tipo;
  final String valor;

  factory GuionPromocion.fromJson(Map<String, dynamic> json) => GuionPromocion(
        nombre: (json['nombre'] ?? '').toString(),
        tipo: (json['tipo'] ?? '').toString(),
        valor: (json['valor'] ?? '').toString(),
      );

  Map<String, Object?> toJson() => {'nombre': nombre, 'tipo': tipo, 'valor': valor};
}

/// Respuesta de `GET /v1/chatbot/contexto`: reglas obligatorias, conocimiento oficial
/// y guiones con datos en vivo (docs/08 «Orden de respuesta»).
class ContextoChatbot {
  const ContextoChatbot({
    this.reglasObligatorias = const [],
    this.conocimientoOficial = const [],
    this.evento,
    this.stands = const [],
    this.paquetes = const [],
    this.promociones = const [],
  });

  final List<TextoOficial> reglasObligatorias;
  final List<TextoOficial> conocimientoOficial;
  final GuionEvento? evento;
  final List<GuionStand> stands;
  final List<GuionPaquete> paquetes;
  final List<GuionPromocion> promociones;

  bool get estaVacio =>
      reglasObligatorias.isEmpty && conocimientoOficial.isEmpty && evento == null && paquetes.isEmpty;

  factory ContextoChatbot.fromJson(Map<String, dynamic> json) {
    List<T> parseList<T>(Object? raw, T Function(Map<String, dynamic>) builder) {
      if (raw is! List) return const [];
      return raw.whereType<Map>().map((e) => builder(Map<String, dynamic>.from(e))).toList();
    }

    final guiones = json['guiones'] is Map
        ? Map<String, dynamic>.from(json['guiones'] as Map)
        : const <String, dynamic>{};
    return ContextoChatbot(
      reglasObligatorias: parseList(json['reglas_obligatorias'], TextoOficial.fromJson),
      conocimientoOficial: parseList(json['conocimiento_oficial'], TextoOficial.fromJson),
      evento: guiones['evento'] is Map
          ? GuionEvento.fromJson(Map<String, dynamic>.from(guiones['evento'] as Map))
          : null,
      stands: parseList(guiones['stands'], GuionStand.fromJson),
      paquetes: parseList(guiones['paquetes'], GuionPaquete.fromJson),
      promociones: parseList(guiones['promociones'], GuionPromocion.fromJson),
    );
  }

  Map<String, Object?> toJson() => {
        'reglas_obligatorias': reglasObligatorias.map((e) => e.toJson()).toList(),
        'conocimiento_oficial': conocimientoOficial.map((e) => e.toJson()).toList(),
        'guiones': {
          if (evento != null) 'evento': evento!.toJson(),
          'stands': stands.map((e) => e.toJson()).toList(),
          'paquetes': paquetes.map((e) => e.toJson()).toList(),
          'promociones': promociones.map((e) => e.toJson()).toList(),
        },
      };

  String toRawJson() => jsonEncode(toJson());
}

/// Opción numerada que el ChatBot ofrece tras validar el código de constancia.
class OpcionChatbot {
  const OpcionChatbot({required this.id, required this.texto});

  final int id;
  final String texto;

  factory OpcionChatbot.fromJson(Map<String, dynamic> json) => OpcionChatbot(
        id: ((json['id'] as num?) ?? 0).toInt(),
        texto: (json['texto'] ?? '').toString(),
      );
}

/// Respuesta de `POST /v1/chatbot/consulta` (RF-54, RF-55).
class ConsultaChatbotRespuesta {
  const ConsultaChatbotRespuesta({
    required this.accion,
    required this.respuesta,
    this.codigo,
    this.empresa,
    this.stands = const [],
    this.estado,
    this.total,
    this.opciones = const [],
    this.avisoEnviado = false,
  });

  final String accion;
  final String respuesta;
  final String? codigo;
  final String? empresa;
  final List<String> stands;
  final String? estado;
  final String? total;
  final List<OpcionChatbot> opciones;
  final bool avisoEnviado;

  factory ConsultaChatbotRespuesta.fromJson(Map<String, dynamic> json) {
    List<String> textos(Object? raw) =>
        raw is List ? raw.map((e) => e.toString()).toList() : const [];
    final opciones = json['opciones'];
    return ConsultaChatbotRespuesta(
      accion: (json['accion'] ?? '').toString(),
      respuesta: (json['respuesta'] ?? '').toString(),
      codigo: json['codigo']?.toString(),
      empresa: json['empresa']?.toString(),
      stands: textos(json['stands']),
      estado: json['estado']?.toString(),
      total: json['total']?.toString(),
      opciones: opciones is List
          ? opciones
              .whereType<Map>()
              .map((e) => OpcionChatbot.fromJson(Map<String, dynamic>.from(e)))
              .toList()
          : const [],
      avisoEnviado: json['aviso_enviado'] == true,
    );
  }
}

/// Cuenta bancaria activa devuelta al elegir pago (RF-52).
class CuentaPagoTexto {
  const CuentaPagoTexto({
    required this.banco,
    required this.titular,
    required this.numero,
    required this.tipo,
    required this.moneda,
    this.instrucciones,
  });

  final String banco;
  final String titular;
  final String numero;
  final String tipo;
  final String moneda;
  final String? instrucciones;

  factory CuentaPagoTexto.fromJson(Map<String, dynamic> json) => CuentaPagoTexto(
        banco: (json['banco'] ?? '').toString(),
        titular: (json['titular'] ?? '').toString(),
        numero: (json['numero'] ?? '').toString(),
        tipo: (json['tipo'] ?? '').toString(),
        moneda: (json['moneda'] ?? '').toString(),
        instrucciones: json['instrucciones']?.toString(),
      );
}

/// Respuesta de `POST /v1/chatbot/pago` (RF-52): negociación congelada, cuentas y enlaces.
class PagoChatbotRespuesta {
  const PagoChatbotRespuesta({
    required this.codigo,
    required this.estado,
    required this.formaPago,
    required this.total,
    required this.precioCongelado,
    this.cuentas = const [],
    this.enlaceQr,
    this.enlaceModeloContrato,
    this.nota,
  });

  final String codigo;
  final String estado;
  final String formaPago;
  final String total;
  final bool precioCongelado;
  final List<CuentaPagoTexto> cuentas;
  final String? enlaceQr;
  final String? enlaceModeloContrato;
  final String? nota;

  factory PagoChatbotRespuesta.fromJson(Map<String, dynamic> json) {
    final cuentas = json['cuentas'];
    return PagoChatbotRespuesta(
      codigo: (json['codigo'] ?? '').toString(),
      estado: (json['estado'] ?? '').toString(),
      formaPago: (json['forma_pago'] ?? '').toString(),
      total: (json['total'] ?? '').toString(),
      precioCongelado: json['precio_congelado'] == true,
      cuentas: cuentas is List
          ? cuentas
              .whereType<Map>()
              .map((e) => CuentaPagoTexto.fromJson(Map<String, dynamic>.from(e)))
              .toList()
          : const [],
      enlaceQr: json['enlace_qr']?.toString(),
      enlaceModeloContrato: json['enlace_modelo_contrato']?.toString(),
      nota: json['nota']?.toString(),
    );
  }
}

/// Respuesta de `POST /v1/chatbot/propuesta` (RF-53).
class PropuestaChatbotRespuesta {
  const PropuestaChatbotRespuesta({
    required this.enlacePropuesta,
    required this.plantilla,
    this.preciosVigentes = const [],
  });

  final String enlacePropuesta;
  final String plantilla;
  final List<GuionPaquete> preciosVigentes;

  factory PropuestaChatbotRespuesta.fromJson(Map<String, dynamic> json) {
    final precios = json['precios_vigentes'];
    return PropuestaChatbotRespuesta(
      enlacePropuesta: (json['enlace_propuesta'] ?? '').toString(),
      plantilla: (json['plantilla'] ?? '').toString(),
      preciosVigentes: precios is List
          ? precios
              .whereType<Map>()
              .map((e) => GuionPaquete.fromJson(Map<String, dynamic>.from(e)))
              .toList()
          : const [],
    );
  }
}

/// Respuesta de `POST /v1/chatbot/empresa` (docs/05 §4).
class EmpresaDirectaRespuesta {
  const EmpresaDirectaRespuesta({
    required this.accion,
    required this.mensaje,
    this.empresaId,
    this.urlPlano,
  });

  final String accion;
  final String mensaje;
  final String? empresaId;
  final String? urlPlano;

  factory EmpresaDirectaRespuesta.fromJson(Map<String, dynamic> json) => EmpresaDirectaRespuesta(
        accion: (json['accion'] ?? '').toString(),
        mensaje: (json['mensaje'] ?? '').toString(),
        empresaId: json['empresa_id']?.toString(),
        urlPlano: json['url_plano']?.toString(),
      );
}

/// Respuesta de `POST /v1/chatbot/derivar` (docs/08 «Derivación»).
class DerivarRespuesta {
  const DerivarRespuesta({required this.derivado, required this.pausaHoras, this.pausaHasta, this.aviso});

  final bool derivado;
  final int pausaHoras;
  final String? pausaHasta;
  final String? aviso;

  factory DerivarRespuesta.fromJson(Map<String, dynamic> json) => DerivarRespuesta(
        derivado: json['derivado'] == true,
        pausaHoras: ((json['pausa_horas'] as num?) ?? 2).toInt(),
        pausaHasta: json['pausa_hasta']?.toString(),
        aviso: json['aviso']?.toString(),
      );
}

/// Mensaje de la cola local `conversaciones_pendientes` que se sube a `/v1/conversaciones`.
class ConversacionPendiente {
  const ConversacionPendiente({
    this.id,
    required this.empresaId,
    required this.direccion,
    required this.texto,
    required this.fecha,
    required this.respondidoPor,
    this.createdAt = 0,
  });

  final int? id;
  final String empresaId;
  final String direccion; // entrante | saliente
  final String texto;
  final String fecha; // ISO-8601 UTC
  final String respondidoPor; // regla | ia | humano
  final int createdAt;

  Map<String, Object?> toMap({bool includeId = true}) {
    final map = <String, Object?>{
      'empresa_id': empresaId,
      'direccion': direccion,
      'texto': texto,
      'fecha': fecha,
      'respondido_por': respondidoPor,
      'created_at': createdAt,
    };
    if (includeId && id != null) map['id'] = id;
    return map;
  }

  /// Forma que espera `POST /v1/conversaciones`.
  Map<String, Object?> toApiJson() => {
        'empresa_id': empresaId,
        'direccion': direccion,
        'texto': texto,
        'fecha': fecha,
        'respondido_por': respondidoPor,
      };

  factory ConversacionPendiente.fromMap(Map<String, Object?> map) => ConversacionPendiente(
        id: (map['id'] as num?)?.toInt(),
        empresaId: (map['empresa_id'] ?? '').toString(),
        direccion: (map['direccion'] ?? '').toString(),
        texto: (map['texto'] ?? '').toString(),
        fecha: (map['fecha'] ?? '').toString(),
        respondidoPor: (map['respondido_por'] ?? 'regla').toString(),
        createdAt: ((map['created_at'] as num?) ?? 0).toInt(),
      );
}

/// Conocimiento propio del ejecutivo (RF-25): privado, se sincroniza con `perfil_ia`.
class ConocimientoPropio {
  const ConocimientoPropio({
    required this.id,
    required this.titulo,
    required this.texto,
    this.activo = true,
    this.updatedAt = 0,
  });

  final String id;
  final String titulo;
  final String texto;
  final bool activo;
  final int updatedAt;

  Map<String, Object?> toMap() => {
        'id': id,
        'titulo': titulo,
        'texto': texto,
        'activo': activo ? 1 : 0,
        'updated_at': updatedAt,
      };

  Map<String, Object?> toJson() => {'id': id, 'titulo': titulo, 'texto': texto, 'activo': activo};

  factory ConocimientoPropio.fromMap(Map<String, Object?> map) => ConocimientoPropio(
        id: (map['id'] ?? '').toString(),
        titulo: (map['titulo'] ?? '').toString(),
        texto: (map['texto'] ?? '').toString(),
        activo: ((map['activo'] as num?) ?? 1) == 1,
        updatedAt: ((map['updated_at'] as num?) ?? 0).toInt(),
      );

  factory ConocimientoPropio.fromJson(Map<String, dynamic> json) => ConocimientoPropio(
        id: (json['id'] ?? '').toString(),
        titulo: (json['titulo'] ?? '').toString(),
        texto: (json['texto'] ?? '').toString(),
        activo: json['activo'] != false,
      );
}

/// Registro de `perfil_ia` devuelto por `GET /v1/perfil-ia` (RF-33, RF-58).
class PerfilIARegistro {
  const PerfilIARegistro({
    required this.id,
    required this.tipo,
    required this.contenido,
    required this.estado,
    required this.version,
  });

  final String id;
  final String tipo;
  final Map<String, dynamic> contenido;
  final String estado;
  final int version;

  factory PerfilIARegistro.fromJson(Map<String, dynamic> json) => PerfilIARegistro(
        id: (json['id'] ?? '').toString(),
        tipo: (json['tipo'] ?? '').toString(),
        contenido: json['contenido'] is Map
            ? Map<String, dynamic>.from(json['contenido'] as Map)
            : <String, dynamic>{},
        estado: (json['estado'] ?? '').toString(),
        version: ((json['version'] as num?) ?? 1).toInt(),
      );
}
