import 'dart:convert';

/// Modelos del Agente de IA del ejecutivo (fase A4 · RF-26, RF-27, RF-31, RF-32,
/// RF-37, RF-41, RF-43, RF-58, RF-60).

/// Catálogo cerrado de acciones (docs/08). La IA solo puede proponer de esta lista.
const List<String> catalogoCerradoAcciones = [
  'crear_tarea',
  'preparar_mensaje',
  'generar_documento',
  'enviar_correo',
  'programar_seguimiento',
  'avisar_ejecutivo',
  'sugerir_liberacion',
  'proponer_estrategia',
];

/// Tipos que el nivel «Automático» puede dejar aprobados (docs/08: solo tareas y avisos).
const Set<String> accionesAutomaticas = {'crear_tarea', 'avisar_ejecutivo'};

/// Niveles de autonomía del agente (RF-37); «Preparar» es el defecto.
const List<String> nivelesAutonomia = ['sugerir', 'preparar', 'automatico'];

String etiquetaNivel(String nivel) => switch (nivel) {
      'sugerir' => 'Sugerir (solo muestra)',
      'preparar' => 'Preparar (deja listo; tú apruebas)',
      'automatico' => 'Automático (solo tareas y avisos)',
      _ => nivel,
    };

String etiquetaTipoAccion(String tipo) => switch (tipo) {
      'crear_tarea' => 'Crear tarea',
      'preparar_mensaje' => 'Preparar mensaje',
      'generar_documento' => 'Generar documento',
      'enviar_correo' => 'Enviar correo',
      'programar_seguimiento' => 'Programar seguimiento',
      'avisar_ejecutivo' => 'Avisar al ejecutivo',
      'sugerir_liberacion' => 'Sugerir liberación',
      'proponer_estrategia' => 'Proponer estrategia',
      _ => tipo,
    };

String etiquetaEstadoAccion(String estado) => switch (estado) {
      'propuesta' => 'Propuesta',
      'aprobada' => 'Aprobada',
      'ejecutada' => 'Ejecutada',
      'descartada' => 'Descartada',
      'fallida' => 'Fallida',
      _ => estado,
    };

/// Acción preparada por el agente, tal como la devuelve `/v1/agente/acciones`.
class AccionAgenteItem {
  const AccionAgenteItem({
    required this.id,
    required this.tipo,
    required this.estado,
    required this.contenido,
    this.codigoReferencia,
    this.creadoEn,
  });

  final String id;
  final String tipo;
  final String estado;
  final String? codigoReferencia;
  final Map<String, dynamic> contenido;
  final String? creadoEn;

  bool get esInformativa => contenido['solo_informativa'] == true;
  String get motivo => (contenido['motivo'] ?? '').toString();
  String? get canal => contenido['canal']?.toString();
  String? get plantilla => contenido['plantilla']?.toString();
  String? get tarea => contenido['tarea']?.toString();

  /// Valida contra el catálogo cerrado antes de mostrar o ejecutar (docs/08).
  bool get enCatalogoCerrado => catalogoCerradoAcciones.contains(tipo);

  factory AccionAgenteItem.fromJson(Map<String, dynamic> json) => AccionAgenteItem(
        id: (json['id'] ?? '').toString(),
        tipo: (json['tipo'] ?? '').toString(),
        estado: (json['estado'] ?? '').toString(),
        codigoReferencia: json['codigo_referencia']?.toString(),
        contenido: json['contenido'] is Map
            ? Map<String, dynamic>.from(json['contenido'] as Map)
            : <String, dynamic>{},
        creadoEn: json['creado_en']?.toString(),
      );

  Map<String, Object?> toMap() => {
        'id': id,
        'tipo': tipo,
        'codigo_referencia': codigoReferencia,
        'estado': estado,
        'contenido_json': jsonEncode(contenido),
        'creado_en': creadoEn,
      };

  factory AccionAgenteItem.fromMap(Map<String, Object?> map) {
    Map<String, dynamic> contenido = {};
    try {
      final decoded = jsonDecode((map['contenido_json'] ?? '{}').toString());
      if (decoded is Map) contenido = Map<String, dynamic>.from(decoded);
    } catch (_) {}
    return AccionAgenteItem(
      id: (map['id'] ?? '').toString(),
      tipo: (map['tipo'] ?? '').toString(),
      codigoReferencia: map['codigo_referencia']?.toString(),
      estado: (map['estado'] ?? '').toString(),
      contenido: contenido,
      creadoEn: map['creado_en']?.toString(),
    );
  }
}

/// Estrategia personal del ejecutivo (RF-25, RF-32): se sincroniza vía `perfil_ia`
/// tipo «estrategia», privada entre sus dispositivos (RF-33).
class EstrategiaPersonal {
  const EstrategiaPersonal({
    this.nivelAutonomia = 'preparar',
    this.objetivos = '',
    this.publico = '',
    this.rubrosPrioritarios = const [],
    this.tono = 'cercano y profesional',
    this.oferta = '',
    this.canales = const ['correo', 'whatsapp'],
  });

