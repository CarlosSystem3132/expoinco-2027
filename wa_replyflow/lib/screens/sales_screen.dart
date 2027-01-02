import 'package:material_ui/material_ui.dart';

import '../widgets/liberar_controladores.dart';

import '../models/sales_models.dart';
import '../services/api_client.dart';
import '../services/database_service.dart';
import '../services/sync_service.dart';
import '../widgets/aviso_sin_conexion.dart';
import 'operacion_detalle_screen.dart';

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
      final results = await SyncService.instance.leerConRespaldoLocal(
        (api, token) => Future.wait([
          api.listarOperaciones(token),
          api.listarStands(token),
        ]),
      );
      if (!mounted) return;
      setState(() {
        _operaciones = results[0] as List<OperacionDetalle>;
      });
    } on ApiException catch (e) {
      // Sin conexión: se muestra la copia local de las operaciones, en solo lectura
      // (docs/04 «Sin conexión se consulta lo guardado», RNF-06).
      await _cargarDeCopiaLocal();
      if (!mounted) return;
      if (_operaciones.isEmpty) setState(() => _error = e.mensaje);
    } catch (_) {
      await _cargarDeCopiaLocal();
      if (!mounted) return;
      if (_operaciones.isEmpty) {
        setState(() => _error = 'No se pudieron cargar las operaciones.');
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  /// Arma la lista desde lo último sincronizado en SQLite.
  Future<void> _cargarDeCopiaLocal() async {
    final locales = await DatabaseService.instance.getOperaciones();
    if (!mounted) return;
    setState(() {
      _operaciones = locales
          .map((o) => OperacionDetalle(
                id: o.id,
                codigo: o.codigo,
                empresaId: o.empresaId,
                fase: o.fase,
                subtotal: o.total,
                descuentoPct: '0.00',
                total: o.total,
                extensiones: 0,
                venceEn: o.venceEn,
                stands: [
                  for (final codigo in o.stands)
                    OperacionLinea(
                      standId: codigo,
                      codigo: codigo,
                      precioAplicado: '0.00',
                      activo: true,
                    ),
                ],
              ))
          .toList();
      _error = null;
    });
  }

  /// RNF-06: sin internet no se registra ningún cambio ni pago.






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
                    const AvisoSinConexion(detalle: 'tus operaciones'),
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
                          clipBehavior: Clip.antiAlias,
                          child: InkWell(
                          onTap: () async {
                            final cambio = await OperacionDetalleScreen.abrir(context, op);

                            if (!mounted) return;

                            if (cambio == true) {
                              await _load();
                            }
                          },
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
                                const SizedBox(height: 10),
                                Align(
                                  alignment: Alignment.centerLeft,
                                  child: FilledButton.tonalIcon(
                                    onPressed: () async {
                                      final cambio = await OperacionDetalleScreen.abrir(context, op);

                                      if (!mounted) return;

                                      if (cambio == true) {
                                        await _load();
                                      }
                                    },
                                    icon: const Icon(Icons.open_in_new_rounded, size: 16),
                                    label: const Text('Abrir ficha y acciones'),
                                  ),
                                ),
                              ],
                            ),
                          ),
                          ),
                        ),
                  ],
                ),
    );
  }
}

