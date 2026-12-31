import 'package:material_ui/material_ui.dart';

import '../models/sync_models.dart';
import '../services/api_client.dart';
import '../services/sync_service.dart';
import 'company_detail_screen.dart';

/// Muestra únicamente la cartera de empresas asignada al ejecutivo autenticado
/// (RF-18, RF-19, RF-33). Incluye alta directa contra la API (sin modo offline).
class PortfolioScreen extends StatefulWidget {
  const PortfolioScreen({super.key});

  @override
  State<PortfolioScreen> createState() => _PortfolioScreenState();
}

class _PortfolioScreenState extends State<PortfolioScreen> {
  final _searchCtrl = TextEditingController();
  String _query = '';

  @override
  void dispose() {
    _searchCtrl.dispose();
    super.dispose();
  }

  List<EmpresaSync> _filter(List<EmpresaSync> source) {
    final q = _query.trim().toLowerCase();
    if (q.isEmpty) return source;
    return source
        .where((e) =>
            e.razonSocial.toLowerCase().contains(q) ||
            e.correo.toLowerCase().contains(q) ||
            e.whatsapp.toLowerCase().contains(q))
        .toList();
  }

  Future<void> _nuevaEmpresa() async {
    final razonCtrl = TextEditingController();
    final correoCtrl = TextEditingController();
    final whatsappCtrl = TextEditingController();
    final paisCtrl = TextEditingController(text: 'Bolivia');
    final contactoCtrl = TextEditingController();
    final nitCtrl = TextEditingController();
    bool saving = false;
    String? error;

    final created = await showModalBottomSheet<bool>(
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
                  'Nueva empresa',
                  style: Theme.of(ctx).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: razonCtrl,
                  decoration: const InputDecoration(
                    labelText: 'Razón social *',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 10),
                TextField(
                  controller: contactoCtrl,
                  decoration: const InputDecoration(
                    labelText: 'Nombre del contacto',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 10),
                TextField(
                  controller: correoCtrl,
                  keyboardType: TextInputType.emailAddress,
                  decoration: const InputDecoration(
                    labelText: 'Correo electrónico',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 10),
                TextField(
                  controller: whatsappCtrl,
                  keyboardType: TextInputType.phone,
                  decoration: const InputDecoration(
                    labelText: 'WhatsApp (+591...)',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 10),
                TextField(
                  controller: paisCtrl,
                  decoration: const InputDecoration(
                    labelText: 'País *',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 10),
                TextField(
                  controller: nitCtrl,
                  decoration: const InputDecoration(
                    labelText: 'NIT (opcional)',
                    border: OutlineInputBorder(),
                  ),
                ),
                if (error != null) ...[
                  const SizedBox(height: 10),
                  Text(error!, style: TextStyle(color: Theme.of(ctx).colorScheme.error)),
                ],
                const SizedBox(height: 16),
                FilledButton.icon(
                  onPressed: saving
                      ? null
                      : () async {
                          if (razonCtrl.text.trim().isEmpty ||
                              (correoCtrl.text.trim().isEmpty && whatsappCtrl.text.trim().isEmpty)) {
                            setLocal(() => error = 'Indica razón social y al menos correo o WhatsApp.');
                            return;
                          }
                          setLocal(() {
                            saving = true;
                            error = null;
                          });
                          try {
                            await SyncService.instance.runWithAuth(
                              (api, token) => api.crearEmpresa(
                                accessToken: token,
                                razonSocial: razonCtrl.text,
                                pais: paisCtrl.text,
                                correo: correoCtrl.text,
                                whatsapp: whatsappCtrl.text,
                                contactoNombre: contactoCtrl.text,
                                nit: nitCtrl.text,
                              ),
                            );
                            if (ctx.mounted) Navigator.pop(ctx, true);
                          } on ApiException catch (e) {
                            setLocal(() {
                              error = e.mensaje;
                              saving = false;
                            });
                          } catch (_) {
                            setLocal(() {
                              error = 'No se pudo registrar la empresa.';
                              saving = false;
                            });
                          }
                        },
                  icon: const Icon(Icons.save_outlined),
                  label: Text(saving ? 'Guardando...' : 'Guardar empresa'),
                ),
              ],
            ),
          ),
        ),
      ),
    );

    razonCtrl.dispose();
    correoCtrl.dispose();
    whatsappCtrl.dispose();
    paisCtrl.dispose();
    contactoCtrl.dispose();
    nitCtrl.dispose();

