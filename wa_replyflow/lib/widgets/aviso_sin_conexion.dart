import 'package:intl/intl.dart';
import 'package:material_ui/material_ui.dart';

import '../services/sync_service.dart';

/// Franja ámbar «Sin conexión» que corona las pantallas cuando la última llamada a la
/// API falló por falta de internet (RNF-06, docs/04: «Sin conexión se consulta lo
/// guardado, pero no se cambian estados ni se registran ventas»). Muestra la fecha de
/// la copia local que se está viendo y un botón para reintentar.
class AvisoSinConexion extends StatelessWidget {
  const AvisoSinConexion({super.key, this.detalle});

  /// Qué se está mostrando de la copia local (p. ej. «el plano», «tus ventas»).
  final String? detalle;

  String _fecha(String? iso) {
    if (iso == null || iso.isEmpty) return 'nunca';
    final parsed = DateTime.tryParse(iso)?.toLocal();
    if (parsed == null) return iso;
    return DateFormat('dd/MM HH:mm').format(parsed);
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: SyncService.instance,
      builder: (context, _) {
        final sync = SyncService.instance;
        if (!sync.sinConexion) return const SizedBox.shrink();
        return Container(
          width: double.infinity,
          margin: const EdgeInsets.only(bottom: 10),
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
          decoration: BoxDecoration(
            color: const Color(0xFF3B2F00),
            border: Border.all(color: const Color(0xFFFAB800), width: 1),
            borderRadius: BorderRadius.circular(10),
          ),
          child: Row(
            children: [
              const Icon(Icons.cloud_off_rounded, color: Color(0xFFFAB800), size: 20),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      'Sin conexión — mostrando tu copia local',
                      style: TextStyle(
                        color: Color(0xFFFAB800),
                        fontWeight: FontWeight.w700,
                        fontSize: 13,
                      ),
                    ),
                    Text(
                      '${detalle == null ? '' : 'Viendo $detalle guardado. '}'
                      'Última sincronización: ${_fecha(sync.ultimaSync)}. '
                      'No se registran ventas ni cambios de estado sin internet.',
                      style: const TextStyle(color: Color(0xFFE8E4D8), fontSize: 11.5),
                    ),
                  ],
                ),
              ),
              TextButton(
                onPressed: sync.syncing ? null : () => SyncService.instance.syncNow(),
                child: sync.syncing
                    ? const SizedBox(
                        width: 14,
                        height: 14,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Text('Reintentar', style: TextStyle(color: Color(0xFFFAB800))),
              ),
            ],
          ),
        );
      },
    );
  }
}
