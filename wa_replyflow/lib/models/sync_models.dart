import 'dart:convert';

/// Perfil de usuario devuelto por `/v1/auth/login` y `/v1/auth/yo`.
class UserProfile {
  const UserProfile({
    required this.id,
    required this.correo,
    required this.rol,
    required this.whatsapp,
    this.nombre,
    this.apellido,
    this.debeCambiarPassword = false,
  });

  final String id;
  final String correo;
  final String rol;
  final String? nombre;
  final String? apellido;
  final String whatsapp;
  final bool debeCambiarPassword;

  String get nombreCompleto {
    final partes = [nombre?.trim(), apellido?.trim()]
        .where((p) => p != null && p.isNotEmpty)
        .cast<String>()
        .toList();
    if (partes.isEmpty) return correo;
    return partes.join(' ');
  }

  factory UserProfile.fromJson(Map<String, dynamic> json) {
    return UserProfile(
      id: (json['id'] ?? '').toString(),
      correo: (json['correo'] ?? '').toString(),
      rol: (json['rol'] ?? '').toString(),
      nombre: json['nombre'] as String?,
      apellido: json['apellido'] as String?,
      whatsapp: (json['whatsapp'] ?? '').toString(),
      debeCambiarPassword: json['debe_cambiar_password'] == true,
    );
  }
}

/// Sesión autenticada almacenada localmente en SQLite.
class AuthSession {
  const AuthSession({
    required this.accessToken,
    required this.refreshToken,
    required this.user,
    this.lastSyncAt,
  });

  final String accessToken;
  final String refreshToken;
  final UserProfile user;
  final String? lastSyncAt;

  AuthSession copyWith({
    String? accessToken,
    String? refreshToken,
    UserProfile? user,
    String? lastSyncAt,
  }) {
    return AuthSession(
      accessToken: accessToken ?? this.accessToken,
      refreshToken: refreshToken ?? this.refreshToken,
      user: user ?? this.user,
      lastSyncAt: lastSyncAt ?? this.lastSyncAt,
    );
  }

  Map<String, Object?> toMap() => {
        'id': 1,
        'access_token': accessToken,
        'refresh_token': refreshToken,
        'user_id': user.id,
        'correo': user.correo,
        'rol': user.rol,
        'nombre': user.nombre,
        'apellido': user.apellido,
        'whatsapp': user.whatsapp,
        'debe_cambiar_password': user.debeCambiarPassword ? 1 : 0,
        'last_sync_at': lastSyncAt,
      };

  factory AuthSession.fromMap(Map<String, Object?> map) {
    return AuthSession(
      accessToken: (map['access_token'] ?? '').toString(),
      refreshToken: (map['refresh_token'] ?? '').toString(),
      user: UserProfile(
        id: (map['user_id'] ?? '').toString(),
        correo: (map['correo'] ?? '').toString(),
        rol: (map['rol'] ?? '').toString(),
        nombre: map['nombre'] as String?,
        apellido: map['apellido'] as String?,
        whatsapp: (map['whatsapp'] ?? '').toString(),
        debeCambiarPassword: ((map['debe_cambiar_password'] as int?) ?? 0) == 1,
      ),
      lastSyncAt: map['last_sync_at'] as String?,
    );
  }
}

/// Empresa de la cartera del ejecutivo sincronizada desde `/v1/sync`.
class EmpresaSync {
  const EmpresaSync({
    required this.id,
    required this.razonSocial,
    required this.correo,
    required this.whatsapp,
    required this.estado,
    this.actualizadoEn,
  });

  final String id;
  final String razonSocial;
  final String correo;
  final String whatsapp;
  final String estado;
  final String? actualizadoEn;

  Map<String, Object?> toMap() => {
        'id': id,
        'razon_social': razonSocial,
        'correo': correo,
        'whatsapp': whatsapp,
        'estado': estado,
        'actualizado_en': actualizadoEn,
      };

