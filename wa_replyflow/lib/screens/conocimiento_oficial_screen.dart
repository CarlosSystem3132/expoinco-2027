import 'package:intl/intl.dart';
import 'package:material_ui/material_ui.dart';

import '../models/chatbot_models.dart';
import '../services/chatbot_service.dart';
import '../services/database_service.dart';

/// Conocimiento oficial del ChatBot EXPOINCO (docs/08 «Orden de respuesta»):
/// reglas obligatorias publicadas por el Admin y guiones con datos en vivo
/// (evento, paquetes con precios, promociones y plano). Solo lectura: lo publica
/// el Admin y la app lo consume (RF-10, RF-25).
class ConocimientoOficialScreen extends StatefulWidget {
  const ConocimientoOficialScreen({super.key});

  @override
  State<ConocimientoOficialScreen> createState() => _ConocimientoOficialScreenState();
}

class _ConocimientoOficialScreenState extends State<ConocimientoOficialScreen> {
  bool _sincronizando = false;
  String? _error;
  int _standsDisponibles = 0;
  int _standsTotales = 0;

  @override
  void initState() {
    super.initState();
    ChatbotService.instance.recargarDesdeLocal();
    _contarStands();
  }

  Future<void> _contarStands() async {
    final db = await DatabaseService.instance.database;
    final total = await db.rawQuery('SELECT COUNT(*) FROM sync_plano');
    final disponibles =
        await db.rawQuery("SELECT COUNT(*) FROM sync_plano WHERE estado_web = 'disponible'");
    if (!mounted) return;
    setState(() {
      _standsTotales = total.isEmpty ? 0 : ((total.first.values.first as num?)?.toInt() ?? 0);
      _standsDisponibles =
          disponibles.isEmpty ? 0 : ((disponibles.first.values.first as num?)?.toInt() ?? 0);
    });
  }