  final String nivelAutonomia;
  final String objetivos;
  final String publico;
  final List<String> rubrosPrioritarios;
  final String tono;
  final String oferta;
  final List<String> canales;

  EstrategiaPersonal copyWith({
    String? nivelAutonomia,
    String? objetivos,
    String? publico,
    List<String>? rubrosPrioritarios,
    String? tono,
    String? oferta,
    List<String>? canales,
  }) {
    return EstrategiaPersonal(
      nivelAutonomia: nivelAutonomia ?? this.nivelAutonomia,
      objetivos: objetivos ?? this.objetivos,
      publico: publico ?? this.publico,
      rubrosPrioritarios: rubrosPrioritarios ?? this.rubrosPrioritarios,
      tono: tono ?? this.tono,
      oferta: oferta ?? this.oferta,
      canales: canales ?? this.canales,
    );
  }

  factory EstrategiaPersonal.fromContenido(Map<String, dynamic> json) {
    List<String> textos(Object? raw) =>
        raw is List ? raw.map((e) => e.toString()).toList() : const [];
    final nivel = (json['nivel_autonomia'] ?? 'preparar').toString();
    return EstrategiaPersonal(
      nivelAutonomia: nivelesAutonomia.contains(nivel) ? nivel : 'preparar',
      objetivos: (json['objetivos'] ?? '').toString(),
      publico: (json['publico'] ?? '').toString(),
      rubrosPrioritarios: textos(json['rubros_prioritarios']),
      tono: (json['tono'] ?? 'cercano y profesional').toString(),
      oferta: (json['oferta'] ?? '').toString(),
      canales: json['canales'] != null ? textos(json['canales']) : const ['correo', 'whatsapp'],
    );
  }

  Map<String, Object?> toContenido() => {
        'nivel_autonomia': nivelAutonomia,
        'objetivos': objetivos,
        'publico': publico,
        'rubros_prioritarios': rubrosPrioritarios,
        'tono': tono,
        'oferta': oferta,
        'canales': canales,
      };
}

/// Proveedor de IA configurado por el ejecutivo (RF-26). La clave se guarda cifrada
/// en el almacenamiento seguro del dispositivo y nunca llega a la API (RNF-04).
class ProveedorIAConfig {
  const ProveedorIAConfig({
    required this.proveedor,
    required this.modelo,
    this.prioridad = 1,
    this.activo = true,
    this.tieneClave = false,
  });

  final String proveedor; // gemini | groq | openrouter
  final String modelo;
  final int prioridad;
  final bool activo;
  final bool tieneClave;

  String get nombreVisible => switch (proveedor) {
        'gemini' => 'Gemini (Google)',
        'groq' => 'Groq',
        'openrouter' => 'OpenRouter',
        _ => proveedor,
      };

  static String modeloPorDefecto(String proveedor) => switch (proveedor) {
        'gemini' => 'gemini-2.0-flash',
        'groq' => 'llama-3.3-70b-versatile',
        'openrouter' => 'meta-llama/llama-3.3-70b-instruct',
        _ => '',
      };

  ProveedorIAConfig copyWith({String? modelo, int? prioridad, bool? activo, bool? tieneClave}) =>
      ProveedorIAConfig(
        proveedor: proveedor,
        modelo: modelo ?? this.modelo,
        prioridad: prioridad ?? this.prioridad,
        activo: activo ?? this.activo,
        tieneClave: tieneClave ?? this.tieneClave,
      );

  Map<String, Object?> toMap() => {
        'proveedor': proveedor,
        'modelo': modelo,
        'prioridad': prioridad,
        'activo': activo ? 1 : 0,
      };

  factory ProveedorIAConfig.fromMap(Map<String, Object?> map) => ProveedorIAConfig(
        proveedor: (map['proveedor'] ?? '').toString(),
        modelo: (map['modelo'] ?? '').toString(),
        prioridad: ((map['prioridad'] as num?) ?? 1).toInt(),
        activo: ((map['activo'] as num?) ?? 1) == 1,
      );
}

/// Plan o tarea guardada por el agente (perfil_ia tipos «plan» y «tarea», RF-33).
class PlanOTarea {
  const PlanOTarea({
    required this.id,
    required this.tipo, // plan | tarea
    required this.titulo,
    required this.texto,
    this.estado = 'pendiente', // pendiente | hecha | descartada
    this.fecha = '',
    this.updatedAt = 0,
  });

  final String id;
  final String tipo;
  final String titulo;
  final String texto;
  final String estado;
  final String fecha;
  final int updatedAt;

  PlanOTarea copyWith({String? estado, String? titulo, String? texto, int? updatedAt}) => PlanOTarea(
        id: id,
        tipo: tipo,
        titulo: titulo ?? this.titulo,
        texto: texto ?? this.texto,
        estado: estado ?? this.estado,
        fecha: fecha,
        updatedAt: updatedAt ?? this.updatedAt,
      );

