/// Modelos tipados para la fase A2 Ventas (RF-19 a RF-23, RF-35, RF-36).
library;

class EmpresaDetalle {
  const EmpresaDetalle({
    required this.id,
    required this.razonSocial,
    required this.pais,
    required this.estado,
    required this.origen,
    this.nit,
    this.correo,
    this.whatsapp,
    this.telefono,
    this.departamento,
    this.ciudad,
    this.sinSeguimiento = false,
  });

  final String id;
  final String razonSocial;
  final String pais;
  final String estado;
  final String origen;
  final String? nit;
  final String? correo;
  final String? whatsapp;
  final String? telefono;
  final String? departamento;
  final String? ciudad;
  final bool sinSeguimiento;

  factory EmpresaDetalle.fromJson(Map<String, dynamic> json) => EmpresaDetalle(
        id: (json['id'] ?? '').toString(),
        razonSocial: (json['razon_social'] ?? '').toString(),
        pais: (json['pais'] ?? 'Bolivia').toString(),
        estado: (json['estado'] ?? 'activa').toString(),
        origen: (json['origen'] ?? 'local').toString(),
        nit: json['nit'] as String?,
        correo: json['correo'] as String?,
        whatsapp: json['whatsapp'] as String?,
        telefono: json['telefono'] as String?,
        departamento: json['departamento'] as String?,
        ciudad: json['ciudad'] as String?,
        sinSeguimiento: json['sin_seguimiento'] == true,
      );
}

class StandDetalle {
  const StandDetalle({
    required this.id,
    required this.codigo,
    required this.sector,
    required this.estado,
    required this.areaM2,
    required this.precioBase,
    this.habilitado = true,
    this.numero,
  });

  final String id;
  final String codigo;
  final String sector;
  final String estado;
  final String areaM2;
  final String precioBase;
  final bool habilitado;

  /// Número del stand en el plano oficial (1 a 52, mismas coordenadas que la web).
  final int? numero;

  bool get isDisponible => habilitado && estado == 'disponible';

  /// Número para ubicar el stand en la arena: el del backend o los dígitos del código.
  int? get numeroEnPlano {
    if (numero != null) return numero;
    final digitos = RegExp(r'\d+').firstMatch(codigo)?.group(0);
    return digitos == null ? null : int.tryParse(digitos);
  }

  factory StandDetalle.fromJson(Map<String, dynamic> json) {
    final precioFijo = json['precio_fijo'];
    final precioM2 = json['precio_m2'];
    final area = (json['area_m2'] ?? json['area'] ?? '9.00').toString();
    String base = '0.00';
    if (precioFijo != null && precioFijo.toString().isNotEmpty) {
      base = precioFijo.toString();
    } else if (precioM2 != null && precioM2.toString().isNotEmpty) {
      final a = double.tryParse(area) ?? 9;
      final p = double.tryParse(precioM2.toString()) ?? 0;
      base = (a * p).toStringAsFixed(2);
    } else if (json['precio'] != null) {
      base = json['precio'].toString();
    }
    return StandDetalle(
      id: (json['id'] ?? '').toString(),
      codigo: (json['codigo'] ?? '').toString(),
      sector: (json['sector'] ?? 'General').toString(),
      estado: (json['estado'] ?? 'disponible').toString(),
      areaM2: area,
      precioBase: base,
      habilitado: json['habilitado'] != false,
      numero: (json['numero'] as num?)?.toInt(),
    );
  }
}

class PaqueteDetalle {
  const PaqueteDetalle({
    required this.id,
    required this.nombre,
    required this.precio,
    required this.standsIncluidos,
    this.activo = true,
  });

  final String id;
  final String nombre;
  final String precio;
  final int standsIncluidos;
  final bool activo;

  factory PaqueteDetalle.fromJson(Map<String, dynamic> json) => PaqueteDetalle(
        id: (json['id'] ?? '').toString(),
        nombre: (json['nombre'] ?? '').toString(),
        precio: (json['precio'] ?? '0.00').toString(),
        standsIncluidos: (json['stands_incluidos'] as num?)?.toInt() ?? 1,
        activo: json['activo'] != false,
      );
}

class OperacionLinea {
  const OperacionLinea({
    required this.standId,
    required this.precioAplicado,
    required this.activo,
    this.codigo,
    this.paqueteId,
  });

  final String standId;
  final String? codigo;
  final String? paqueteId;
  final String precioAplicado;
  final bool activo;

  factory OperacionLinea.fromJson(Map<String, dynamic> json) => OperacionLinea(
        standId: (json['stand_id'] ?? '').toString(),
        codigo: json['codigo'] as String?,
        paqueteId: json['paquete_id']?.toString(),
        precioAplicado: (json['precio_aplicado'] ?? '0.00').toString(),
        activo: json['activo'] != false,
      );
}

