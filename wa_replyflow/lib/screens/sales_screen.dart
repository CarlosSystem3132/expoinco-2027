import 'package:material_ui/material_ui.dart';

import '../models/sales_models.dart';
import '../services/api_client.dart';
import '../services/sync_service.dart';

/// Gestión de bloqueos, negociaciones, reservas, ventas y pagos del ejecutivo
/// (RF-20, RF-35, RF-36). Toda escritura va directo a la API: sin internet no registra ventas.
class SalesScreen extends StatefulWidget {
  const SalesScreen({super.key});

  @override
  State<SalesScreen> createState() => _SalesScreenState();
}

class _SalesScreenState extends State<SalesScreen> {
  bool _loading = true;
  String? _error;
  String _faseFilter = 'todas';
  List<OperacionDetalle> _operaciones = const [];
  List<StandDetalle> _stands = const [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final results = await SyncService.instance.runWithAuth(
        (api, token) => Future.wait([
          api.listarOperaciones(token),
          api.listarStands(token),
        ]),
      );
      if (!mounted) return;
      setState(() {
        _operaciones = results[0] as List<OperacionDetalle>;
        _stands = results[1] as List<StandDetalle>;
      });
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.mensaje);
    } catch (_) {
      if (mounted) setState(() => _error = 'No se pudieron cargar las operaciones.');
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _registrarPago(OperacionDetalle op) async {
    final montoCtrl = TextEditingController();
    final txCtrl = TextEditingController();
    String moneda = 'USD';
    String formaPago = op.formaPago ?? '2_cuotas';
    final key = SyncService.newIdempotencyKey('pago-${op.id}');

    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setLocal) => AlertDialog(
          title: Text('Registrar pago · ${op.codigo}'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text('Total operación: ${op.total} USD'),
                const SizedBox(height: 12),
                TextField(
                  controller: montoCtrl,
                  keyboardType: const TextInputType.numberWithOptions(decimal: true),
                  decoration: const InputDecoration(
                    labelText: 'Monto *',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 10),
                DropdownButtonFormField<String>(
                  initialValue: moneda,
                  decoration: const InputDecoration(
                    labelText: 'Moneda',
                    border: OutlineInputBorder(),
                  ),
                  items: const [
                    DropdownMenuItem(value: 'USD', child: Text('USD')),
                    DropdownMenuItem(value: 'Bs', child: Text('Bs.')),
                  ],
                  onChanged: (v) => setLocal(() => moneda = v ?? 'USD'),
                ),
                const SizedBox(height: 10),
                DropdownButtonFormField<String>(
                  initialValue: formaPago,
                  decoration: const InputDecoration(
                    labelText: 'Forma de pago',
                    border: OutlineInputBorder(),
                  ),
                  items: const [
                    DropdownMenuItem(value: 'contado', child: Text('Contado')),
                    DropdownMenuItem(value: '2_cuotas', child: Text('2 cuotas (≥ 50 % cuota 1)')),
                  ],
                  onChanged: (v) => setLocal(() => formaPago = v ?? '2_cuotas'),
                ),
                const SizedBox(height: 10),
                TextField(
                  controller: txCtrl,
                  decoration: const InputDecoration(
                    labelText: 'N.º transacción o recibo *',
                    border: OutlineInputBorder(),
                  ),
                ),
              ],
            ),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancelar')),
            FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Registrar')),
          ],
        ),
      ),
    );

    if (ok == true) {
      if (montoCtrl.text.trim().isEmpty || txCtrl.text.trim().isEmpty) {
        _snack('Indica monto y número de transacción.');
      } else {
        await _runAction(() => SyncService.instance.runWithAuth(
              (api, token) => api.registrarPago(
                accessToken: token,
                operacionId: op.id,
                monto: montoCtrl.text,
                moneda: moneda,
                numeroTransaccion: txCtrl.text,
                formaPago: formaPago,
                idempotencyKey: key,
              ),
            ));
      }
    }
    montoCtrl.dispose();
    txCtrl.dispose();
  }

  Future<void> _verPagos(OperacionDetalle op) async {
    try {
      final results = await SyncService.instance.runWithAuth(
        (api, token) => Future.wait([
          api.saldoOperacion(accessToken: token, operacionId: op.id),
          api.listarPagos(accessToken: token, operacionId: op.id),
        ]),
      );
      if (!mounted) return;
      final saldo = results[0] as SaldoOperacion;
      final pagos = results[1] as List<PagoDetalle>;
      await showModalBottomSheet<void>(
        context: context,
        showDragHandle: true,
        builder: (ctx) => Padding(
          padding: const EdgeInsets.fromLTRB(16, 0, 16, 24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                'Pagos y saldo · ${op.codigo}',
                style: Theme.of(ctx).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700),
              ),
              const SizedBox(height: 8),
              Text('Total: ${saldo.total} USD · Pagado: ${saldo.pagado} USD · Saldo: ${saldo.saldo} USD'),
              const Divider(height: 20),
              if (pagos.isEmpty)
                const Padding(
                  padding: EdgeInsets.symmetric(vertical: 16),
                  child: Text('Sin pagos registrados.', textAlign: TextAlign.center),
                )
              else
                Flexible(
                  child: ListView(
                    shrinkWrap: true,
                    children: [
                      for (final p in pagos)
                        ListTile(
                          dense: true,
                          title: Text('Pago #${p.numero} · ${p.montoUsd} USD (${p.monedaRecibida} ${p.montoRecibido})'),
                          subtitle: Text('Tx: ${p.numeroTransaccion} · ${p.anulado ? "Anulado" : p.conciliacion}'),
                        ),
                    ],
                  ),
                ),
            ],
          ),
        ),
      );
    } on ApiException catch (e) {
      _snack(e.mensaje);
    }
  }

  Future<void> _extender(OperacionDetalle op) async {
    await _runAction(() => SyncService.instance.runWithAuth(
          (api, token) => api.extenderOperacion(
            accessToken: token,
            operacionId: op.id,
          ),
        ));
  }

  Future<void> _cancelar(OperacionDetalle op) async {
    final ctrl = TextEditingController();
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('Cancelar ${op.codigo}'),
        content: TextField(
          controller: ctrl,
          maxLines: 2,
          decoration: const InputDecoration(
            labelText: 'Motivo obligatorio *',
            border: OutlineInputBorder(),
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Volver')),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Cancelar operación')),
        ],
      ),
    );
    if (ok == true && ctrl.text.trim().isNotEmpty) {
      await _runAction(() => SyncService.instance.runWithAuth(
            (api, token) => api.cancelarOperacion(
              accessToken: token,
              operacionId: op.id,
              motivo: ctrl.text,
            ),
          ));
    }
    ctrl.dispose();
  }

  Future<void> _cambiarStand(OperacionDetalle op) async {
    final actuales = op.standsActivos;
    final disponibles = _stands.where((s) => s.isDisponible).toList();
    if (actuales.isEmpty || disponibles.isEmpty) {
      _snack('No hay stands disponibles para cambiar.');
      return;
    }
    String standActualId = actuales.first.standId;
    String standNuevoId = disponibles.first.id;
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setLocal) => AlertDialog(
          title: Text('Cambiar stand · ${op.codigo}'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              DropdownButtonFormField<String>(
                initialValue: standActualId,
                decoration: const InputDecoration(labelText: 'Stand actual', border: OutlineInputBorder()),
                items: [
                  for (final s in actuales)
                    DropdownMenuItem(value: s.standId, child: Text(s.codigo ?? s.standId)),
                ],
                onChanged: (v) => setLocal(() => standActualId = v ?? standActualId),
              ),
              const SizedBox(height: 12),
              DropdownButtonFormField<String>(
                initialValue: standNuevoId,
                decoration: const InputDecoration(labelText: 'Nuevo stand disponible', border: OutlineInputBorder()),
                items: [
                  for (final s in disponibles)
                    DropdownMenuItem(value: s.id, child: Text('${s.codigo} (Sector ${s.sector})')),
                ],
                onChanged: (v) => setLocal(() => standNuevoId = v ?? standNuevoId),
              ),
            ],
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancelar')),
            FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Cambiar')),
          ],
        ),
      ),
    );
    if (ok == true) {
      await _runAction(() => SyncService.instance.runWithAuth(
            (api, token) => api.cambiarStand(
              accessToken: token,
              operacionId: op.id,
              standActualId: standActualId,
              standNuevoId: standNuevoId,
            ),
          ));
    }
  }

  Future<void> _runAction(Future<Object?> Function() action) async {
    try {
      await action();
      if (!mounted) return;
      _snack('Operación actualizada.');
      await _load();
      await SyncService.instance.syncNow();
    } on ApiException catch (e) {
      _snack(e.mensaje);
    } catch (_) {
      _snack('No se pudo completar la acción.');
    }
  }

  void _snack(String msg) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final filtered = _faseFilter == 'todas'
        ? _operaciones
        : _operaciones.where((o) => o.fase == _faseFilter).toList();

    return RefreshIndicator(
      onRefresh: _load,
      child: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? ListView(
                  padding: const EdgeInsets.all(24),
                  children: [
                    Card(
                      color: cs.errorContainer,
                      child: Padding(
                        padding: const EdgeInsets.all(16),
                        child: Column(
                          children: [
                            Text(_error!, style: TextStyle(color: cs.onErrorContainer)),
                            const SizedBox(height: 8),
                            FilledButton(onPressed: _load, child: const Text('Reintentar')),
                          ],
                        ),
                      ),
                    ),
                  ],
                )
              : ListView(
                  padding: const EdgeInsets.all(16),
                  children: [
                    SingleChildScrollView(
                      scrollDirection: Axis.horizontal,
                      child: Row(
                        children: [
                          for (final item in const [
                            ('todas', 'Todas'),
                            ('bloqueado', 'Bloqueado'),
                            ('en_negociacion', 'Negociación'),
                            ('reservado', 'Reservado'),
                            ('vendido', 'Vendido'),
                          ])
                            Padding(
                              padding: const EdgeInsets.only(right: 8),
                              child: ChoiceChip(
                                label: Text(item.$2),
                                selected: _faseFilter == item.$1,
                                onSelected: (_) => setState(() => _faseFilter = item.$1),
                              ),
                            ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 12),
                    if (filtered.isEmpty)
                      const Padding(
                        padding: EdgeInsets.all(24),
                        child: Center(child: Text('No hay operaciones en esta etapa.')),
                      )
                    else
                      for (final op in filtered)
                        Card(
                          margin: const EdgeInsets.only(bottom: 12),
                          child: Padding(
                            padding: const EdgeInsets.all(14),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  children: [
                                    Expanded(
                                      child: Text(
                                        '${op.codigo} · ${etiquetaFase(op.fase)}',
                                        style: const TextStyle(fontWeight: FontWeight.w800),
                                      ),
                                    ),
                                    Text(
                                      '${op.total} USD',
                                      style: TextStyle(
                                        fontWeight: FontWeight.w700,
                                        color: cs.primary,
                                      ),
                                    ),
                                  ],
                                ),
                                const SizedBox(height: 4),
                                Text(
                                  'Stands: ${op.standsActivos.map((s) => s.codigo ?? s.standId).join(", ")}',
                                  style: TextStyle(color: cs.onSurfaceVariant),
                                ),
                                const SizedBox(height: 10),
                                Wrap(
                                  spacing: 8,
                                  runSpacing: 6,
                                  children: [
                                    if (op.fase == 'en_negociacion' || op.fase == 'reservado')
                                      FilledButton.tonalIcon(
                                        onPressed: () => _registrarPago(op),
                                        icon: const Icon(Icons.payments_outlined, size: 16),
                                        label: const Text('Registrar pago'),
                                      ),
                                    OutlinedButton.icon(
                                      onPressed: () => _verPagos(op),
                                      icon: const Icon(Icons.receipt_long_outlined, size: 16),
                                      label: const Text('Pagos'),
                                    ),
                                    if (op.fase == 'en_negociacion')
                                      OutlinedButton(
                                        onPressed: () => _extender(op),
                                        child: const Text('Extender 3d'),
                                      ),
                                    if (op.fase == 'bloqueado' || op.fase == 'en_negociacion')
                                      OutlinedButton(
                                        onPressed: () => _cambiarStand(op),
                                        child: const Text('Cambiar stand'),
                                      ),
                                    if (op.fase == 'bloqueado' || op.fase == 'en_negociacion')
                                      TextButton(
                                        onPressed: () => _cancelar(op),
                                        child: Text('Cancelar', style: TextStyle(color: cs.error)),
                                      ),
                                  ],
                                ),
                              ],
                            ),
                          ),
                        ),
                  ],
                ),
    );
  }
}