  factory EmpresaSync.fromJson(Map<String, dynamic> json) => EmpresaSync(
        id: (json['id'] ?? '').toString(),
        razonSocial: (json['razon_social'] ?? '').toString(),
        correo: (json['correo'] ?? '').toString(),
        whatsapp: (json['whatsapp'] ?? '').toString(),
        estado: (json['estado'] ?? '').toString(),
        actualizadoEn: json['actualizado_en']?.toString(),
      );

  factory EmpresaSync.fromMap(Map<String, Object?> map) => EmpresaSync(
        id: (map['id'] ?? '').toString(),
        razonSocial: (map['razon_social'] ?? '').toString(),
        correo: (map['correo'] ?? '').toString(),
        whatsapp: (map['whatsapp'] ?? '').toString(),
        estado: (map['estado'] ?? '').toString(),
        actualizadoEn: map['actualizado_en'] as String?,
      );
}

/// Operación (bloqueo, negociación, reserva o venta) sincronizada desde `/v1/sync`.
class OperacionSync {
  const OperacionSync({
    required this.id,
    required this.codigo,
    required this.empresaId,
    required this.fase,
    required this.total,
    this.venceEn,
    this.actualizadoEn,
    this.stands = const [],
  });

  final String id;
  final String codigo;
  final String empresaId;
  final String fase;
  final String total;
  final String? venceEn;
  final String? actualizadoEn;
  final List<String> stands;

  Map<String, Object?> toMap() => {
        'id': id,
        'codigo': codigo,
        'empresa_id': empresaId,
        'fase': fase,
        'total': total,
        'vence_en': venceEn,
        'actualizado_en': actualizadoEn,
        'stands_json': jsonEncode(stands),
      };

  factory OperacionSync.fromJson(Map<String, dynamic> json) {
    final rawStands = json['stands'];
    return OperacionSync(
      id: (json['id'] ?? '').toString(),
      codigo: (json['codigo'] ?? '').toString(),
      empresaId: (json['empresa_id'] ?? '').toString(),
      fase: (json['fase'] ?? '').toString(),
      total: (json['total'] ?? '0.00').toString(),
      venceEn: json['vence_en']?.toString(),
      actualizadoEn: json['actualizado_en']?.toString(),
      stands: rawStands is List
          ? rawStands.map((e) => e.toString()).toList()
          : const [],
    );
  }

  factory OperacionSync.fromMap(Map<String, Object?> map) {
    final raw = map['stands_json'] as String?;
    List<String> stands = const [];
    if (raw != null && raw.isNotEmpty) {
      try {
        final decoded = jsonDecode(raw);
        if (decoded is List) {
          stands = decoded.map((e) => e.toString()).toList();
        }
      } catch (_) {}
    }
    return OperacionSync(
      id: (map['id'] ?? '').toString(),
      codigo: (map['codigo'] ?? '').toString(),
      empresaId: (map['empresa_id'] ?? '').toString(),
      fase: (map['fase'] ?? '').toString(),
      total: (map['total'] ?? '0.00').toString(),
      venceEn: map['vence_en'] as String?,
      actualizadoEn: map['actualizado_en'] as String?,
      stands: stands,
    );
  }
}

/// Notificación dirigida al ejecutivo sincronizada desde `/v1/sync`.
class NotificacionSync {
  const NotificacionSync({
    required this.id,
    required this.tipo,
    required this.titulo,
    this.detalle,
    this.leida = false,
    this.creadoEn,
  });

  final String id;
  final String tipo;
  final String titulo;
  final String? detalle;
  final bool leida;
  final String? creadoEn;

  Map<String, Object?> toMap() => {
        'id': id,
        'tipo': tipo,
        'titulo': titulo,
        'detalle': detalle,
        'leida': leida ? 1 : 0,
        'creado_en': creadoEn,
      };