/// Formulario modal reutilizable para iniciar una negociación/venta directa desde
/// Plano (RF-20, docs/03 §4). Al confirmar devuelve la operación creada para abrir
/// su ficha completa: registrar pago con comprobante, generar el contrato,
/// compartirlo, extender o cancelar (petición del propietario).
Future<OperacionDetalle?> showIniciarNegociacionSheet(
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
    return null;
  }

  String empresaId = preselectedEmpresaId ?? empresas.first.id;
  String? paqueteId;
  String formaPago = '2_cuotas';
  final descuentoCtrl = TextEditingController();
  final contactoCtrl = TextEditingController();
  final cargoCtrl = TextEditingController();
  final primeraCuotaCtrl = TextEditingController();
  DateTime? fechaSaldo;
  bool submitting = false;
  String? error;
  final idemKey = SyncService.newIdempotencyKey('neg');

  // Descuento máximo que el Admin permite a los ejecutivos (docs/07): se consulta
  // antes de abrir el formulario para mostrarlo desde el primer momento.
  String? descuentoMax;
  try {
    descuentoMax = await SyncService.instance.runWithAuth(
      (api, token) => api.descuentoPermitido(accessToken: token),
    );
  } catch (_) {
    // sin conexión o sin permiso: se muestra el texto genérico
  }
  if (!context.mounted) return null;
  // Estimación para guiar el monto mínimo de la primera cuota (50 %).
  double estimado = 0;
  for (final st in selectedStands) {
    estimado += double.tryParse(st.precioBase) ?? 0;
  }
  final minimoPrimera = (estimado / 2).toStringAsFixed(2);

  final result = await showModalBottomSheet<OperacionDetalle>(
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
                    DropdownMenuItem(
                      value: e.id,
                      child: Text(e.razonSocial, overflow: TextOverflow.ellipsis),
                    ),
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
              if (formaPago == '2_cuotas') ...[
                const SizedBox(height: 12),
                TextField(
                  controller: primeraCuotaCtrl,
                  keyboardType: const TextInputType.numberWithOptions(decimal: true),
                  decoration: InputDecoration(
                    labelText: 'Monto de la primera cuota (USD) *',
                    helperText: 'Mínimo $minimoPrimera USD (50 % de $estimado USD estimados)',
                    border: const OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 12),
                InkWell(
                  onTap: () async {
                    final ahora = DateTime.now();
                    final elegida = await showDatePicker(
                      context: ctx,
                      initialDate: fechaSaldo ?? ahora.add(const Duration(days: 7)),
                      firstDate: ahora,
                      lastDate: ahora.add(const Duration(days: 365)),
                      helpText: 'Fecha comprometida de la segunda cuota',
                    );
                    if (elegida != null) setLocal(() => fechaSaldo = elegida);
                  },
                  child: InputDecorator(
                    decoration: const InputDecoration(
                      labelText: 'Fecha de la segunda cuota o saldo *',
                      helperText: 'No puede pasar de la fecha tope del saldo (15 días antes de la feria)',
                      border: OutlineInputBorder(),
                      suffixIcon: Icon(Icons.calendar_month_outlined),
                    ),
                    child: Text(
                      fechaSaldo == null
                          ? 'Elegir fecha'
                          : '${fechaSaldo!.day.toString().padLeft(2, '0')}/${fechaSaldo!.month.toString().padLeft(2, '0')}/${fechaSaldo!.year}',
                    ),
                  ),
                ),
              ],
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: contactoCtrl,
                      decoration: const InputDecoration(
                        labelText: 'Contacto (opcional)',
                        border: OutlineInputBorder(),
                      ),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: TextField(
                      controller: cargoCtrl,
                      decoration: const InputDecoration(
                        labelText: 'Cargo (opcional)',
                        border: OutlineInputBorder(),
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              TextField(
                controller: descuentoCtrl,
                keyboardType: const TextInputType.numberWithOptions(decimal: true),
                decoration: InputDecoration(
                  labelText: 'Descuento % permitido (opcional)',
                  helperText: descuentoMax == null
                      ? 'Dentro del máximo fijado por el Admin; fuera de él requiere ampliación.'
                      : 'Máximo permitido por el Admin: $descuentoMax %',
                  border: const OutlineInputBorder(),
                ),
              ),
              const SizedBox(height: 10),
              Text(
                'Al confirmar se abre la ficha de la negociación, donde podrás registrar el pago '
                'con su comprobante, generar y compartir el contrato, extender o cancelar.',
                style: TextStyle(fontSize: 12, color: Theme.of(ctx).colorScheme.onSurfaceVariant),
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
                        if (formaPago == '2_cuotas') {
                          final cuota = double.tryParse(primeraCuotaCtrl.text.trim());
                          if (cuota == null || cuota <= 0) {
                            setLocal(() => error = 'Ingresa el monto de la primera cuota.');
                            return;
                          }
                          if (estimado > 0 && cuota < estimado / 2) {
                            setLocal(() => error =
                                'La primera cuota no puede ser menor al 50 % ($minimoPrimera USD).');
                            return;
                          }
                          if (fechaSaldo == null) {
                            setLocal(() => error =
                                'Elige la fecha comprometida de la segunda cuota o saldo.');
                            return;
                          }
                        }
                        setLocal(() {
                          submitting = true;
                          error = null;
                        });
                        try {
                          final creada = await SyncService.instance.runWithAuth(
                            (api, token) => api.iniciarNegociacion(
                              accessToken: token,
                              empresaId: empresaId,
                              stands: selectedStands
                                  .map((s) => {'stand_id': s.id, 'paquete_id': paqueteId})
                                  .toList(),
                              formaPago: formaPago,
                              descuentoPct: descuentoCtrl.text,
                              contactoNombre: contactoCtrl.text,
                              contactoCargo: cargoCtrl.text,
                              montoPrimeraCuota: formaPago == '2_cuotas' ? primeraCuotaCtrl.text : null,
                              fechaCompromisoSaldo: formaPago == '2_cuotas' && fechaSaldo != null
                                  ? '${fechaSaldo!.year}-${fechaSaldo!.month.toString().padLeft(2, '0')}-${fechaSaldo!.day.toString().padLeft(2, '0')}'
                                  : null,
                              idempotencyKey: idemKey,
                            ),
                          );
                          if (ctx.mounted) Navigator.pop(ctx, creada);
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
  Future<void>.delayed(const Duration(milliseconds: 600), () {
    liberarControladores([descuentoCtrl, contactoCtrl, cargoCtrl, primeraCuotaCtrl]);
  });
  return result;
}