    if (created == true && mounted) {
      await SyncService.instance.syncNow();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Empresa registrada en tu cartera.')),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    return Scaffold(
      body: ListenableBuilder(
        listenable: SyncService.instance,
        builder: (context, _) {
          final sync = SyncService.instance;
          final empresas = _filter(sync.empresas);
          final opsByEmpresa = <String, int>{};
          for (final op in sync.operaciones) {
            opsByEmpresa[op.empresaId] = (opsByEmpresa[op.empresaId] ?? 0) + 1;
          }

          return RefreshIndicator(
            onRefresh: sync.syncNow,
            child: ListView(
              padding: const EdgeInsets.fromLTRB(16, 16, 16, 92),
              children: [
                if (sync.lastError != null)
                  Card(
                    color: cs.errorContainer,
                    margin: const EdgeInsets.only(bottom: 12),
                    child: ListTile(
                      leading: Icon(Icons.cloud_off_rounded, color: cs.onErrorContainer),
                      title: Text(
                        sync.lastError!,
                        style: TextStyle(color: cs.onErrorContainer),
                      ),
                      trailing: TextButton(
                        onPressed: sync.syncNow,
                        child: const Text('Reintentar'),
                      ),
                    ),
                  ),
                TextField(
                  controller: _searchCtrl,
                  onChanged: (value) => setState(() => _query = value),
                  decoration: InputDecoration(
                    hintText: 'Buscar en mi cartera...',
                    prefixIcon: const Icon(Icons.search_rounded),
                    suffixIcon: _query.isEmpty
                        ? null
                        : IconButton(
                            icon: const Icon(Icons.clear_rounded),
                            onPressed: () {
                              _searchCtrl.clear();
                              setState(() => _query = '');
                            },
                          ),
                    border: const OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        '${empresas.length} empresa(s) en tu cartera',
                        style: TextStyle(
                          color: cs.onSurfaceVariant,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ),
                    if (sync.syncing)
                      const SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    else
                      TextButton.icon(
                        onPressed: sync.syncNow,
                        icon: const Icon(Icons.sync_rounded, size: 18),
                        label: const Text('Sincronizar'),
                      ),
                  ],
                ),
                if (sync.lastSyncAt != null)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 8),
                    child: Text(
                      'Última sincronización: ${sync.lastSyncAt}',
                      style: Theme.of(context).textTheme.bodySmall?.copyWith(
                            color: cs.onSurfaceVariant,
                          ),
                    ),
                  ),
                const SizedBox(height: 4),
                if (empresas.isEmpty)
                  Card(
                    child: Padding(
                      padding: const EdgeInsets.all(24),
                      child: Column(
                        children: [
                          Icon(Icons.folder_open_rounded, size: 40, color: cs.onSurfaceVariant),
                          const SizedBox(height: 10),
                          Text(
                            _query.isEmpty
                                ? 'Aún no tienes empresas asignadas en tu cartera.'
                                : 'Sin coincidencias para "$_query".',
                            textAlign: TextAlign.center,
                            style: TextStyle(color: cs.onSurfaceVariant),
                          ),
                        ],
                      ),
                    ),
                  )
                else
                  for (final empresa in empresas)
                    Card(
                      margin: const EdgeInsets.only(bottom: 10),
                      child: ListTile(
                        leading: CircleAvatar(
                          child: Text(
                            empresa.razonSocial.isEmpty
                                ? '?'
                                : empresa.razonSocial.characters.first.toUpperCase(),
                          ),
                        ),
                        title: Text(
                          empresa.razonSocial,
                          style: const TextStyle(fontWeight: FontWeight.w700),
                        ),
                        subtitle: Text('${empresa.correo}\nWhatsApp: ${empresa.whatsapp}'),
                        isThreeLine: true,
                        trailing: Chip(
                          label: Text('${opsByEmpresa[empresa.id] ?? 0} op.'),
                        ),
                        onTap: () {
                          Navigator.of(context).push(
                            MaterialPageRoute<void>(
                              builder: (_) => CompanyDetailScreen(empresa: empresa),
                            ),
                          );
                        },
                      ),
                    ),
              ],
            ),
          );
        },
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: _nuevaEmpresa,
        icon: const Icon(Icons.add_business_rounded),
        label: const Text('Nueva empresa'),
      ),
    );
  }
}
