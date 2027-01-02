import 'package:material_ui/material_ui.dart';

import '../models/agente_models.dart';
import '../models/sales_models.dart';
import '../models/sync_models.dart';
import '../services/agente_service.dart';
import '../services/api_client.dart';
import '../services/database_service.dart';
import '../services/sync_service.dart';
import '../widgets/aviso_sin_conexion.dart';

/// Ficha de empresa del ejecutivo con sus operaciones, generación de documentos
/// desde plantillas publicadas (RF-21, RF-22), limpiar seguimiento y descarte.
class CompanyDetailScreen extends StatefulWidget {
  const CompanyDetailScreen({super.key, required this.empresa});

  final EmpresaSync empresa;

  @override
  State<CompanyDetailScreen> createState() => _CompanyDetailScreenState();
}

class _CompanyDetailScreenState extends State<CompanyDetailScreen> {
  bool _loading = true;
  String? _error;
  List<DocumentoGenerado> _documentos = const [];
  List<PlantillaItem> _plantillas = const [];
  bool _preparandoEstrategia = false;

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
          api.documentosEmpresa(accessToken: token, empresaId: widget.empresa.id),
          api.listarPlantillas(token),
        ]),
      );
      final documentos = results[0] as List<DocumentoGenerado>;
      final plantillas = (results[1] as List<PlantillaItem>)
          .where((p) => p.versionPublicada != null)
          .toList();
      // Copia local para consultar la ficha sin conexión (docs/04).
      await DatabaseService.instance.guardarDocumentosEmpresa(widget.empresa.id, documentos);
      await DatabaseService.instance.guardarPlantillasPublicadas(plantillas);
      if (!mounted) return;
      setState(() {
        _documentos = documentos;
        _plantillas = plantillas;
      });
    } on ApiException catch (e) {
      await _cargarDeCopiaLocal();
      if (!mounted) return;
      if (_documentos.isEmpty && _plantillas.isEmpty) {
        setState(() => _error = e.mensaje);
      }
    } catch (_) {
      await _cargarDeCopiaLocal();
      if (!mounted) return;
      if (_documentos.isEmpty && _plantillas.isEmpty) {
        setState(() => _error = 'No se pudieron cargar los documentos.');
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  /// Sin conexión: documentos y plantillas desde lo guardado en SQLite.
  Future<void> _cargarDeCopiaLocal() async {
    final docs = await DatabaseService.instance.getDocumentosEmpresa(widget.empresa.id);
    final plantillas = await DatabaseService.instance.getPlantillasPublicadas();
    if (!mounted) return;
    setState(() {
      _documentos = docs;
      _plantillas = plantillas;
      _error = null;
    });
  }

  /// RNF-06: sin internet no se generan documentos ni se envía nada.
  bool _bloqueadoSinConexion() {
    if (!SyncService.instance.sinConexion) return false;
    _snack('Sin conexión: esta acción requiere internet (RNF-06).');
    return true;
  }

  Future<void> _generarDocumento() async {
    if (_bloqueadoSinConexion()) return;
    if (_plantillas.isEmpty) {
      _snack('No hay plantillas publicadas disponibles.');
      return;
    }
    PlantillaItem selected = _plantillas.first;
    String pagina = 'letter';
    final ops = SyncService.instance.operaciones
        .where((o) => o.empresaId == widget.empresa.id)
        .toList();
    String? opId = ops.isEmpty ? null : ops.first.id;

    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setLocal) => AlertDialog(
          title: const Text('Generar documento'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              DropdownButtonFormField<PlantillaItem>(
                initialValue: selected,
                decoration: const InputDecoration(
                  labelText: 'Plantilla publicada',
                  border: OutlineInputBorder(),
                ),
                items: [
                  for (final p in _plantillas)
                    DropdownMenuItem(value: p, child: Text('${p.nombre} (${p.tipo})')),
                ],
                onChanged: (v) => setLocal(() => selected = v ?? selected),
              ),
              const SizedBox(height: 12),
              if (ops.isNotEmpty) ...[
                DropdownButtonFormField<String?>(
                  initialValue: opId,
                  decoration: const InputDecoration(
                    labelText: 'Operación (opcional)',
                    border: OutlineInputBorder(),
                  ),
                  items: [
                    const DropdownMenuItem(value: null, child: Text('Sin operación asociada')),
                    for (final o in ops)
                      DropdownMenuItem(value: o.id, child: Text('${o.codigo} · ${etiquetaFase(o.fase)}')),
                  ],
                  onChanged: (v) => setLocal(() => opId = v),
                ),
                const SizedBox(height: 12),
              ],
              DropdownButtonFormField<String>(
                initialValue: pagina,
                decoration: const InputDecoration(
                  labelText: 'Tamaño de hoja',
                  border: OutlineInputBorder(),
                ),
                items: const [
                  DropdownMenuItem(value: 'letter', child: Text('Carta')),
                  DropdownMenuItem(value: 'A4', child: Text('A4')),
                ],
                onChanged: (v) => setLocal(() => pagina = v ?? 'letter'),
              ),
            ],
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancelar')),
            FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Generar PDF')),
          ],
        ),
      ),
    );
    if (ok != true) return;
    final version = selected.versionPublicada;
    if (version == null) return;
    try {
      await SyncService.instance.runWithAuth(
        (api, token) => api.generarDocumento(
          accessToken: token,
          plantillaVersionId: version.id,
          empresaId: widget.empresa.id,
          operacionId: opId,
          pagina: pagina,
        ),
      );
      _snack('Documento generado correctamente.');
      await _load();
    } on ApiException catch (e) {
      _snack(e.mensaje);
    }
  }

  Future<void> _limpiarSeguimiento() async {
    if (_bloqueadoSinConexion()) return;
    try {
      await SyncService.instance.runWithAuth(
        (api, token) => api.limpiarSeguimiento(
          accessToken: token,
          empresaId: widget.empresa.id,
        ),
      );
      _snack('Seguimiento limpiado (no borra ventas ni auditoría).');
    } on ApiException catch (e) {
      _snack(e.mensaje);
    }
  }

  Future<void> _descartar() async {
    final ctrl = TextEditingController();
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Descartar empresa'),
        content: TextField(
          controller: ctrl,
          maxLines: 2,
          decoration: const InputDecoration(
            labelText: 'Motivo obligatorio *',
            border: OutlineInputBorder(),
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancelar')),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Descartar')),
        ],
      ),
    );
    if (ok == true && ctrl.text.trim().isNotEmpty) {
      try {
        await SyncService.instance.runWithAuth(
          (api, token) => api.descartarEmpresa(
            accessToken: token,
            empresaId: widget.empresa.id,
            motivo: ctrl.text,
          ),
        );
        await SyncService.instance.syncNow();
        if (mounted) Navigator.pop(context);
      } on ApiException catch (e) {
        _snack(e.mensaje);
      }
    }
    ctrl.dispose();
  }

  Future<void> _prepararEstrategia() async {
    if (_bloqueadoSinConexion()) return;
    setState(() => _preparandoEstrategia = true);
    try {
      final r = await AgenteService.instance.prepararEstrategiaEmpresa(widget.empresa.id);
      _snack(
        r.acciones.isEmpty
            ? 'La estrategia base ya estaba preparada: revisa la bandeja del agente.'
            : 'Estrategia base preparada (${r.acciones.length} acciones). Aplícalas tú desde Agentes IA.',
      );
    } on ApiException catch (e) {
      _snack(e.mensaje);
    } catch (e) {
      _snack('No se pudo preparar la estrategia: $e');
    } finally {
      if (mounted) setState(() => _preparandoEstrategia = false);
    }
  }

  Future<void> _aplicarAccionEmpresa(AccionAgenteItem accion) async {
    try {
      if (accion.estado == 'propuesta') {
        await AgenteService.instance.aprobarAccion(accion);
      }
      final actualizada = AgenteService.instance.acciones.firstWhere(
        (a) => a.id == accion.id,
        orElse: () => accion,
      );
      final r = await AgenteService.instance.ejecutarAccion(actualizada);
      _snack(r.startsWith('RECORDATORIO|')
          ? 'Recordatorio preparado: envíalo tú por WhatsApp desde Agentes IA.'
          : r);
    } on ApiException catch (e) {
      _snack(e.mensaje);
    } catch (e) {
      _snack('No se pudo aplicar: $e');
    }
  }

  void _snack(String msg) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final ops = SyncService.instance.operaciones
        .where((o) => o.empresaId == widget.empresa.id)
        .toList();

    return Scaffold(
      appBar: AppBar(title: Text(widget.empresa.razonSocial)),
      body: RefreshIndicator(
        onRefresh: _load,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            const AvisoSinConexion(detalle: 'la ficha'),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      widget.empresa.razonSocial,
                      style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 6),
                    Text('Correo: ${widget.empresa.correo}'),
                    Text('WhatsApp: ${widget.empresa.whatsapp}'),
                    Text('Estado: ${widget.empresa.estado}'),
                    const SizedBox(height: 12),
                    Wrap(
                      spacing: 8,
                      runSpacing: 8,
                      children: [
                        OutlinedButton.icon(
                          onPressed: _limpiarSeguimiento,
                          icon: const Icon(Icons.cleaning_services_outlined, size: 16),
                          label: const Text('Limpiar seguimiento'),
                        ),
                        TextButton.icon(
                          onPressed: _descartar,
                          icon: Icon(Icons.archive_outlined, size: 16, color: cs.error),
                          label: Text('Descartar', style: TextStyle(color: cs.error)),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 16),
            Text(
              'Operaciones (${ops.length})',
              style: Theme.of(context).textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w700),
            ),
            const SizedBox(height: 6),
            if (ops.isEmpty)
              const Card(
                child: Padding(
                  padding: EdgeInsets.all(16),
                  child: Text('Sin operaciones aún. Inicia una desde la pestaña Plano.'),
                ),
              )
            else
              for (final op in ops)
                Card(
                  margin: const EdgeInsets.only(bottom: 8),
                  child: ListTile(
                    title: Text('${op.codigo} · ${etiquetaFase(op.fase)}'),
                    subtitle: Text('Total: ${op.total} USD · ${op.stands.length} stand(s)'),
                  ),
                ),
            const SizedBox(height: 16),
            Row(
              children: [
                Expanded(
                  child: Text(
                    'Estrategia del agente',
                    style: Theme.of(context).textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w700),
                  ),
                ),
                FilledButton.tonalIcon(
                  onPressed: _preparandoEstrategia ? null : _prepararEstrategia,
                  icon: _preparandoEstrategia
                      ? const SizedBox(
                          width: 14,
                          height: 14,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.auto_awesome_rounded, size: 18),
                  label: const Text('Preparar estrategia'),
                ),
              ],
            ),
            const SizedBox(height: 4),
            Text(
              'Lista base sin IA (RF-58). Cada acción la aplicas tú manualmente.',
              style: TextStyle(fontSize: 12, color: cs.onSurfaceVariant),
            ),
            ListenableBuilder(
              listenable: AgenteService.instance,
              builder: (context, _) {
                final acciones = AgenteService.instance.acciones
                    .where((a) =>
                        a.codigoReferencia == widget.empresa.id &&
                        (a.estado == 'propuesta' || a.estado == 'aprobada'))
                    .toList();
                if (acciones.isEmpty) {
                  return const Card(
                    child: Padding(
                      padding: EdgeInsets.all(16),
                      child: Text('Sin acciones pendientes del agente para esta empresa.'),
                    ),
                  );
                }
                return Column(
                  children: [
                    for (final accion in acciones)
                      Card(
                        margin: const EdgeInsets.only(top: 8),
                        child: ListTile(
                          leading: const Icon(Icons.auto_awesome_outlined),
                          title: Text(etiquetaTipoAccion(accion.tipo)),
                          subtitle: Text(
                            '${accion.motivo}${accion.motivo.isEmpty ? '' : ' · '}${etiquetaEstadoAccion(accion.estado)}',
                          ),
                          trailing: Wrap(
                            spacing: 4,
                            children: [
                              if (!accion.esInformativa)
                                FilledButton.tonal(
                                  onPressed: () => _aplicarAccionEmpresa(accion),
                                  child: const Text('Aplicar'),
                                ),
                              IconButton(
                                tooltip: 'Descartar',
                                icon: const Icon(Icons.close_rounded, size: 18),
                                onPressed: () async {
                                  try {
                                    await AgenteService.instance.descartarAccion(accion);
                                    _snack('Acción descartada.');
                                  } catch (e) {
                                    _snack('No se pudo descartar: $e');
                                  }
                                },
                              ),
                            ],
                          ),
                        ),
                      ),
                  ],
                );
              },
            ),
            const SizedBox(height: 16),
            Row(
              children: [
                Expanded(
                  child: Text(
                    'Documentos (${_documentos.length})',
                    style: Theme.of(context).textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w700),
                  ),
                ),
                FilledButton.tonalIcon(
                  onPressed: _generarDocumento,
                  icon: const Icon(Icons.picture_as_pdf_outlined, size: 18),
                  label: const Text('Generar'),
                ),
              ],
            ),
            const SizedBox(height: 6),
            if (_loading)
              const Center(child: Padding(padding: EdgeInsets.all(16), child: CircularProgressIndicator()))
            else if (_error != null)
              Text(_error!, style: TextStyle(color: cs.error))
            else if (_documentos.isEmpty)
              const Card(
                child: Padding(
                  padding: EdgeInsets.all(16),
                  child: Text('Sin documentos generados todavía.'),
                ),
              )
            else
              for (final doc in _documentos)
                Card(
                  margin: const EdgeInsets.only(bottom: 8),
                  child: ListTile(
                    leading: const Icon(Icons.description_outlined),
                    title: Text('Documento ${doc.id.substring(0, 8)}'),
                    subtitle: Text('Creado: ${doc.creadoEn}'),
                  ),
                ),
          ],
        ),
      ),
    );
  }
}