class OperacionDetalle {
  const OperacionDetalle({
    required this.id,
    required this.codigo,
    required this.empresaId,
    required this.fase,
    required this.subtotal,
    required this.descuentoPct,
    required this.total,
    required this.extensiones,
    this.formaPago,
    this.montoPrimeraCuota,
    this.fechaCompromisoSaldo,
    this.venceEn,
    this.motivoCierre,
    this.stands = const [],
  });

  final String id;
  final String codigo;
  final String empresaId;
  final String fase;
  final String subtotal;
  final String descuentoPct;
  final String total;
  final int extensiones;
  final String? formaPago;

  /// Pactados en la negociación cuando el pago es en 2 cuotas: monto de la primera
  /// cuota (nunca menor al 50 % del total) y fecha comprometida de la segunda cuota.
  final String? montoPrimeraCuota;
  final String? fechaCompromisoSaldo;
  final String? venceEn;
  final String? motivoCierre;
  final List<OperacionLinea> stands;

  List<OperacionLinea> get standsActivos =>
      stands.where((s) => s.activo).toList();

  factory OperacionDetalle.fromJson(Map<String, dynamic> json) {
    final raw = json['stands'];
    return OperacionDetalle(
      id: (json['id'] ?? '').toString(),
      codigo: (json['codigo'] ?? '').toString(),
      empresaId: (json['empresa_id'] ?? '').toString(),
      fase: (json['fase'] ?? '').toString(),
      subtotal: (json['subtotal'] ?? '0.00').toString(),
      descuentoPct: (json['descuento_pct'] ?? '0.00').toString(),
      total: (json['total'] ?? '0.00').toString(),
      extensiones: (json['extensiones'] as num?)?.toInt() ?? 0,
      formaPago: json['forma_pago'] as String?,
      montoPrimeraCuota: json['monto_primera_cuota']?.toString(),
      fechaCompromisoSaldo: json['fecha_compromiso_saldo']?.toString(),
      venceEn: json['vence_en']?.toString(),
      motivoCierre: json['motivo_cierre'] as String?,
      stands: raw is List
          ? raw
              .whereType<Map>()
              .map((e) => OperacionLinea.fromJson(Map<String, dynamic>.from(e)))
              .toList()
          : const [],
    );
  }
}

class PagoDetalle {
  const PagoDetalle({
    required this.id,
    required this.numero,
    required this.montoUsd,
    required this.monedaRecibida,
    required this.montoRecibido,
    required this.numeroTransaccion,
    required this.conciliacion,
    required this.anulado,
    this.fecha,
    this.motivoAnulacion,
  });

  final String id;
  final int numero;
  final String montoUsd;
  final String monedaRecibida;
  final String montoRecibido;
  final String numeroTransaccion;
  final String conciliacion;
  final bool anulado;
  final String? fecha;
  final String? motivoAnulacion;

  factory PagoDetalle.fromJson(Map<String, dynamic> json) => PagoDetalle(
        id: (json['id'] ?? '').toString(),
        numero: (json['numero'] as num?)?.toInt() ?? 0,
        montoUsd: (json['monto_usd'] ?? '0.00').toString(),
        monedaRecibida: (json['moneda_recibida'] ?? 'USD').toString(),
        montoRecibido: (json['monto_recibido'] ?? '0.00').toString(),
        numeroTransaccion: (json['numero_transaccion'] ?? '').toString(),
        conciliacion: (json['conciliacion'] ?? 'pendiente').toString(),
        anulado: json['anulado'] == true,
        fecha: json['fecha']?.toString(),
        motivoAnulacion: json['motivo_anulacion'] as String?,
      );
}

class SaldoOperacion {
  const SaldoOperacion({
    required this.total,
    required this.pagado,
    required this.saldo,
    required this.saldoVencido,
    required this.pagosValidos,
    this.fechaLimiteSaldo,
    this.fechaCompromisoSaldo,
    this.compromisoVencido = false,
  });

  final String total;
  final String pagado;
  final String saldo;
  final bool saldoVencido;
  final int pagosValidos;
  final String? fechaLimiteSaldo;

  /// Fecha comprometida de la segunda cuota pactada en la negociación.
  final String? fechaCompromisoSaldo;
  final bool compromisoVencido;

  factory SaldoOperacion.fromJson(Map<String, dynamic> json) => SaldoOperacion(
        total: (json['total'] ?? '0.00').toString(),
        pagado: (json['pagado'] ?? '0.00').toString(),
        saldo: (json['saldo'] ?? '0.00').toString(),
        saldoVencido: json['saldo_vencido'] == true,
        pagosValidos: (json['pagos_validos'] as num?)?.toInt() ?? 0,
        fechaLimiteSaldo: json['fecha_limite_saldo'] as String?,
        fechaCompromisoSaldo: json['fecha_compromiso_saldo'] as String?,
        compromisoVencido: json['compromiso_vencido'] == true,
      );
}

class PlantillaVersion {
  const PlantillaVersion({
    required this.id,
    required this.numero,
    required this.estado,
  });

