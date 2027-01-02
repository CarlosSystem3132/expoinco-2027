import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../models/sales_models.dart';
import '../services/api_client.dart';
import '../services/database_service.dart';
import '../services/sync_service.dart';
import '../widgets/aviso_sin_conexion.dart';

/// Reportes propios del ejecutivo (RF-23): ocupación general, oportunidades
/// por etapa, ventas, metas y exportación CSV.
class ReportsScreen extends StatefulWidget {
  const ReportsScreen({super.key});

  @override
  State<ReportsScreen> createState() => _ReportsScreenState();
}

class _ReportsScreenState extends State<ReportsScreen> {
  bool _loading = true;
  bool _exporting = false;
  String? _error;
  MisReportes? _data;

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
      final data = await SyncService.instance.leerConRespaldoLocal(
        (api, token) => api.misReportes(token),
      );
      if (mounted) setState(() => _data = data);
    } on ApiException catch (e) {
      // Sin conexión: el reporte se calcula con la copia local (docs/04, RNF-06).
      final local = await _reporteLocal();
      if (!mounted) return;
      setState(() {
        if (local != null) {
          _data = local;
          _error = null;
        } else {
          _error = e.mensaje;
        }
      });
    } catch (_) {
      final local = await _reporteLocal();
      if (!mounted) return;
      setState(() {
        if (local != null) {
          _data = local;
          _error = null;
        } else {
          _error = 'No se pudieron cargar tus reportes.';
        }
      });
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  /// Calcula el reporte con lo último sincronizado en SQLite.
  Future<MisReportes?> _reporteLocal() async {
    final stands = await DatabaseService.instance.getStandsDetalle();
    final plano = await DatabaseService.instance.getPlanoSync();
    final operaciones = await DatabaseService.instance.getOperaciones();
    final total = stands.isNotEmpty ? stands.length : plano.length;
    if (total == 0 && operaciones.isEmpty) return null;
    final disponibles = stands.isNotEmpty
        ? stands.where((s) => s.estado == 'disponible' && s.habilitado).length
        : plano.where((s) => s.estadoWeb == 'disponible').length;
    final porEtapa = <String, int>{};
    var ventas = 0;
    var monto = 0.0;
    for (final op in operaciones) {
      porEtapa[op.fase] = (porEtapa[op.fase] ?? 0) + 1;
      if (op.fase == 'vendido') {
        ventas++;
        monto += double.tryParse(op.total) ?? 0;
      }
    }
    return MisReportes(
      ocupacionPct: total == 0 ? 0 : double.parse((((total - disponibles) / total) * 100).toStringAsFixed(1)),
      disponibles: disponibles,
      totalStands: total,
      oportunidadesPorEtapa: porEtapa,
      ventasNumero: ventas,
      ventasMontoTotal: monto.toStringAsFixed(2),
    );
  }

  Future<void> _exportarCsv() async {
    setState(() => _exporting = true);
    try {
      final csv = await SyncService.instance.runWithAuth(
        (api, token) => api.exportarMisVentasCsv(token),
      );
      await Clipboard.setData(ClipboardData(text: csv));
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('CSV de mis ventas copiado al portapapeles.')),
      );
    } on ApiException catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.mensaje)));
    } finally {
      if (mounted) setState(() => _exporting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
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
                    const AvisoSinConexion(detalle: 'tus reportes'),
                    if (_data != null) ...[
                      Wrap(
                        spacing: 10,
                        runSpacing: 10,
                        children: [
                          _KpiCard(
                            label: 'Ocupación general',
                            value: '${_data!.ocupacionPct}%',
                            subtitle: '${_data!.disponibles}/${_data!.totalStands} disponibles',
                          ),
                          _KpiCard(
                            label: 'Mis ventas',
                            value: '${_data!.ventasNumero}',
                            subtitle: '${_data!.ventasMontoTotal} USD',
                          ),
                          if (_data!.metaVentas != null)
                            _KpiCard(
                              label: 'Meta ventas',
                              value: '${_data!.metaVentas}',
                              subtitle: _data!.metaMonto == null
                                  ? 'Sin meta en monto'
                                  : 'Meta: ${_data!.metaMonto} USD',
                            ),
                        ],
                      ),
                      const SizedBox(height: 16),
                      Text(
                        'Oportunidades por etapa',
                        style: Theme.of(context).textTheme.titleSmall?.copyWith(
                              fontWeight: FontWeight.w700,
                            ),
                      ),
                      const SizedBox(height: 8),
                      Card(
                        child: Column(
                          children: [
                            for (final entry in _data!.oportunidadesPorEtapa.entries)
                              ListTile(
                                dense: true,
                                title: Text(etiquetaFase(entry.key)),
                                trailing: Text(
                                  '${entry.value}',
                                  style: const TextStyle(fontWeight: FontWeight.w800),
                                ),
                              ),
                          ],
                        ),
                      ),
                      const SizedBox(height: 16),
                      FilledButton.tonalIcon(
                        onPressed: _exporting ? null : _exportarCsv,
                        icon: const Icon(Icons.download_rounded),
                        label: Text(_exporting ? 'Exportando...' : 'Exportar mis ventas (CSV)'),
                      ),
                    ],
                  ],
                ),
    );
  }
}

class _KpiCard extends StatelessWidget {
  const _KpiCard({
    required this.label,
    required this.value,
    required this.subtitle,
  });

  final String label;
  final String value;
  final String subtitle;

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    return SizedBox(
      width: 164,
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(label, style: TextStyle(fontSize: 12, color: cs.onSurfaceVariant)),
              const SizedBox(height: 4),
              Text(
                value,
                style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                      fontWeight: FontWeight.w800,
                    ),
              ),
              const SizedBox(height: 2),
              Text(subtitle, style: TextStyle(fontSize: 11, color: cs.onSurfaceVariant)),
            ],
          ),
        ),
      ),
    );
  }
}