  factory NotificacionSync.fromJson(Map<String, dynamic> json) => NotificacionSync(
        id: (json['id'] ?? '').toString(),
        tipo: (json['tipo'] ?? '').toString(),
        titulo: (json['titulo'] ?? '').toString(),
        detalle: json['detalle']?.toString(),
        leida: json['leida'] == true,
        creadoEn: json['creado_en']?.toString(),
      );
}

/// Stand visible en el plano público (sin datos del cliente).
class PlanoStandSync {
  const PlanoStandSync({
    required this.id,
    required this.codigo,
    required this.sector,
    required this.estadoWeb,
  });

  final String id;
  final String codigo;
  final String sector;
  final String estadoWeb;

  Map<String, Object?> toMap() => {
        'id': id,
        'codigo': codigo,
        'sector': sector,
        'estado_web': estadoWeb,
      };

  factory PlanoStandSync.fromJson(Map<String, dynamic> json) => PlanoStandSync(
        id: (json['id'] ?? '').toString(),
        codigo: (json['codigo'] ?? '').toString(),
        sector: (json['sector'] ?? '').toString(),
        estadoWeb: (json['estado_web'] ?? '').toString(),
      );

  factory PlanoStandSync.fromMap(Map<String, Object?> map) => PlanoStandSync(
        id: (map['id'] ?? '').toString(),
        codigo: (map['codigo'] ?? '').toString(),
        sector: (map['sector'] ?? '').toString(),
        estadoWeb: (map['estado_web'] ?? '').toString(),
      );
}

/// Paquete oficial sincronizado desde `/v1/sync`.
class PaqueteSync {
  const PaqueteSync({
    required this.id,
    required this.nombre,
    required this.precio,
    required this.activo,
  });

  final String id;
  final String nombre;
  final String precio;
  final bool activo;

  Map<String, Object?> toMap() => {
        'id': id,
        'nombre': nombre,
        'precio': precio,
        'activo': activo ? 1 : 0,
      };

  factory PaqueteSync.fromJson(Map<String, dynamic> json) => PaqueteSync(
        id: (json['id'] ?? '').toString(),
        nombre: (json['nombre'] ?? '').toString(),
        precio: (json['precio'] ?? '0.00').toString(),
        activo: json['activo'] == true,
      );
}

/// Cuenta bancaria activa oficial sincronizada desde `/v1/sync`.
class CuentaActivaSync {
  const CuentaActivaSync({
    required this.id,
    required this.banco,
    required this.titular,
    required this.numero,
    required this.tipo,
    required this.moneda,
    this.instrucciones,
  });

  final String id;
  final String banco;
  final String titular;
  final String numero;
  final String tipo;
  final String moneda;
  final String? instrucciones;

  Map<String, Object?> toMap() => {
        'id': id,
        'banco': banco,
        'titular': titular,
        'numero': numero,
        'tipo': tipo,
        'moneda': moneda,
        'instrucciones': instrucciones,
      };

  factory CuentaActivaSync.fromJson(Map<String, dynamic> json) => CuentaActivaSync(
        id: (json['id'] ?? '').toString(),
        banco: (json['banco'] ?? '').toString(),
        titular: (json['titular'] ?? '').toString(),
        numero: (json['numero'] ?? '').toString(),
        tipo: (json['tipo'] ?? '').toString(),
        moneda: (json['moneda'] ?? '').toString(),
        instrucciones: json['instrucciones']?.toString(),
      );
}

/// Entrada oficial de conocimiento sincronizada desde `/v1/sync`.
class ConocimientoSync {
  const ConocimientoSync({
    required this.id,
    required this.titulo,
    required this.texto,
    this.obligatorio = false,
  });

  final String id;
  final String titulo;
  final String texto;
  final bool obligatorio;

  Map<String, Object?> toMap() => {
        'id': id,
        'titulo': titulo,
        'texto': texto,
        'obligatorio': obligatorio ? 1 : 0,
      };