  final String id;
  final int numero;
  final String estado;

  factory PlantillaVersion.fromJson(Map<String, dynamic> json) =>
      PlantillaVersion(
        id: (json['id'] ?? '').toString(),
        numero: (json['numero'] as num?)?.toInt() ?? 1,
        estado: (json['estado'] ?? '').toString(),
      );
}

class PlantillaItem {
  const PlantillaItem({
    required this.id,
    required this.nombre,
    required this.tipo,
    required this.versiones,
  });

  final String id;
  final String nombre;
  final String tipo;
  final List<PlantillaVersion> versiones;

  PlantillaVersion? get versionPublicada {
    for (final v in versiones.reversed) {
      if (v.estado == 'publicada') return v;
    }
    return null;
  }

  factory PlantillaItem.fromJson(Map<String, dynamic> json) {
    final raw = json['versiones'];
    return PlantillaItem(
      id: (json['id'] ?? '').toString(),
      nombre: (json['nombre'] ?? '').toString(),
      tipo: (json['tipo'] ?? '').toString(),
      versiones: raw is List
          ? raw
              .whereType<Map>()
              .map((e) =>
                  PlantillaVersion.fromJson(Map<String, dynamic>.from(e)))
              .toList()
          : const [],
    );
  }
}

class DocumentoGenerado {
  const DocumentoGenerado({
    required this.id,
    required this.empresaId,
    required this.creadoEn,
    this.operacionId,
    this.archivoId,
  });

  final String id;
  final String empresaId;
  final String? operacionId;
  final String? archivoId;
  final String creadoEn;

  factory DocumentoGenerado.fromJson(Map<String, dynamic> json) =>
      DocumentoGenerado(
        id: (json['id'] ?? '').toString(),
        empresaId: (json['empresa_id'] ?? '').toString(),
        operacionId: json['operacion_id']?.toString(),
        archivoId: json['archivo_id']?.toString(),
        creadoEn: (json['creado_en'] ?? '').toString(),
      );
}

class MisReportes {
  const MisReportes({
    required this.ocupacionPct,
    required this.disponibles,
    required this.totalStands,
    required this.oportunidadesPorEtapa,
    required this.ventasNumero,
    required this.ventasMontoTotal,
    this.metaVentas,
    this.metaMonto,
  });

  final double ocupacionPct;
  final int disponibles;
  final int totalStands;
  final Map<String, int> oportunidadesPorEtapa;
  final int ventasNumero;
  final String ventasMontoTotal;
  final int? metaVentas;
  final String? metaMonto;

  factory MisReportes.fromJson(Map<String, dynamic> json) {
    final occ = json['ocupacion_general'] is Map
        ? Map<String, dynamic>.from(json['ocupacion_general'] as Map)
        : <String, dynamic>{};
    final ventas = json['ventas'] is Map
        ? Map<String, dynamic>.from(json['ventas'] as Map)
        : <String, dynamic>{};
    final etapasRaw = json['oportunidades_por_etapa'];
    final etapas = <String, int>{};
    if (etapasRaw is Map) {
      for (final entry in etapasRaw.entries) {
        etapas[entry.key.toString()] = (entry.value as num?)?.toInt() ?? 0;
      }
    }
    return MisReportes(
      ocupacionPct: (occ['ocupacion_pct'] as num?)?.toDouble() ?? 0,
      disponibles: (occ['disponibles'] as num?)?.toInt() ?? 0,
      totalStands: (occ['total_stands'] as num?)?.toInt() ?? 0,
      oportunidadesPorEtapa: etapas,
      ventasNumero: (ventas['numero'] as num?)?.toInt() ?? 0,
      ventasMontoTotal: (ventas['monto_total'] ?? '0.00').toString(),
      metaVentas: (json['meta_ventas'] as num?)?.toInt(),
      metaMonto: json['meta_monto']?.toString(),
    );
  }
}

/// Etiquetas en español para las fases de operación.
String etiquetaFase(String fase) {
  switch (fase) {
    case 'bloqueado':
      return 'Bloqueado';
    case 'en_negociacion':
      return 'En negociación';
    case 'reservado':
    case 'reserva':
      return 'Reservado';
    case 'vendido':
      return 'Vendido';
    case 'cancelado':
      return 'Cancelado';
    case 'disponible':
      return 'Disponible';
    default:
      return fase;
  }
}

/// Enlace temporal público devuelto por `POST /v1/enlaces` (RF-56).
class EnlaceCreado {
  const EnlaceCreado({
    required this.token,
    required this.tipo,
    required this.url,
    this.venceEn,
  });

  final String token;
  final String tipo;
  final String url;
  final String? venceEn;

  factory EnlaceCreado.fromJson(Map<String, dynamic> json) => EnlaceCreado(
        token: (json['token'] ?? '').toString(),
        tipo: (json['tipo'] ?? '').toString(),
        url: (json['url'] ?? '').toString(),
        venceEn: json['vence_en']?.toString(),
      );
}