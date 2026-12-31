import 'package:material_ui/material_ui.dart';

import '../models/sales_models.dart';
import '../services/api_client.dart';
import '../services/sync_service.dart';
import 'sales_screen.dart';

/// Plano interactivo del ejecutivo (RF-19, RF-20, docs/03 §3).
/// Muestra los 5 estados y solo permite seleccionar stands disponibles (sin máximo).
class FloorPlanScreen extends StatefulWidget {
  const FloorPlanScreen({super.key});

  @override
  State<FloorPlanScreen> createState() => _FloorPlanScreenState();
}

class _FloorPlanScreenState extends State<FloorPlanScreen> {
  bool _loading = true;
  String? _error;
  List<StandDetalle> _stands = const [];
  List<PaqueteDetalle> _paquetes = const [];
  String _estadoFilter = 'todos';
  final Set<String> _selectedIds = {};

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
          api.listarStands(token),
          api.listarPaquetes(token),
        ]),
      );
      if (!mounted) return;
      setState(() {
        _stands = results[0] as List<StandDetalle>;
        _paquetes = results[1] as List<PaqueteDetalle>;
        _selectedIds.removeWhere(
          (id) => !_stands.any((s) => s.id == id && s.isDisponible),
        );
      });
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.mensaje);
    } catch (_) {
      if (mounted) setState(() => _error = 'No se pudo cargar el plano.');
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Color _estadoColor(ColorScheme cs, String estado) {
    switch (estado) {
      case 'disponible':
        return Colors.green.shade600;
      case 'bloqueado':
        return Colors.amber.shade700;
      case 'en_negociacion':
        return Colors.orange.shade700;
      case 'reservado':
      case 'reserva':
        return Colors.blue.shade700;
      case 'vendido':
        return cs.error;
      default:
        return cs.outline;
    }
  }

  Future<void> _iniciarVentaConSeleccion() async {
    final selected = _stands.where((s) => _selectedIds.contains(s.id)).toList();
    if (selected.isEmpty) return;
    final created = await showIniciarNegociacionSheet(
      context,
      selectedStands: selected,
      paquetes: _paquetes,
    );
    if (created == true && mounted) {
      setState(() => _selectedIds.clear());
      await _load();
      await SyncService.instance.syncNow();
    }
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final filtered = _estadoFilter == 'todos'
        ? _stands
        : _stands.where((s) => s.estado == _estadoFilter).toList();

    final bySector = <String, List<StandDetalle>>{};
    for (final s in filtered) {
      bySector.putIfAbsent(s.sector, () => []).add(s);
    }

    return Scaffold(
      body: RefreshIndicator(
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
                    padding: const EdgeInsets.fromLTRB(16, 12, 16, 96),
                    children: [
                      SingleChildScrollView(
                        scrollDirection: Axis.horizontal,
                        child: Row(
                          children: [
                            for (final item in const [
                              ('todos', 'Todos'),
                              ('disponible', 'Disponible'),
                              ('bloqueado', 'Bloqueado'),
                              ('en_negociacion', 'Negociación'),
                              ('reservado', 'Reservado'),
                              ('vendido', 'Vendido'),
                            ])
                              Padding(
                                padding: const EdgeInsets.only(right: 8),
                                child: ChoiceChip(
                                  label: Text(item.$2),
                                  selected: _estadoFilter == item.$1,
                                  onSelected: (_) => setState(() => _estadoFilter = item.$1),
                                ),
                              ),
                          ],
                        ),
                      ),
                      const SizedBox(height: 12),
                      if (bySector.isEmpty)
                        const Padding(
                          padding: EdgeInsets.all(24),
                          child: Center(child: Text('No hay stands para este filtro.')),
                        )
                      else
                        for (final entry in bySector.entries) ...[
                          Padding(
                            padding: const EdgeInsets.only(top: 8, bottom: 6),
                            child: Text(
                              'Sector ${entry.key} (${entry.value.length})',
                              style: Theme.of(context).textTheme.titleSmall?.copyWith(
                                    fontWeight: FontWeight.w700,
                                  ),
                            ),
                          ),
                          Wrap(
                            spacing: 8,
                            runSpacing: 8,
                            children: [
                              for (final stand in entry.value)
                                _StandTile(
                                  stand: stand,
                                  selected: _selectedIds.contains(stand.id),
                                  color: _estadoColor(cs, stand.estado),
                                  onTap: stand.isDisponible
                                      ? () => setState(() {
                                            if (_selectedIds.contains(stand.id)) {
                                              _selectedIds.remove(stand.id);
                                            } else {
                                              _selectedIds.add(stand.id);
                                            }
                                          })
                                      : null,
                                ),
                            ],
                          ),
                        ],
                    ],
                  ),
      ),
      floatingActionButton: _selectedIds.isEmpty
          ? null
          : FloatingActionButton.extended(
              onPressed: _iniciarVentaConSeleccion,
              icon: const Icon(Icons.handshake_rounded),
              label: Text('Negociar (${_selectedIds.length})'),
            ),
    );
  }
}

class _StandTile extends StatelessWidget {
  const _StandTile({
    required this.stand,
    required this.selected,
    required this.color,
    this.onTap,
  });

  final StandDetalle stand;
  final bool selected;
  final Color color;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(10),
      child: Container(
        width: 84,
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 10),
        decoration: BoxDecoration(
          color: selected ? cs.primaryContainer : color.withValues(alpha: 0.14),
          borderRadius: BorderRadius.circular(10),
          border: Border.all(
            color: selected ? cs.primary : color,
            width: selected ? 2.2 : 1.2,
          ),
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              stand.codigo,
              style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 13),
            ),
            const SizedBox(height: 2),
            Text(
              stand.isDisponible ? '${stand.areaM2} m²' : etiquetaFase(stand.estado),
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: TextStyle(fontSize: 10, color: cs.onSurfaceVariant),
            ),
          ],
        ),
      ),
    );
  }
}
