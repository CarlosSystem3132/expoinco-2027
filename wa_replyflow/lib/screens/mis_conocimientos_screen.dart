import 'package:material_ui/material_ui.dart';

import '../widgets/liberar_controladores.dart';

import '../models/chatbot_models.dart';
import '../services/chatbot_service.dart';

/// Mis conocimientos propios (RF-25): el ejecutivo registra su propio conocimiento
/// (argumentarios, respuestas tipo, notas de producto). Es privado: se guarda en el
/// teléfono y se sincroniza con `perfil_ia` en la API, visible solo para él (RF-33).
class MisConocimientosScreen extends StatefulWidget {
  const MisConocimientosScreen({super.key});

  @override
  State<MisConocimientosScreen> createState() => _MisConocimientosScreenState();
}

class _MisConocimientosScreenState extends State<MisConocimientosScreen> {
  bool _sincronizando = false;

  @override
  void initState() {
    super.initState();
    ChatbotService.instance.recargarDesdeLocal();
  }

  Future<void> _editar({ConocimientoPropio? existente}) async {
    final tituloCtrl = TextEditingController(text: existente?.titulo ?? '');
    final textoCtrl = TextEditingController(text: existente?.texto ?? '');
    var activo = existente?.activo ?? true;

    final guardar = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setLocal) => AlertDialog(
          title: Text(existente == null ? 'Nuevo conocimiento' : 'Editar conocimiento'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                TextField(
                  controller: tituloCtrl,
                  decoration: const InputDecoration(
                    labelText: 'Título',
                    hintText: 'Ej. Beneficios del paquete Diamante',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 10),
                TextField(
                  controller: textoCtrl,
                  maxLines: 5,
                  decoration: const InputDecoration(
                    labelText: 'Contenido',
                    hintText: 'Lo que el ChatBot y tu agente deben saber.',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 6),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('Activo'),
                  value: activo,
                  onChanged: (v) => setLocal(() => activo = v),
                ),
              ],
            ),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancelar')),
            FilledButton(
              onPressed: () {
                if (tituloCtrl.text.trim().isNotEmpty && textoCtrl.text.trim().isNotEmpty) {
                  Navigator.pop(ctx, true);
                }
              },
              child: const Text('Guardar'),
            ),
          ],
        ),
      ),
    );

    if (guardar == true) {
      await ChatbotService.instance.guardarConocimiento(
        ConocimientoPropio(
          id: existente?.id ?? '',
          titulo: tituloCtrl.text,
          texto: textoCtrl.text,
          activo: activo,
        ),
      );
    }
    liberarControladores([tituloCtrl, textoCtrl]);
  }

  Future<void> _sincronizar() async {
    setState(() => _sincronizando = true);
    try {
      await ChatbotService.instance.sincronizarConocimientos();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Conocimientos sincronizados con la API (privados para ti).')),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('No se pudo sincronizar: $e')),
        );
      }
    } finally {
      if (mounted) setState(() => _sincronizando = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    return Scaffold(
      body: ListenableBuilder(
        listenable: ChatbotService.instance,
        builder: (context, _) {
          final items = ChatbotService.instance.conocimientos;
          return ListView(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 96),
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
                      const Text(
                        'Tus conocimientos son privados: solo tú los ves y acompañan a tu ChatBot y a tu '
                        'agente. Nunca se comparten con otros ejecutivos (RF-25, RF-33).',
                        style: TextStyle(fontSize: 13),
                      ),
                      const SizedBox(height: 10),
                      Row(
                        children: [
                          FilledButton.tonalIcon(
                            onPressed: _sincronizando ? null : _sincronizar,
                            icon: _sincronizando
                                ? const SizedBox(
                                    width: 14,
                                    height: 14,
                                    child: CircularProgressIndicator(strokeWidth: 2),
                                  )
                                : const Icon(Icons.cloud_sync_rounded, size: 18),
                            label: const Text('Sincronizar con la API'),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 12),
              if (items.isEmpty)
                Padding(
                  padding: const EdgeInsets.symmetric(vertical: 24),
                  child: Column(
                    children: [
                      Icon(Icons.lightbulb_outline_rounded, size: 42, color: cs.onSurfaceVariant),
                      const SizedBox(height: 8),
                      Text(
                        'Aún no registras conocimientos propios.\nAgrega tu primero con el botón +.',
                        textAlign: TextAlign.center,
                        style: TextStyle(color: cs.onSurfaceVariant),
                      ),
                    ],
                  ),
                )
              else
                for (final item in items)
                  Card(
                    elevation: 0,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(14),
                      side: BorderSide(color: cs.outlineVariant),
                    ),
                    child: ListTile(
                      leading: Icon(
                        item.activo ? Icons.lightbulb_rounded : Icons.lightbulb_outline_rounded,
                        color: item.activo ? cs.primary : cs.outline,
                      ),
                      title: Text(item.titulo),
                      subtitle: Text(
                        item.texto,
                        maxLines: 3,
                        overflow: TextOverflow.ellipsis,
                      ),
                      trailing: PopupMenuButton<String>(
                        onSelected: (accion) async {
                          if (accion == 'editar') await _editar(existente: item);
                          if (accion == 'borrar') {
                            await ChatbotService.instance.eliminarConocimiento(item.id);
                          }
                        },
                        itemBuilder: (_) => const [
                          PopupMenuItem(value: 'editar', child: Text('Editar')),
                          PopupMenuItem(value: 'borrar', child: Text('Eliminar')),
                        ],
                      ),
                      onTap: () => _editar(existente: item),
                    ),
                  ),
            ],
          );
        },
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => _editar(),
        icon: const Icon(Icons.add_rounded),
        label: const Text('Nuevo'),
      ),
    );
  }
}