  factory PlanOTarea.fromJson(Map<String, dynamic> json) => PlanOTarea(
        id: (json['id'] ?? '').toString(),
        tipo: (json['tipo'] ?? 'plan').toString(),
        titulo: (json['titulo'] ?? '').toString(),
        texto: (json['texto'] ?? '').toString(),
        estado: (json['estado'] ?? 'pendiente').toString(),
        fecha: (json['fecha'] ?? '').toString(),
      );

  Map<String, Object?> toJson() => {
        'id': id,
        'tipo': tipo,
        'titulo': titulo,
        'texto': texto,
        'estado': estado,
        'fecha': fecha,
      };

  Map<String, Object?> toMap() => {
        'id': id,
        'tipo': tipo,
        'titulo': titulo,
        'texto': texto,
        'estado': estado,
        'fecha': fecha,
        'updated_at': updatedAt,
      };

  factory PlanOTarea.fromMap(Map<String, Object?> map) => PlanOTarea(
        id: (map['id'] ?? '').toString(),
        tipo: (map['tipo'] ?? 'plan').toString(),
        titulo: (map['titulo'] ?? '').toString(),
        texto: (map['texto'] ?? '').toString(),
        estado: (map['estado'] ?? 'pendiente').toString(),
        fecha: (map['fecha'] ?? '').toString(),
        updatedAt: ((map['updated_at'] as num?) ?? 0).toInt(),
      );
}

/// Notificación completa del ejecutivo (RF-27), tal como la devuelve `/v1/notificaciones`.
class NotificacionDetalle {
  const NotificacionDetalle({
    required this.id,
    required this.tipo,
    required this.titulo,
    this.detalle,
    this.leida = false,
    this.recurso,
    this.creadoEn,
  });

  final String id;
  final String tipo;
  final String titulo;
  final String? detalle;
  final bool leida;
  final String? recurso;
  final String? creadoEn;

  NotificacionDetalle conLeida() => NotificacionDetalle(
        id: id,
        tipo: tipo,
        titulo: titulo,
        detalle: detalle,
        leida: true,
        recurso: recurso,
        creadoEn: creadoEn,
      );

  factory NotificacionDetalle.fromJson(Map<String, dynamic> json) => NotificacionDetalle(
        id: (json['id'] ?? '').toString(),
        tipo: (json['tipo'] ?? '').toString(),
        titulo: (json['titulo'] ?? '').toString(),
        detalle: json['detalle']?.toString(),
        leida: json['leida'] == true,
        recurso: json['recurso']?.toString(),
        creadoEn: json['creado_en']?.toString(),
      );
}

/// Resultado de `POST /v1/agente/acciones/revision-cartera` (RF-43, RF-60).
class RevisionCarteraResultado {
  const RevisionCarteraResultado({
    required this.empresasRevisadas,
    required this.accionesPreparadas,
    required this.fecha,
  });

  final int empresasRevisadas;
  final List<AccionAgenteItem> accionesPreparadas;
  final String fecha;

  factory RevisionCarteraResultado.fromJson(Map<String, dynamic> json) {
    final acciones = json['acciones_preparadas'];
    return RevisionCarteraResultado(
      empresasRevisadas: ((json['empresas_revisadas'] as num?) ?? 0).toInt(),
      accionesPreparadas: acciones is List
          ? acciones
              .whereType<Map>()
              .map((e) => AccionAgenteItem.fromJson(Map<String, dynamic>.from(e)))
              .toList()
          : const [],
      fecha: (json['fecha'] ?? '').toString(),
    );
  }
}

/// Resultado de `POST /v1/agente/acciones/estrategia/{empresa_id}` (RF-58).
class EstrategiaEmpresaResultado {
  const EstrategiaEmpresaResultado({required this.empresaId, required this.acciones});

  final String empresaId;
  final List<AccionAgenteItem> acciones;

  factory EstrategiaEmpresaResultado.fromJson(Map<String, dynamic> json) {
    final acciones = json['acciones_preparadas'];
    return EstrategiaEmpresaResultado(
      empresaId: (json['empresa_id'] ?? '').toString(),
      acciones: acciones is List
          ? acciones
              .whereType<Map>()
              .map((e) => AccionAgenteItem.fromJson(Map<String, dynamic>.from(e)))
              .toList()
          : const [],
    );
  }
}

/// Texto de recordatorio por WhatsApp preparado por la API (RF-31, docs/09).
class RecordatorioWhatsapp {
  const RecordatorioWhatsapp({
    required this.texto,
    required this.whatsappUrl,
    required this.numero,
    this.nota,
  });

  final String texto;
  final String whatsappUrl;
  final int numero;
  final String? nota;

  factory RecordatorioWhatsapp.fromJson(Map<String, dynamic> json) => RecordatorioWhatsapp(
        texto: (json['texto'] ?? '').toString(),
        whatsappUrl: (json['whatsapp_url'] ?? '').toString(),
        numero: ((json['numero'] as num?) ?? 1).toInt(),
        nota: json['nota']?.toString(),
      );
}