  Future<void> _sincronizar() async {
    setState(() {
      _sincronizando = true;
      _error = null;
    });
    try {
      await ChatbotService.instance.sincronizarContexto();
      await _contarStands();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Conocimiento oficial actualizado desde la API.')),
        );
      }
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _sincronizando = false);
    }
  }

  String _fecha(String? iso) {
    if (iso == null || iso.isEmpty) return 'nunca';
    final parsed = DateTime.tryParse(iso)?.toLocal();
    if (parsed == null) return iso;
    return DateFormat('dd/MM/yyyy HH:mm').format(parsed);
  }

  String _soloFecha(String iso) => iso.length >= 10 ? iso.substring(0, 10) : iso;

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    return ListenableBuilder(
      listenable: ChatbotService.instance,
      builder: (context, _) {
        final servicio = ChatbotService.instance;
        final ContextoChatbot? contexto = servicio.contexto;
        return RefreshIndicator(
          onRefresh: _sincronizar,
          child: ListView(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 40),
            children: [
              Card(
                elevation: 0,
                color: cs.surfaceContainerLow,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(16),
                  side: BorderSide(color: cs.outlineVariant),
                ),
                child: Padding(
                  padding: const EdgeInsets.all(14),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Icon(Icons.verified_rounded,
                              color: contexto != null ? Colors.green.shade600 : Colors.orange.shade700),
                          const SizedBox(width: 10),
                          Expanded(
                            child: Text(
                              contexto != null
                                  ? 'Sincronizado: ${_fecha(servicio.contextoActualizadoEn)}'
                                  : 'Sin sincronizar todavía',
                              style: const TextStyle(fontWeight: FontWeight.w700),
                            ),
                          ),
                          FilledButton.tonalIcon(
                            onPressed: _sincronizando ? null : _sincronizar,
                            icon: _sincronizando
                                ? const SizedBox(
                                    width: 14,
                                    height: 14,
                                    child: CircularProgressIndicator(strokeWidth: 2),
                                  )
                                : const Icon(Icons.sync_rounded, size: 18),
                            label: const Text('Actualizar'),
                          ),
                        ],
                      ),
                      if (_error != null) ...[
                        const SizedBox(height: 8),
                        Text(_error!, style: TextStyle(color: cs.error, fontSize: 12)),
                      ],
                      const SizedBox(height: 6),
                      Text(
                        'El ChatBot solo cita cifras de este contexto (docs/08). Sin datos frescos, '
                        'deriva la consulta al ejecutivo.',
                        style: TextStyle(fontSize: 12, color: cs.onSurfaceVariant),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 16),
              Text('Reglas obligatorias de EMC',
                  style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700)),
              const SizedBox(height: 6),
              if (contexto == null || contexto.reglasObligatorias.isEmpty)
                const _Vacio('El Admin aún no publica reglas obligatorias.')
              else
                for (final regla in contexto.reglasObligatorias)
                  Card(
                    elevation: 0,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(14),
                      side: BorderSide(color: cs.outlineVariant),
                    ),
                    child: ListTile(
                      leading: const Icon(Icons.gavel_rounded),
                      title: Text(regla.titulo),
                      subtitle: Text(regla.texto),
                    ),
                  ),
              const SizedBox(height: 16),
              Text('Guiones con datos en vivo',
                  style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700)),
              const SizedBox(height: 6),
              if (contexto?.evento != null)
                Card(
                  elevation: 0,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(14),
                    side: BorderSide(color: cs.outlineVariant),
                  ),
                  child: ListTile(
                    leading: const Icon(Icons.event_rounded),
                    title: Text(contexto!.evento!.nombre),
                    subtitle: Text(
                      'Del ${_soloFecha(contexto.evento!.fechaInicio)} al ${_soloFecha(contexto.evento!.fechaFin)}'
                      ' · ${contexto.evento!.lugar}',
                    ),
                  ),
                ),
              if (contexto != null && contexto.paquetes.isNotEmpty)
                Card(
                  elevation: 0,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(14),
                    side: BorderSide(color: cs.outlineVariant),
                  ),
                  child: Padding(
                    padding: const EdgeInsets.all(14),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text('Paquetes oficiales',
                            style: TextStyle(fontWeight: FontWeight.w700)),
                        const SizedBox(height: 6),
                        for (final GuionPaquete p in contexto.paquetes)
                          Padding(
                            padding: const EdgeInsets.only(bottom: 8),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  '${p.nombre}: ${p.precio} USD · ${p.standsIncluidos} '
                                  '${p.standsIncluidos == 1 ? "stand" : "stands"}',
                                  style: const TextStyle(fontWeight: FontWeight.w600),
                                ),
                                if (p.beneficios.isNotEmpty)
                                  Text(
                                    p.beneficios.join(' · '),
                                    style: TextStyle(fontSize: 12, color: cs.onSurfaceVariant),
                                  ),
                              ],
                            ),
                          ),
                      ],
                    ),
                  ),
                ),
              if (contexto != null && contexto.promociones.isNotEmpty)
                Card(
                  elevation: 0,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(14),
                    side: BorderSide(color: cs.outlineVariant),
                  ),
                  child: Padding(
                    padding: const EdgeInsets.all(14),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text('Promociones vigentes',
                            style: TextStyle(fontWeight: FontWeight.w700)),
                        const SizedBox(height: 6),
                        for (final promo in contexto.promociones)
                          ListTile(
                            dense: true,
                            contentPadding: EdgeInsets.zero,
                            leading: const Icon(Icons.local_offer_rounded),
                            title: Text(promo.nombre),
                            subtitle: Text(promo.tipo == 'porcentaje'
                                ? '${promo.valor} % de rebaja'
                                : '${promo.valor} USD de rebaja'),
                          ),
                      ],
                    ),
                  ),
                ),
              Card(
                elevation: 0,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(14),
                  side: BorderSide(color: cs.outlineVariant),
                ),
                child: ListTile(
                  leading: const Icon(Icons.grid_view_rounded),
                  title: const Text('Plano sincronizado'),
                  subtitle: Text(
                    _standsTotales == 0
                        ? 'Sin plano sincronizado.'
                        : '$_standsDisponibles de $_standsTotales stands disponibles según la última sincronización.',
                  ),
                ),
              ),
              const SizedBox(height: 16),
              Text('Conocimiento oficial',
                  style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700)),
              const SizedBox(height: 6),
              if (contexto == null || contexto.conocimientoOficial.isEmpty)
                const _Vacio('Sin conocimiento oficial publicado.')
              else
                for (final item in contexto.conocimientoOficial)
                  Card(
                    elevation: 0,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(14),
                      side: BorderSide(color: cs.outlineVariant),
                    ),
                    child: ListTile(
                      leading: const Icon(Icons.menu_book_rounded),
                      title: Text(item.titulo),
                      subtitle: Text(item.texto),
                    ),
                  ),
            ],
          ),
        );
      },
    );
  }
}

class _Vacio extends StatelessWidget {
  final String texto;
  const _Vacio(this.texto);

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8),
      child: Text(texto, style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant)),
    );
  }
}
