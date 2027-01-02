import 'package:intl/intl.dart';
import 'package:material_ui/material_ui.dart';

import '../models/sales_models.dart';
import '../services/api_client.dart';
import '../services/native_bridge.dart';
import '../services/sync_service.dart';
import '../widgets/aviso_sin_conexion.dart';

/// Ficha completa de una operación (RF-20, RF-21, RF-36; docs/03 §4 y docs/05 §2):
/// datos, stands, saldo y **todas las acciones**: registrar pago con comprobante
/// adjunto, ver pagos, generar el contrato desde la plantilla publicada, enviarlo
/// por correo, compartirlo por WhatsApp con enlace temporal, extender y cancelar la
/// negociación. Es la pantalla a la que se llega al tocar una venta o al confirmar
/// «Iniciar negociación» (petición del propietario: el flujo debe estar completo).
class OperacionDetalleScreen extends StatefulWidget {
  const OperacionDetalleScreen({super.key, required this.operacion});

  final OperacionDetalle operacion;

  static Future<bool?> abrir(BuildContext context, OperacionDetalle operacion) {
    return Navigator.of(context).push<bool>(
      MaterialPageRoute(builder: (_) => OperacionDetalleScreen(operacion: operacion)),
    );
  }

  @override
  State<OperacionDetalleScreen> createState() => _OperacionDetalleScreenState();
}

class _OperacionDetalleScreenState extends State<OperacionDetalleScreen> {
  late OperacionDetalle _operacion;
  SaldoOperacion? _saldo;
  List<PagoDetalle> _pagos = const [];
  List<DocumentoGenerado> _documentos = const [];
  bool _loading = true;
  String? _mensaje;
  bool _ocupado = false;

  @override
  void initState() {
    super.initState();
    _operacion = widget.operacion;
    _cargar();
  }