  factory ConocimientoSync.fromJson(Map<String, dynamic> json) => ConocimientoSync(
        id: (json['id'] ?? '').toString(),
        titulo: (json['titulo'] ?? '').toString(),
        texto: (json['texto'] ?? '').toString(),
        obligatorio: json['obligatorio'] == true,
      );
}

/// Respuesta completa de `GET /v1/sync`.
class SyncPayload {
  const SyncPayload({
    required this.servidor,
    this.desde,
    required this.empresas,
    required this.operaciones,
    required this.notificaciones,
    required this.plano,
    required this.paquetes,
    required this.cuentasActivas,
    required this.conocimiento,
  });

  final String servidor;
  final String? desde;
  final List<EmpresaSync> empresas;
  final List<OperacionSync> operaciones;
  final List<NotificacionSync> notificaciones;
  final List<PlanoStandSync> plano;
  final List<PaqueteSync> paquetes;
  final List<CuentaActivaSync> cuentasActivas;
  final List<ConocimientoSync> conocimiento;

  factory SyncPayload.fromJson(Map<String, dynamic> json) {
    List<T> parseList<T>(String key, T Function(Map<String, dynamic>) builder) {
      final raw = json[key];
      if (raw is! List) return const [];
      return raw
          .whereType<Map>()
          .map((item) => builder(Map<String, dynamic>.from(item)))
          .toList();
    }

    return SyncPayload(
      servidor: (json['servidor'] ?? '').toString(),
      desde: json['desde']?.toString(),
      empresas: parseList('empresas', EmpresaSync.fromJson),
      operaciones: parseList('operaciones', OperacionSync.fromJson),
      notificaciones: parseList('notificaciones', NotificacionSync.fromJson),
      plano: parseList('plano', PlanoStandSync.fromJson),
      paquetes: parseList('paquetes', PaqueteSync.fromJson),
      cuentasActivas: parseList('cuentas_activas', CuentaActivaSync.fromJson),
      conocimiento: parseList('conocimiento', ConocimientoSync.fromJson),
    );
  }
}

/// Perfil propio del ejecutivo (`GET/PATCH /v1/perfil`, docs/03 «Mi perfil»).
/// Correo, rol y WhatsApp son de solo lectura; el resto es editable.
class PerfilEjecutivo {
  const PerfilEjecutivo({
    required this.id,
    required this.correo,
    required this.rol,
    required this.whatsapp,
    this.nombre,
    this.apellido,
    this.ci,
    this.direccion,
    this.experiencia,
    this.metaMonto,
    this.metaVentas,
    this.ultimaConexion,
  });

  final String id;
  final String correo;
  final String rol;
  final String whatsapp;
  final String? nombre;
  final String? apellido;
  final String? ci;
  final String? direccion;
  final String? experiencia;
  final String? metaMonto;
  final int? metaVentas;
  final String? ultimaConexion;

  String get nombreCompleto {
    final partes = [nombre?.trim(), apellido?.trim()]
        .where((x) => x != null && x.isNotEmpty)
        .cast<String>()
        .toList();
    return partes.isEmpty ? correo : partes.join(' ');
  }

  factory PerfilEjecutivo.fromJson(Map<String, dynamic> json) => PerfilEjecutivo(
        id: (json['id'] ?? '').toString(),
        correo: (json['correo'] ?? '').toString(),
        rol: (json['rol'] ?? '').toString(),
        whatsapp: (json['whatsapp'] ?? '').toString(),
        nombre: json['nombre'] as String?,
        apellido: json['apellido'] as String?,
        ci: json['ci'] as String?,
        direccion: json['direccion'] as String?,
        experiencia: json['experiencia'] as String?,
        metaMonto: json['meta_monto']?.toString(),
        metaVentas: (json['meta_ventas'] as num?)?.toInt(),
        ultimaConexion: json['ultima_conexion']?.toString(),
      );
}