/// Formulario modal reutilizable para iniciar una negociación/venta directa desde
/// Plano o ficha de Empresa (RF-20, docs/03 §4).
Future<bool?> showIniciarNegociacionSheet(
  BuildContext context, {
  required List<StandDetalle> selectedStands,
  required List<PaqueteDetalle> paquetes,
  String? preselectedEmpresaId,
}) async {
  final empresas = SyncService.instance.empresas;
  if (empresas.isEmpty) {
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(content: Text('Primero registra o sincroniza una empresa en tu cartera.')),
    );
    return false;
  }

  String empresaId = preselectedEmpresaId ?? empresas.first.id;
  String? paqueteId;
  String formaPago = '2_cuotas';
  final descuentoCtrl = TextEditingController();
  bool submitting = false;
  String? error;
  final idemKey = SyncService.newIdempotencyKey('neg');

  final result = await showModalBottomSheet<bool>(
    context: context,
    isScrollControlled: true,
    showDragHandle: true,
    builder: (ctx) => StatefulBuilder(
      builder: (ctx, setLocal) => Padding(
        padding: EdgeInsets.fromLTRB(
          16,
          0,
          16,
          MediaQuery.of(ctx).viewInsets.bottom + 24,
        ),
        child: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                'Iniciar negociación (${selectedStands.length} stand/s)',
                style: Theme.of(ctx).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800),
              ),
              const SizedBox(height: 6),
              Text('Stands: ${selectedStands.map((s) => s.codigo).join(", ")}'),
              const SizedBox(height: 14),
              DropdownButtonFormField<String>(
                initialValue: empresaId,
                decoration: const InputDecoration(labelText: 'Empresa *', border: OutlineInputBorder()),
                items: [
                  for (final e in empresas)
                    DropdownMenuItem(value: e.id, child: Text(e.razonSocial)),
                ],
                onChanged: (v) => setLocal(() => empresaId = v ?? empresaId),
              ),
              const SizedBox(height: 12),
              DropdownButtonFormField<String?>(
                initialValue: paqueteId,
                decoration: const InputDecoration(labelText: 'Paquete (opcional)', border: OutlineInputBorder()),
                items: [
                  const DropdownMenuItem(value: null, child: Text('Por stand (Básico por defecto)')),
                  for (final p in paquetes.where((x) => x.activo))
                    DropdownMenuItem(
                      value: p.id,
                      child: Text('${p.nombre} · ${p.standsIncluidos} stand(s) · ${p.precio} USD'),
                    ),
                ],
                onChanged: (v) => setLocal(() => paqueteId = v),
              ),
              const SizedBox(height: 12),
              DropdownButtonFormField<String>(
                initialValue: formaPago,
                decoration: const InputDecoration(labelText: 'Forma de pago *', border: OutlineInputBorder()),
                items: const [
                  DropdownMenuItem(value: 'contado', child: Text('Contado')),
                  DropdownMenuItem(value: '2_cuotas', child: Text('2 cuotas')),
                ],
                onChanged: (v) => setLocal(() => formaPago = v ?? '2_cuotas'),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: descuentoCtrl,
                keyboardType: const TextInputType.numberWithOptions(decimal: true),
                decoration: const InputDecoration(
                  labelText: 'Descuento % permitido (opcional)',
                  border: OutlineInputBorder(),
                ),
              ),
              if (error != null) ...[
                const SizedBox(height: 10),
                Text(error!, style: TextStyle(color: Theme.of(ctx).colorScheme.error)),
              ],
              const SizedBox(height: 16),
              FilledButton.icon(
                onPressed: submitting
                    ? null
                    : () async {
                        setLocal(() {
                          submitting = true;
                          error = null;
                        });
                        try {
                          await SyncService.instance.runWithAuth(
                            (api, token) => api.iniciarNegociacion(
                              accessToken: token,
                              empresaId: empresaId,
                              stands: selectedStands
                                  .map((s) => {'stand_id': s.id, 'paquete_id': paqueteId})
                                  .toList(),
                              formaPago: formaPago,
                              descuentoPct: descuentoCtrl.text,
                              idempotencyKey: idemKey,
                            ),
                          );
                          if (ctx.mounted) Navigator.pop(ctx, true);
                        } on ApiException catch (e) {
                          setLocal(() {
                            error = e.mensaje;
                            submitting = false;
                          });
                        } catch (_) {
                          setLocal(() {
                            error = 'No se pudo iniciar la negociación.';
                            submitting = false;
                          });
                        }
                      },
                icon: const Icon(Icons.check_rounded),
                label: Text(submitting ? 'Guardando...' : 'Confirmar negociación'),
              ),
            ],
          ),
        ),
      ),
    ),
  );
  descuentoCtrl.dispose();
  return result;
}