  Future<void> _cargar() async {
    setState(() => _loading = true);
    try {
      final results = await SyncService.instance.leerConRespaldoLocal(
        (api, token) => Future.wait([
          api.saldoOperacion(accessToken: token, operacionId: _operacion.id),
          api.listarPagos(accessToken: token, operacionId: _operacion.id),
          api.documentosEmpresa(accessToken: token, empresaId: _operacion.empresaId),
        ]),
      );
      if (!mounted) return;
      setState(() {
        _saldo = results[0] as SaldoOperacion;
        _pagos = results[1] as List<PagoDetalle>;
        _documentos = (results[2] as List<DocumentoGenerado>)
            .where((d) => d.operacionId == _operacion.id)
            .toList();
        _mensaje = null;
      });
    } on ApiException catch (e) {
      if (mounted) setState(() => _mensaje = e.mensaje);
    } catch (_) {
      if (mounted) setState(() => _mensaje = 'No se pudo cargar el detalle.');
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  void _snack(String texto) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(texto)));
  }

  bool _sinConexion() {
    if (!SyncService.instance.sinConexion) return false;
    _snack('Sin conexión: esta acción requiere internet (RNF-06).');
    return true;
  }

  // ---------------------------------------------------------- registrar pago

  Future<void> _registrarPago() async {
    if (_sinConexion()) return;
    if (!NativeBridge.instance.esAndroid) {
      _snack('Los pagos con comprobante se registran desde la app del teléfono Android (RF-32).');
      return;
    }
    // Con 2 cuotas y primera cuota pactada, el monto se prellena con lo pactado
    // mientras la operación siga en negociación; después, con el saldo.
    final prefill = (_operacion.fase == 'en_negociacion' &&
            _operacion.formaPago == '2_cuotas' &&
            _operacion.montoPrimeraCuota != null)
        ? _operacion.montoPrimeraCuota!
        : (_saldo == null ? '' : _saldo!.saldo);
    final montoCtrl = TextEditingController(text: prefill);
    final txCtrl = TextEditingController();
    String moneda = 'USD';
    String formaPago = _operacion.formaPago ?? '2_cuotas';
    Map<String, String>? comprobante;
    String? error;
    bool enviando = false;

    final registrado = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setLocal) => Padding(
          padding: EdgeInsets.fromLTRB(16, 0, 16, MediaQuery.of(ctx).viewInsets.bottom + 24),
          child: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(
                  'Registrar pago · ${_operacion.codigo}',
                  style: Theme.of(ctx).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800),
                ),
                const SizedBox(height: 4),
                Text(
                  'Total: ${_operacion.total} USD · Saldo: ${_saldo?.saldo ?? _operacion.total} USD',
                  style: TextStyle(color: Theme.of(ctx).colorScheme.onSurfaceVariant),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: montoCtrl,
                  keyboardType: const TextInputType.numberWithOptions(decimal: true),
                  decoration: const InputDecoration(labelText: 'Monto *', border: OutlineInputBorder()),
                ),
                const SizedBox(height: 10),
                DropdownButtonFormField<String>(
                  initialValue: moneda,
                  decoration: const InputDecoration(labelText: 'Moneda', border: OutlineInputBorder()),
                  items: const [
                    DropdownMenuItem(value: 'USD', child: Text('USD')),
                    DropdownMenuItem(value: 'Bs', child: Text('Bs.')),
                  ],
                  onChanged: (v) => setLocal(() => moneda = v ?? 'USD'),
                ),
                const SizedBox(height: 10),
                DropdownButtonFormField<String>(
                  initialValue: formaPago,
                  decoration: const InputDecoration(labelText: 'Forma de pago', border: OutlineInputBorder()),
                  items: const [
                    DropdownMenuItem(value: 'contado', child: Text('Contado')),
                    DropdownMenuItem(value: '2_cuotas', child: Text('2 cuotas (≥ 50 % la cuota 1)')),
                  ],
                  onChanged: (v) => setLocal(() => formaPago = v ?? '2_cuotas'),
                ),
                const SizedBox(height: 10),
                TextField(
                  controller: txCtrl,
                  decoration: const InputDecoration(
                    labelText: 'N.º de transacción o recibo * (no se repite)',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 12),
                // Comprobante obligatorio al registrar cada pago (docs/03 §4, RF-36).
                OutlinedButton.icon(
                  onPressed: () async {
                    final elegido = await NativeBridge.instance.elegirArchivo();
                    if (elegido == null) {
                      setLocal(() => error =
                          'No se adjuntó el comprobante. Debe ser PDF, JPG o PNG de máximo 5 MB.');
                    } else {
                      setLocal(() {
                        comprobante = elegido;
                        error = null;
                      });
                    }
                  },
                  icon: Icon(
                    comprobante == null ? Icons.attach_file_rounded : Icons.check_circle_rounded,
                    color: comprobante == null ? null : Colors.green.shade600,
                  ),
                  label: Text(
                    comprobante == null
                        ? 'Adjuntar comprobante * (PDF, JPG o PNG)'
                        : 'Comprobante: ${comprobante!['nombre']}',
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
                if (error != null) ...[
                  const SizedBox(height: 10),
                  Text(error!, style: TextStyle(color: Theme.of(ctx).colorScheme.error)),
                ],
                const SizedBox(height: 16),
                FilledButton.icon(
                  onPressed: enviando
                      ? null
                      : () async {
                          if (montoCtrl.text.trim().isEmpty || txCtrl.text.trim().isEmpty) {
                            setLocal(() => error = 'Monto y número de transacción son obligatorios.');
                            return;
                          }
                          if (comprobante == null) {
                            setLocal(() => error =
                                'Adjunta el comprobante: es obligatorio al registrar cada pago.');
                            return;
                          }
                          setLocal(() {
                            enviando = true;
                            error = null;
                          });
                          try {
                            // 1. Subir el comprobante (POST /v1/archivos, RNF-10).
                            final archivoId = await SyncService.instance.runWithAuth(
                              (api, token) => api.subirArchivo(
                                accessToken: token,
                                ruta: comprobante!['ruta']!,
                                nombre: comprobante!['nombre']!,
                              ),
                            );
                            // 2. Registrar el pago con el comprobante adjunto.
                            await SyncService.instance.runWithAuth(
                              (api, token) => api.registrarPago(
                                accessToken: token,
                                operacionId: _operacion.id,
                                monto: montoCtrl.text,
                                moneda: moneda,
                                numeroTransaccion: txCtrl.text,
                                formaPago: formaPago,
                                comprobanteId: archivoId,
                                idempotencyKey:
                                    SyncService.newIdempotencyKey('pago-${_operacion.id}'),
                              ),
                            );
                            if (ctx.mounted) Navigator.pop(ctx, true);
                          } on ApiException catch (e) {
                            setLocal(() {
                              error = e.mensaje;
                              enviando = false;
                            });
                          } catch (_) {
                            setLocal(() {
                              error = 'No se pudo registrar el pago.';
                              enviando = false;
                            });
                          }
                        },
                  icon: const Icon(Icons.payments_rounded),
                  label: Text(enviando ? 'Registrando…' : 'Registrar pago'),
                ),
              ],
            ),
          ),
        ),
      ),
    );
    Future<void>.delayed(const Duration(milliseconds: 500), () {
      montoCtrl.dispose();
      txCtrl.dispose();
    });

    if (registrado == true) {
      await _cargar();
      await SyncService.instance.syncNow();
      _snack('Pago registrado con su comprobante. El Admin lo concilia desde el panel.');
    }
  }

  // ------------------------------------------------------------- contrato

  Future<void> _generarContrato() async {
    if (_sinConexion()) return;
    setState(() => _ocupado = true);
    try {
      final plantillas = await SyncService.instance.leerConRespaldoLocal(
        (api, token) => api.listarPlantillas(token),
      );
      final contratos = plantillas
          .where((p) => p.tipo.toLowerCase().contains('contrato') && p.versionPublicada != null)
          .toList();
      if (contratos.isEmpty) {
        _snack(
          'No hay una plantilla de contrato publicada. Pídele al Admin publicarla desde el panel.',
        );
        return;
      }
      final documento = await SyncService.instance.runWithAuth(
        (api, token) => api.generarDocumento(
          accessToken: token,
          plantillaVersionId: contratos.first.versionPublicada!.id,
          empresaId: _operacion.empresaId,
          operacionId: _operacion.id,
        ),
      );
      await _cargar();
      _snack('Contrato generado (${documento.creadoEn.length >= 10 ? documento.creadoEn.substring(0, 10) : 'listo'}). Ya puedes compartirlo o enviarlo.');
    } on ApiException catch (e) {
      _snack(e.mensaje);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  /// Documento con el detalle de la negociación: stands, montos, cuotas y fechas
  /// (petición del propietario). Queda en la lista y se comparte como los demás.
  Future<void> _genererDocumentoNegociacion() async {
    if (_sinConexion()) return;
    setState(() => _ocupado = true);
    try {
      await SyncService.instance.runWithAuth(
        (api, token) => api.generarDocumentoNegociacion(
          accessToken: token,
          operacionId: _operacion.id,
        ),
      );
      await _cargar();
      _snack(
        'Documento de la negociación generado. Ya puedes compartirlo por WhatsApp o enviarlo por correo.',
      );
    } on ApiException catch (e) {
      _snack(e.mensaje);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  Future<void> _enviarPorCorreo(DocumentoGenerado documento) async {
    if (_sinConexion()) return;
    setState(() => _ocupado = true);
    try {
      await SyncService.instance.runWithAuth(
        (api, token) => api.enviarDocumentoPorCorreo(
          accessToken: token,
          documentoId: documento.id,
        ),
      );
      _snack('Documento enviado por el correo oficial de EMC (nunca desde tu correo).');
    } on ApiException catch (e) {
      _snack(e.mensaje);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  /// Comparte el documento por WhatsApp con un enlace temporal (RF-56, docs/09).
  Future<void> _compartirPorWhatsapp(DocumentoGenerado documento) async {
    if (_sinConexion()) return;
    setState(() => _ocupado = true);
    try {
      final enlace = await SyncService.instance.runWithAuth(
        (api, token) => api.crearEnlaceTemporal(
          accessToken: token,
          tipo: 'contrato_modelo',
          recurso: 'documento:${documento.id}',
          validezHoras: 72,
        ),
      );
      final base = SyncService.instance.apiBaseUrl;
      final url = '$base${enlace.url.isNotEmpty ? enlace.url : '/v1/public/enlaces/${enlace.token}'}';
      final texto =
          'Hola, le comparto el documento de su reserva ${_operacion.codigo} de EXPOINCO 2027: $url (enlace válido por 72 horas).';
      final whatsapp = 'https://wa.me/?text=${Uri.encodeComponent(texto)}';
      final abierto = await NativeBridge.instance.abrirUrl(whatsapp);
      if (!abierto) {
        _snack('No se pudo abrir WhatsApp. Copia el enlace: $url');
      }
    } on ApiException catch (e) {
      _snack(e.mensaje);
    } finally {
      if (mounted) setState(() => _ocupado = false);
    }
  }

  // ------------------------------------------------- extender / cancelar

  Future<void> _extender() async {
    if (_sinConexion()) return;
    try {
      final actualizada = await SyncService.instance.runWithAuth(
        (api, token) => api.extenderOperacion(accessToken: token, operacionId: _operacion.id),
      );
      setState(() => _operacion = actualizada);
      _snack('Negociación extendida 3 días más.');
    } on ApiException catch (e) {
      _snack(e.mensaje);
    }
  }

  Future<void> _cancelar() async {
    if (_sinConexion()) return;
    final motivoCtrl = TextEditingController();
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('Cancelar ${_operacion.codigo}'),
        content: TextField(
          controller: motivoCtrl,
          maxLines: 2,
          decoration: const InputDecoration(labelText: 'Motivo obligatorio *', border: OutlineInputBorder()),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Volver')),
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: Theme.of(ctx).colorScheme.error),
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('Cancelar negociación'),
          ),
        ],
      ),
    );
    final motivo = motivoCtrl.text.trim();
    Future<void>.delayed(const Duration(milliseconds: 500), motivoCtrl.dispose);
    if (ok != true) return;
    if (motivo.isEmpty) {
      _snack('El motivo es obligatorio.');
      return;
    }
    try {
      final actualizada = await SyncService.instance.runWithAuth(
        (api, token) => api.cancelarOperacion(
          accessToken: token,
          operacionId: _operacion.id,
          motivo: motivo,
        ),
      );
      setState(() => _operacion = actualizada);
      await SyncService.instance.syncNow();
      _snack('Negociación cancelada. Los stands vuelven a estar disponibles.');
      if (mounted) Navigator.pop(context, true);
    } on ApiException catch (e) {
      _snack(e.mensaje);
    }
  }

  // ---------------------------------------------------------------- build

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final op = _operacion;
    final activa = op.fase == 'bloqueo' || op.fase == 'en_negociacion' || op.fase == 'reservado';
    return Scaffold(
      appBar: AppBar(title: Text('${op.codigo} · ${etiquetaFase(op.fase)}')),
      body: RefreshIndicator(
        onRefresh: _cargar,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            const AvisoSinConexion(detalle: 'la operación'),
            if (_mensaje != null)
              Card(
                color: cs.errorContainer,
                child: Padding(
                  padding: const EdgeInsets.all(12),
                  child: Text(_mensaje!, style: TextStyle(color: cs.onErrorContainer)),
                ),
              ),
            // Resumen
            Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Expanded(
                          child: Text(
                            op.codigo,
                            style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 18),
                            overflow: TextOverflow.ellipsis,
                          ),
                        ),
                        const SizedBox(width: 8),
                        Flexible(
                          child: FittedBox(
                            fit: BoxFit.scaleDown,
                            child: Text(
                              '${op.total} USD',
                              style: TextStyle(fontWeight: FontWeight.w800, fontSize: 18, color: cs.primary),
                            ),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 6),
                    Text('Etapa: ${etiquetaFase(op.fase)}'),
                    if (op.venceEn != null && op.fase == 'en_negociacion')
                      Text('Vence: ${_fecha(op.venceEn!)}', style: TextStyle(color: Colors.orange.shade700)),
                    if (op.formaPago != null) Text('Forma de pago: ${op.formaPago == 'contado' ? 'Contado' : '2 cuotas'}'),
                    if (op.montoPrimeraCuota != null)
                      Text('Primera cuota pactada: ${op.montoPrimeraCuota} USD'),
                    if (op.fechaCompromisoSaldo != null)
                      Text(
                        'Fecha de la segunda cuota: ${_fecha(op.fechaCompromisoSaldo!)}',
                        style: TextStyle(
                          color: (_saldo?.compromisoVencido ?? false)
                              ? cs.error
                              : cs.onSurface,
                          fontWeight: (_saldo?.compromisoVencido ?? false)
                              ? FontWeight.w700
                              : FontWeight.normal,
                        ),
                      ),
                    if (_saldo?.fechaLimiteSaldo != null && _saldo!.saldo != '0.00')
                      Text(
                        'Fecha tope del saldo: ${_fecha(_saldo!.fechaLimiteSaldo!)}',
                        style: TextStyle(
                          fontSize: 12,
                          color: _saldo!.saldoVencido ? cs.error : cs.onSurfaceVariant,
                        ),
                      ),
                    if (op.motivoCierre != null) Text('Motivo de cierre: ${op.motivoCierre}'),
                    if (_saldo != null) ...[
                      const Divider(height: 18),
                      Wrap(
                        spacing: 12,
                        runSpacing: 4,
                        children: [
                          Text('Pagado: ${_saldo!.pagado} USD'),
                          Text(
                            'Saldo: ${_saldo!.saldo} USD',
                            style: TextStyle(
                              fontWeight: FontWeight.w800,
                              color: _saldo!.saldo == '0.00' ? Colors.green.shade600 : cs.primary,
                            ),
                          ),
                        ],
                      ),
                    ],
                    const Divider(height: 18),
                    Text(
                      'Stands: ${op.standsActivos.map((s) => s.codigo ?? s.standId).join(', ')}',
                      style: TextStyle(color: cs.onSurfaceVariant),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 12),
            // Acciones principales
            if (activa)
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(14),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      const Text('Acciones', style: TextStyle(fontWeight: FontWeight.w800)),
                      const SizedBox(height: 10),
                      FilledButton.icon(
                        onPressed: _ocupado ? null : _registrarPago,
                        icon: const Icon(Icons.payments_rounded),
                        label: const Text('Registrar pago (con comprobante)'),
                      ),
                      const SizedBox(height: 8),
                      OutlinedButton.icon(
                        onPressed: _ocupado ? null : _genererDocumentoNegociacion,
                        icon: const Icon(Icons.receipt_long_outlined),
                        label: const Text('Generar documento con detalles de negociación'),
                      ),
                      const SizedBox(height: 8),
                      OutlinedButton.icon(
                        onPressed: _ocupado ? null : _generarContrato,
                        icon: const Icon(Icons.description_outlined),
                        label: const Text('Generar documento de contrato'),
                      ),
                      const SizedBox(height: 8),
                      if (op.fase == 'en_negociacion')
                        OutlinedButton.icon(
                          onPressed: _ocupado ? null : _extender,
                          icon: const Icon(Icons.more_time_rounded),
                          label: const Text('Extender negociación 3 días'),
                        ),
                      const SizedBox(height: 8),
                      TextButton.icon(
                        onPressed: _ocupado ? null : _cancelar,
                        icon: Icon(Icons.cancel_outlined, color: cs.error),
                        label: Text('Cancelar negociación', style: TextStyle(color: cs.error)),
                      ),
                    ],
                  ),
                ),
              ),
            const SizedBox(height: 12),
            // Documentos del contrato
            Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Documentos de esta operación (${_documentos.length})',
                      style: const TextStyle(fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 4),
                    if (_loading)
                      const Padding(
                        padding: EdgeInsets.all(8),
                        child: Center(child: CircularProgressIndicator()),
                      )
                    else if (_documentos.isEmpty)
                      Text(
                        'Aún no hay documentos. Usa «Generar documento de contrato».',
                        style: TextStyle(color: cs.onSurfaceVariant),
                      )
                    else
                      for (final d in _documentos)
                        ListTile(
                          contentPadding: EdgeInsets.zero,
                          leading: const Icon(Icons.picture_as_pdf_outlined),
                          title: Text('Documento del ${_fecha(d.creadoEn)}'),
                          subtitle: const Text('Compártelo por WhatsApp o envíalo por el correo de EMC'),
                          trailing: PopupMenuButton<String>(
                            onSelected: (accion) {
                              if (accion == 'whatsapp') _compartirPorWhatsapp(d);
                              if (accion == 'correo') _enviarPorCorreo(d);
                            },
                            itemBuilder: (_) => const [
                              PopupMenuItem(value: 'whatsapp', child: Text('Compartir por WhatsApp')),
                              PopupMenuItem(value: 'correo', child: Text('Enviar por correo')),
                            ],
                          ),
                        ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 12),
            // Pagos
            Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Pagos (${_pagos.length})', style: const TextStyle(fontWeight: FontWeight.w800)),
                    const SizedBox(height: 4),
                    if (_pagos.isEmpty)
                      Text('Sin pagos registrados.', style: TextStyle(color: cs.onSurfaceVariant))
                    else
                      for (final p in _pagos)
                        ListTile(
                          contentPadding: EdgeInsets.zero,
                          leading: Icon(
                            p.anulado ? Icons.money_off_rounded : Icons.receipt_long_rounded,
                            color: p.anulado ? cs.error : Colors.green.shade600,
                          ),
                          title: Text('Pago #${p.numero} · ${p.montoUsd} USD'),
                          subtitle: Text(
                            'Tx: ${p.numeroTransaccion} · ${p.anulado ? 'Anulado' : p.conciliacion}'
                            ' · ${p.monedaRecibida} ${p.montoRecibido}',
                          ),
                        ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  String _fecha(String iso) {
    final parsed = DateTime.tryParse(iso)?.toLocal();
    if (parsed == null) return iso;
    return DateFormat('dd/MM/yyyy HH:mm').format(parsed);
  }
}
