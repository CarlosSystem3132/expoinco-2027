import 'package:intl/intl.dart';
import 'package:material_ui/material_ui.dart';

import '../models/agente_models.dart';
import '../services/agente_service.dart';

/// Alertas y notificaciones del ejecutivo (RF-27, docs/03 §3 «Inicio · alertas»):
/// bandeja de `/v1/notificaciones` con marcado de leídas y «leer todas».
class NotificacionesScreen extends StatefulWidget {
  const NotificacionesScreen({super.key});

  @override
  State<NotificacionesScreen> createState() => _NotificacionesScreenState();
}

class _NotificacionesScreenState extends State<NotificacionesScreen> {
  bool _cargando = true;
  String? _error;
  List<NotificacionDetalle> _items = const [];
  bool _soloNoLeidas = false;

  @override
  void initState() {
    super.initState();
    _cargar();
  }

  Future<void> _cargar() async {
    setState(() {
      _cargando = true;
      _error = null;
    });
    try {
      final items = await AgenteService.instance.notificaciones(soloNoLeidas: _soloNoLeidas);
      if (!mounted) return;
      setState(() => _items = items);
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _cargando = false);
    }
  }

  Future<void> _marcarLeida(NotificacionDetalle n) async {
    try {
      await AgenteService.instance.marcarLeida(n);
      await _cargar();
    } catch (_) {}
  }

  Future<void> _marcarTodas() async {
    try {
      await AgenteService.instance.marcarTodasLeidas();
      await _cargar();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Todas las notificaciones quedaron leídas.')),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('No se pudo: $e')));
      }
    }
  }

  IconData _icono(String tipo) => switch (tipo) {
        'chatbot' => Icons.smart_toy_rounded,
        'derivacion' => Icons.support_agent_rounded,
        'venta' => Icons.point_of_sale_rounded,
        'pago' => Icons.payments_rounded,
        'cuota' => Icons.schedule_rounded,
        'comunicado' => Icons.campaign_rounded,
        _ => Icons.notifications_rounded,
      };

  String _fecha(String? iso) {
    if (iso == null) return '';
    final parsed = DateTime.tryParse(iso)?.toLocal();
    if (parsed == null) return iso;
    return DateFormat('dd/MM HH:mm').format(parsed);
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 0),
          child: Row(
            children: [
              Flexible(
                child: FilterChip(
                  label: const Text('Solo sin leer', overflow: TextOverflow.ellipsis),
                  selected: _soloNoLeidas,
                  onSelected: (v) {
                    setState(() => _soloNoLeidas = v);
                    _cargar();
                  },
                ),
              ),
              const Spacer(),
              TextButton.icon(
                onPressed: _items.isEmpty ? null : _marcarTodas,
                icon: const Icon(Icons.done_all_rounded, size: 18),
                label: const Text('Leer todas'),
              ),
            ],
          ),
        ),
        Expanded(
          child: _cargando
              ? const Center(child: CircularProgressIndicator())
              : _error != null
                  ? Center(
                      child: Padding(
                        padding: const EdgeInsets.all(24),
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Text(_error!, textAlign: TextAlign.center),
                            const SizedBox(height: 8),
                            FilledButton.tonal(onPressed: _cargar, child: const Text('Reintentar')),
                          ],
                        ),
                      ),
                    )
                  : _items.isEmpty
                      ? Center(
                          child: Text(
                            'Sin notificaciones.',
                            style: TextStyle(color: cs.onSurfaceVariant),
                          ),
                        )
                      : RefreshIndicator(
                          onRefresh: _cargar,
                          child: ListView.builder(
                            padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
                            itemCount: _items.length,
                            itemBuilder: (_, i) {
                              final n = _items[i];
                              return Card(
                                elevation: 0,
                                color: n.leida ? null : cs.secondaryContainer,
                                shape: RoundedRectangleBorder(
                                  borderRadius: BorderRadius.circular(14),
                                  side: BorderSide(color: cs.outlineVariant),
                                ),
                                child: ListTile(
                                  leading: Icon(_icono(n.tipo), color: n.leida ? cs.outline : cs.primary),
                                  title: Text(
                                    n.titulo,
                                    style: TextStyle(
                                      fontWeight: n.leida ? FontWeight.w400 : FontWeight.w700,
                                    ),
                                  ),
                                  subtitle: Text(
                                    '${n.detalle ?? ''}${n.detalle != null ? '\n' : ''}${_fecha(n.creadoEn)}',
                                    maxLines: 4,
                                    overflow: TextOverflow.ellipsis,
                                  ),
                                  isThreeLine: n.detalle != null,
                                  trailing: n.leida
                                      ? null
                                      : IconButton(
                                          tooltip: 'Marcar leída',
                                          icon: const Icon(Icons.mark_email_read_outlined),
                                          onPressed: () => _marcarLeida(n),
                                        ),
                                  onTap: n.leida ? null : () => _marcarLeida(n),
                                ),
                              );
                            },
                          ),
                        ),
        ),
      ],
    );
  }
}
