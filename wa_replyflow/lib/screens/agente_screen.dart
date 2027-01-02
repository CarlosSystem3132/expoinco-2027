import 'package:material_ui/material_ui.dart';

import '../widgets/liberar_controladores.dart';

import '../models/agente_models.dart';
import '../services/agente_service.dart';
import '../services/almacen_seguro.dart';
import '../services/ia_router.dart';
import '../services/native_bridge.dart';
import '../services/sync_service.dart';

/// Agentes IA del ejecutivo (docs/03 §3 «Agentes IA», RF-26, RF-32, RF-37, RF-41):
/// bandeja de acciones con aprobar/editar/descartar, nivel de autonomía y accesos
/// rápidos; mi estrategia; planes y tareas; proveedores de IA con claves propias.
class AgenteScreen extends StatefulWidget {
  const AgenteScreen({super.key});

  @override
  State<AgenteScreen> createState() => _AgenteScreenState();
}

class _AgenteScreenState extends State<AgenteScreen> {
  @override
  void initState() {
    super.initState();
    AgenteService.instance.cargarDesdeApi();
  }

  @override
  Widget build(BuildContext context) {
    return DefaultTabController(
      length: 4,
      child: Column(
        children: [
          const Material(
            elevation: 0,
            child: TabBar(
              isScrollable: true,
              tabAlignment: TabAlignment.start,
              tabs: [
                Tab(text: 'Agente'),
                Tab(text: 'Mi estrategia'),
                Tab(text: 'Planes'),
                Tab(text: 'Proveedores'),
              ],
            ),
          ),
          const Expanded(
            child: TabBarView(
              children: [
                _BandejaTab(),
                _EstrategiaTab(),
                _PlanesTab(),
                _ProveedoresTab(),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

// --------------------------------------------------------------------- Bandeja

class _BandejaTab extends StatefulWidget {
  const _BandejaTab();

  @override
  State<_BandejaTab> createState() => _BandejaTabState();
}

class _BandejaTabState extends State<_BandejaTab> {
  String? _mensaje;

  bool get _puedeEjecutar => AgenteService.instance.puedeEjecutarAqui;

  Future<void> _run(Future<String> Function() accion) async {
    setState(() => _mensaje = null);
    try {
      final r = await accion();
      if (!mounted) return;
      setState(() => _mensaje = r);
    } catch (e) {
      if (!mounted) return;
      setState(() => _mensaje = e.toString());
    }
  }

  Future<void> _ejecutar(AccionAgenteItem accion) async {
    await _run(() async {
      final r = await AgenteService.instance.ejecutarAccion(accion);
      if (r.startsWith('RECORDATORIO|')) {
        final partes = r.split('|');
        final url = partes.length > 1 ? partes[1] : '';
        final texto = partes.length > 2 ? partes.sublist(2).join('|') : '';
        if (!mounted) return 'Recordatorio preparado.';
        final abrir = await showDialog<bool>(
          context: context,
          builder: (ctx) => AlertDialog(
            title: const Text('Recordatorio preparado'),
            content: Text('$texto\n\n¿Abrir WhatsApp con el mensaje cargado? El envío lo haces tú.'),
            actions: [
              TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Ahora no')),
              FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Abrir WhatsApp')),
            ],
          ),
        );
        if (abrir == true && url.isNotEmpty) {
          await NativeBridge.instance.abrirUrl(url);
        }
        return 'Recordatorio listo: envíalo tú por WhatsApp.';
      }
      return r;
    });
  }

  Future<void> _editarYEjecutar(AccionAgenteItem accion) async {
    final ctrl = TextEditingController(
      text: (accion.contenido['texto'] ?? accion.motivo).toString(),
    );
    final nuevo = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Editar antes de aplicar'),
        content: TextField(controller: ctrl, maxLines: 5, decoration: const InputDecoration(border: OutlineInputBorder())),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancelar')),
          FilledButton(onPressed: () => Navigator.pop(ctx, ctrl.text.trim()), child: const Text('Aplicar')),
        ],
      ),
    );
    liberarControladores([ctrl]);
    if (nuevo == null || nuevo.isEmpty) return;
    await _run(() => AgenteService.instance.ejecutarAccion(accion, textoEditado: nuevo));
  }

  Future<void> _redactarMensaje() async {
    final empresas = SyncService.instance.empresas;
    if (empresas.isEmpty) {
      setState(() => _mensaje = 'No hay empresas sincronizadas en tu cartera.');
      return;
    }
    String empresaId = empresas.first.id;
    String canal = 'correo';
    final objetivoCtrl = TextEditingController();
    final seguir = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setLocal) => AlertDialog(
          title: const Text('Redactar mensaje'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              DropdownButtonFormField<String>(
                initialValue: empresaId,
                decoration: const InputDecoration(labelText: 'Empresa (se usa solo su código)', border: OutlineInputBorder()),
                items: [
                  for (var i = 0; i < empresas.length; i++)
                    DropdownMenuItem(
                      value: empresas[i].id,
                      child: Text(
                        '${AnonimizadorIA.codigoEmpresa(i + 1)} · ${empresas[i].razonSocial}',
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                ],
                onChanged: (v) => setLocal(() => empresaId = v ?? empresaId),
              ),
              const SizedBox(height: 8),
              DropdownButtonFormField<String>(
                initialValue: canal,
                decoration: const InputDecoration(labelText: 'Canal', border: OutlineInputBorder()),
                items: const [
                  DropdownMenuItem(value: 'correo', child: Text('Correo')),
                  DropdownMenuItem(value: 'whatsapp', child: Text('WhatsApp')),
                ],
                onChanged: (v) => setLocal(() => canal = v ?? canal),
              ),
              const SizedBox(height: 8),
              TextField(
                controller: objetivoCtrl,
                decoration: const InputDecoration(labelText: 'Objetivo', border: OutlineInputBorder()),
              ),
            ],
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancelar')),
            FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Redactar')),
          ],
        ),
      ),
    );
    if (seguir != true) return;
    final indice = empresas.indexWhere((e) => e.id == empresaId) + 1;
    await _run(() async {
      final r = await AgenteService.instance.redactarMensaje(
        codigoEmpresa: AnonimizadorIA.codigoEmpresa(indice <= 0 ? 1 : indice),
        canal: canal,
        objetivo: objetivoCtrl.text.trim(),
      );
      if (!mounted) return r.texto;
      await showDialog<void>(
        context: context,
        builder: (ctx) => AlertDialog(
          title: Text(r.conIa ? 'Borrador (con IA)' : 'Borrador (plantilla local, sin IA)'),
          content: SingleChildScrollView(child: Text(r.texto)),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cerrar')),
          ],
        ),
      );
      return 'Borrador listo revísalo y envíalo tú. Ningún correo sale sin ti.';
    });
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    return ListenableBuilder(
      listenable: AgenteService.instance,
      builder: (context, _) {
        final agente = AgenteService.instance;
        return RefreshIndicator(
          onRefresh: agente.cargarDesdeApi,
          child: ListView(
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
                      const Text('Nivel de autonomía (RF-37)', style: TextStyle(fontWeight: FontWeight.w700)),
                      const SizedBox(height: 8),
                      Wrap(
                        spacing: 8,
                        runSpacing: 6,
                        children: [
                          for (final nivel in nivelesAutonomia)
                            ChoiceChip(
                              label: Text(etiquetaNivel(nivel).split(' ').first),
                              tooltip: etiquetaNivel(nivel),
                              selected: agente.estrategia.nivelAutonomia == nivel,
                              onSelected: (_) async {
                                try {
                                  await agente.guardarEstrategia(
                                    agente.estrategia.copyWith(nivelAutonomia: nivel),
                                  );
                                  setState(() => _mensaje = 'Nivel guardado: ${etiquetaNivel(nivel)}');
                                } catch (e) {
                                  setState(() => _mensaje =
                                      'Guardado en local; sin conexión con la API: $e');
                                }
                              },
                            ),
                        ],
                      ),
                      const SizedBox(height: 6),
                      Text(
                        'El agente nunca registra pagos, reserva ni vende, y ningún correo sale sin ti.',
                        style: TextStyle(fontSize: 12, color: cs.onSurfaceVariant),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 10),
              Wrap(
                spacing: 8,
                runSpacing: 6,
                children: [
                  ActionChip(
                    avatar: const Icon(Icons.priority_high_rounded, size: 16),
                    label: const Text('Priorizar cartera'),
                    onPressed: () => _run(() async {
                      final r = await agente.priorizarCartera();
                      return 'Cartera revisada: ${r.empresasRevisadas} empresas, '
                          '${r.accionesPreparadas.length} acciones nuevas preparadas.';
                    }),
                  ),
                  ActionChip(
                    avatar: const Icon(Icons.calendar_view_week_rounded, size: 16),
                    label: const Text('Plan de la semana'),
                    onPressed: () => _run(() async {
                      final r = await agente.generarPlanSemana();
                      return r.conIa
                          ? 'Plan generado con IA y guardado en «Planes».'
                          : 'Plan generado con reglas locales (sin IA o sin cupo) y guardado en «Planes».';
                    }),
                  ),
                  ActionChip(
                    avatar: const Icon(Icons.campaign_rounded, size: 16),
                    label: const Text('Propuesta de campaña'),
                    onPressed: () => _run(() async {
                      final r = await agente.propuestaCampana();
                      return r.conIa
                          ? 'Propuesta de campaña con IA guardada en «Planes».'
                          : 'Propuesta base con reglas locales guardada en «Planes».';
                    }),
                  ),
                  ActionChip(
                    avatar: const Icon(Icons.edit_note_rounded, size: 16),
                    label: const Text('Redactar mensaje'),
                    onPressed: _redactarMensaje,
                  ),
                ],
              ),
              if (_mensaje != null)
                Padding(
                  padding: const EdgeInsets.only(top: 10),
                  child: Card(
                    elevation: 0,
                    color: cs.secondaryContainer,
                    child: Padding(
                      padding: const EdgeInsets.all(12),
                      child: Text(_mensaje!, style: const TextStyle(fontSize: 13)),
                    ),
                  ),
                ),
              if (!_puedeEjecutar)
                Padding(
                  padding: const EdgeInsets.only(top: 10),
                  child: Card(
                    elevation: 0,
                    color: cs.tertiaryContainer,
                    child: const Padding(
                      padding: EdgeInsets.all(12),
                      child: Text(
                        'Modo escritorio: propones y apruebas aquí; la ejecución la hace tu '
                        'teléfono Android al sincronizar (RF-32, docs/05 §7). Los recordatorios '
                        'por WhatsApp siempre los envías tú.',
                        style: TextStyle(fontSize: 13),
                      ),
                    ),
                  ),
                ),
              if (agente.ultimoError != null)
                Padding(
                  padding: const EdgeInsets.only(top: 8),
                  child: Text(agente.ultimoError!, style: TextStyle(fontSize: 12, color: cs.error)),
                ),
              const SizedBox(height: 14),
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text('Bandeja de acciones',
                      style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700)),
                  if (agente.ocupado)
                    const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)),
                ],
              ),
              const SizedBox(height: 6),
              if (agente.acciones.isEmpty)
                Padding(
                  padding: const EdgeInsets.symmetric(vertical: 20),
                  child: Text(
                    'Sin acciones todavía. Usa «Priorizar cartera» o prepara la estrategia de una empresa nueva desde su ficha (RF-58).',
                    style: TextStyle(color: cs.onSurfaceVariant),
                  ),
                )
              else
                for (final accion in agente.acciones) _AccionCard(
                  accion: accion,
                  onAprobar: accion.estado == 'propuesta'
                      ? () => _run(() async {
                            await agente.aprobarAccion(accion);
                            return 'Acción aprobada. Ahora puedes aplicarla.';
                          })
                      : null,
                  onDescartar: (accion.estado == 'propuesta' || accion.estado == 'aprobada')
                      ? () => _run(() async {
                            await agente.descartarAccion(accion);
                            return 'Acción descartada.';
                          })
                      : null,
                  onEjecutar: accion.estado == 'aprobada' && !accion.esInformativa && _puedeEjecutar
                      ? () => _ejecutar(accion)
                      : null,
                  onEditar: accion.estado == 'aprobada' && !accion.esInformativa && _puedeEjecutar
                      ? () => _editarYEjecutar(accion)
                      : null,
      
                  notaEscritorio: !_puedeEjecutar && accion.estado == 'aprobada' && !accion.esInformativa
                      ? 'Aprobada: la ejecutará tu teléfono Android al sincronizar.'
                      : null,
                ),
            ],
          ),
        );
      },
    );
  }
}

class _AccionCard extends StatelessWidget {
  const _AccionCard({
    required this.accion,
    this.onAprobar,
    this.onDescartar,
    this.onEjecutar,
    this.onEditar,
    this.notaEscritorio,
  });

  final AccionAgenteItem accion;
  final VoidCallback? onAprobar;
  final VoidCallback? onDescartar;
  final VoidCallback? onEjecutar;
  final VoidCallback? onEditar;
  final String? notaEscritorio;

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final colorEstado = switch (accion.estado) {
      'propuesta' => Colors.orange.shade700,
      'aprobada' => cs.primary,
      'ejecutada' => Colors.green.shade600,
      'descartada' => cs.outline,
      'fallida' => cs.error,
      _ => cs.outline,
    };
    return Card(
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(14),
        side: BorderSide(color: cs.outlineVariant),
      ),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    etiquetaTipoAccion(accion.tipo),
                    style: const TextStyle(fontWeight: FontWeight.w700),
                  ),
                ),
                Chip(
                  visualDensity: VisualDensity.compact,
                  label: Text(etiquetaEstadoAccion(accion.estado), style: const TextStyle(fontSize: 11)),
                  side: BorderSide(color: colorEstado),
                ),
              ],
            ),
            if (accion.motivo.isNotEmpty)
              Text(accion.motivo, style: TextStyle(fontSize: 13, color: cs.onSurfaceVariant)),
            if (accion.esInformativa)
              Text('Solo informativa (nivel Sugerir).',
                  style: TextStyle(fontSize: 11, color: cs.onSurfaceVariant)),
            if (notaEscritorio != null)
              Text(notaEscritorio!, style: TextStyle(fontSize: 12, color: cs.tertiary)),
            if (accion.codigoReferencia != null && accion.codigoReferencia!.isNotEmpty)
              Text('Referencia: ${accion.codigoReferencia}',
                  style: TextStyle(fontSize: 11, color: cs.onSurfaceVariant)),
            const SizedBox(height: 6),
            Wrap(
              spacing: 6,
              children: [
                if (onAprobar != null)
                  FilledButton.tonal(onPressed: onAprobar, child: const Text('Aprobar')),
                if (onEjecutar != null)
                  FilledButton(onPressed: onEjecutar, child: const Text('Aplicar')),
                if (onEditar != null)
                  OutlinedButton(onPressed: onEditar, child: const Text('Editar y aplicar')),
                if (onDescartar != null)
                  TextButton(onPressed: onDescartar, child: const Text('Descartar')),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

// ------------------------------------------------------------------ Estrategia

class _EstrategiaTab extends StatefulWidget {
  const _EstrategiaTab();

  @override
  State<_EstrategiaTab> createState() => _EstrategiaTabState();
}

class _EstrategiaTabState extends State<_EstrategiaTab> {
  late final TextEditingController _objetivos;
  late final TextEditingController _publico;
  late final TextEditingController _rubros;
  late final TextEditingController _tono;
  late final TextEditingController _oferta;
  late Set<String> _canales;
  bool _guardando = false;
  String? _mensaje;

  @override
  void initState() {
    super.initState();
    final e = AgenteService.instance.estrategia;
    _objetivos = TextEditingController(text: e.objetivos);
    _publico = TextEditingController(text: e.publico);
    _rubros = TextEditingController(text: e.rubrosPrioritarios.join(', '));
    _tono = TextEditingController(text: e.tono);
    _oferta = TextEditingController(text: e.oferta);
    _canales = e.canales.toSet();
  }

  @override
  void dispose() {
    _objetivos.dispose();
    _publico.dispose();
    _rubros.dispose();
    _tono.dispose();
    _oferta.dispose();
    super.dispose();
  }

  Future<void> _guardar() async {
    setState(() {
      _guardando = true;
      _mensaje = null;
    });
    final nueva = AgenteService.instance.estrategia.copyWith(
      objetivos: _objetivos.text.trim(),
      publico: _publico.text.trim(),
      rubrosPrioritarios: _rubros.text
          .split(',')
          .map((r) => r.trim())
          .where((r) => r.isNotEmpty)
          .toList(),
      tono: _tono.text.trim(),
      oferta: _oferta.text.trim(),
      canales: _canales.toList(),
    );
    try {
      await AgenteService.instance.guardarEstrategia(nueva);
      setState(() => _mensaje = 'Estrategia guardada y sincronizada entre tus dispositivos (RF-33).');
    } catch (_) {
      setState(() => _mensaje = 'Guardada en el teléfono. Sin conexión: se subirá al sincronizar.');
    } finally {
      if (mounted) setState(() => _guardando = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 12, 16, 96),
      children: [
        TextField(
          controller: _objetivos,
          maxLines: 2,
          decoration: const InputDecoration(
            labelText: 'Objetivos comerciales',
            hintText: 'Ej. colocar 12 stands antes de marzo',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 10),
        TextField(
          controller: _publico,
          decoration: const InputDecoration(
            labelText: 'Público objetivo',
            hintText: 'Ej. constructoras e inmobiliarias de El Alto',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 10),
        TextField(
          controller: _rubros,
          decoration: const InputDecoration(
            labelText: 'Rubros prioritarios (separados por coma)',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 10),
        TextField(
          controller: _tono,
          decoration: const InputDecoration(labelText: 'Tono', border: OutlineInputBorder()),
        ),
        const SizedBox(height: 10),
        TextField(
          controller: _oferta,
          maxLines: 2,
          decoration: const InputDecoration(
            labelText: 'Oferta que destacas',
            hintText: 'Ej. paquetes con presencia de marca',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 10),
        Wrap(
          spacing: 8,
          children: [
            FilterChip(
              label: const Text('Correo'),
              selected: _canales.contains('correo'),
              onSelected: (v) => setState(() => v ? _canales.add('correo') : _canales.remove('correo')),
            ),
            FilterChip(
              label: const Text('WhatsApp'),
              selected: _canales.contains('whatsapp'),
              onSelected: (v) =>
                  setState(() => v ? _canales.add('whatsapp') : _canales.remove('whatsapp')),
            ),
          ],
        ),
        const SizedBox(height: 14),
        FilledButton.icon(
          onPressed: _guardando ? null : _guardar,
          icon: const Icon(Icons.save_rounded),
          label: const Text('Guardar mi estrategia'),
        ),
        if (_mensaje != null)
          Padding(
            padding: const EdgeInsets.only(top: 10),
            child: Text(_mensaje!, style: const TextStyle(fontSize: 13)),
          ),
      ],
    );
  }
}

// --------------------------------------------------------------------- Planes

class _PlanesTab extends StatefulWidget {
  const _PlanesTab();

  @override
  State<_PlanesTab> createState() => _PlanesTabState();
}

class _PlanesTabState extends State<_PlanesTab> {
  Future<void> _nuevaTarea() async {
    final tituloCtrl = TextEditingController();
    final textoCtrl = TextEditingController();
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Nueva tarea'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(controller: tituloCtrl, decoration: const InputDecoration(labelText: 'Título', border: OutlineInputBorder())),
            const SizedBox(height: 8),
            TextField(controller: textoCtrl, maxLines: 3, decoration: const InputDecoration(labelText: 'Detalle', border: OutlineInputBorder())),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancelar')),
          FilledButton(
            onPressed: () {
              if (tituloCtrl.text.trim().isNotEmpty) Navigator.pop(ctx, true);
            },
            child: const Text('Guardar'),
          ),
        ],
      ),
    );
    if (ok == true) {
      await AgenteService.instance.agregarTarea(titulo: tituloCtrl.text, texto: textoCtrl.text);
    }
    liberarControladores([tituloCtrl, textoCtrl]);
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    return Scaffold(
      body: ListenableBuilder(
        listenable: AgenteService.instance,
        builder: (context, _) {
          final items = AgenteService.instance.planes;
          if (items.isEmpty) {
            return Center(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Text(
                  'Sin planes ni tareas todavía. Genera el «Plan de la semana» desde la pestaña Agente o añade una tarea con +.',
                  textAlign: TextAlign.center,
                  style: TextStyle(color: cs.onSurfaceVariant),
                ),
              ),
            );
          }
          return ListView(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 96),
            children: [
              for (final item in items)
                Card(
                  elevation: 0,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(14),
                    side: BorderSide(color: cs.outlineVariant),
                  ),
                  child: ListTile(
                    leading: Icon(
                      item.tipo == 'plan' ? Icons.map_rounded : Icons.checklist_rounded,
                      color: item.estado == 'hecha' ? Colors.green.shade600 : cs.primary,
                    ),
                    title: Text(
                      item.titulo,
                      style: TextStyle(
                        decoration: item.estado == 'hecha' ? TextDecoration.lineThrough : null,
                      ),
                    ),
                    subtitle: Text(
                      '${item.fecha.isEmpty ? "" : "${item.fecha} · "}${item.texto}',
                      maxLines: 4,
                      overflow: TextOverflow.ellipsis,
                    ),
                    trailing: PopupMenuButton<String>(
                      onSelected: (accion) async {
                        if (accion == 'hecha') {
                          await AgenteService.instance.cambiarEstadoPlan(item, 'hecha');
                        } else if (accion == 'pendiente') {
                          await AgenteService.instance.cambiarEstadoPlan(item, 'pendiente');
                        } else if (accion == 'borrar') {
                          await AgenteService.instance.eliminarPlan(item);
                        }
                      },
                      itemBuilder: (_) => const [
                        PopupMenuItem(value: 'hecha', child: Text('Marcar hecha')),
                        PopupMenuItem(value: 'pendiente', child: Text('Marcar pendiente')),
                        PopupMenuItem(value: 'borrar', child: Text('Eliminar')),
                      ],
                    ),
                  ),
                ),
            ],
          );
        },
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: _nuevaTarea,
        child: const Icon(Icons.add_rounded),
      ),
    );
  }
}

// ---------------------------------------------------------------- Proveedores

class _ProveedoresTab extends StatefulWidget {
  const _ProveedoresTab();

  @override
  State<_ProveedoresTab> createState() => _ProveedoresTabState();
}

class _ProveedoresTabState extends State<_ProveedoresTab> {
  List<ProveedorIAConfig> _proveedores = const [];
  CupoDiarioIA _cupo = const CupoDiarioIA();
  bool _cargando = true;
  String? _mensaje;

  @override
  void initState() {
    super.initState();
    _cargar();
  }

  Future<void> _cargar() async {
    final proveedores = await IARouterService.instance.proveedores();
    final cupo = await IARouterService.instance.cupo();
    if (!mounted) return;
    setState(() {
      _proveedores = proveedores;
      _cupo = cupo;
      _cargando = false;
    });
  }

  Future<void> _editarClave(ProveedorIAConfig config) async {
    final ctrl = TextEditingController();
    final clave = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('Clave de ${config.nombreVisible}'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(
              controller: ctrl,
              obscureText: true,
              decoration: const InputDecoration(
                labelText: 'Clave (API key)',
                helperText: 'Se guarda cifrada en este dispositivo y nunca llega a la API (RNF-04).',
                border: OutlineInputBorder(),
              ),
            ),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancelar')),
          FilledButton(onPressed: () => Navigator.pop(ctx, ctrl.text.trim()), child: const Text('Guardar')),
        ],
      ),
    );
    liberarControladores([ctrl]);
    if (clave == null || clave.isEmpty) return;
    final ok = await IARouterService.instance.guardarClave(config.proveedor, clave);
    setState(() => _mensaje = ok
        ? 'Clave de ${config.nombreVisible} guardada cifrada.'
        : 'No hay almacén seguro en este dispositivo: la clave solo vive en memoria esta sesión.');
    await _cargar();
  }

  Future<void> _editarModelo(ProveedorIAConfig config) async {
    final modeloCtrl = TextEditingController(text: config.modelo);
    final prioridadCtrl = TextEditingController(text: config.prioridad.toString());
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('Configurar ${config.nombreVisible}'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(controller: modeloCtrl, decoration: const InputDecoration(labelText: 'Modelo', border: OutlineInputBorder())),
            const SizedBox(height: 8),
            TextField(
              controller: prioridadCtrl,
              keyboardType: TextInputType.number,
              decoration: const InputDecoration(labelText: 'Prioridad (1 = primero)', border: OutlineInputBorder()),
            ),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancelar')),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Guardar')),
        ],
      ),
    );
    if (ok == true) {
      await IARouterService.instance.guardarConfiguracion(
        config.copyWith(
          modelo: modeloCtrl.text.trim().isEmpty ? config.modelo : modeloCtrl.text.trim(),
          prioridad: int.tryParse(prioridadCtrl.text.trim()) ?? config.prioridad,
        ),
      );
      await _cargar();
    }
    modeloCtrl.dispose();
    prioridadCtrl.dispose();
  }

  Future<void> _probar(ProveedorIAConfig config) async {
    setState(() => _mensaje = 'Probando ${config.nombreVisible}…');
    final r = await IARouterService.instance.probarProveedor(config.proveedor);
    if (!mounted) return;
    setState(() => _mensaje = r.ok
        ? '${config.nombreVisible} respondió: «${(r.texto ?? '').trim()}»'
        : '${config.nombreVisible}: ${r.error}');
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    if (_cargando) return const Center(child: CircularProgressIndicator());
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
          child: ListTile(
            leading: const Icon(Icons.data_usage_rounded),
            title: Text('Cupo diario: ${_cupo.usadasHoy} de ${_cupo.cupo} llamadas (RF-41)'),
            subtitle: const Text('Sin cupo, el agente sigue con reglas locales. Las claves nunca salen del teléfono (RNF-04).'),
            trailing: IconButton(
              icon: const Icon(Icons.edit_rounded, size: 18),
              onPressed: () async {
                final ctrl = TextEditingController(text: _cupo.cupo.toString());
                final nuevo = await showDialog<String>(
                  context: context,
                  builder: (ctx) => AlertDialog(
                    title: const Text('Cupo diario de llamadas'),
                    content: TextField(
                      controller: ctrl,
                      keyboardType: TextInputType.number,
                      decoration: const InputDecoration(border: OutlineInputBorder()),
                    ),
                    actions: [
                      TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancelar')),
                      FilledButton(onPressed: () => Navigator.pop(ctx, ctrl.text.trim()), child: const Text('Guardar')),
                    ],
                  ),
                );
                liberarControladores([ctrl]);
                if (nuevo != null && int.tryParse(nuevo) != null) {
                  await IARouterService.instance.guardarCupo(int.parse(nuevo));
                  await _cargar();
                }
              },
            ),
          ),
        ),
        if (_mensaje != null)
          Padding(
            padding: const EdgeInsets.only(top: 10),
            child: Text(_mensaje!, style: const TextStyle(fontSize: 13)),
          ),
        const SizedBox(height: 10),
        for (final config in _proveedores)
          Card(
            elevation: 0,
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(14),
              side: BorderSide(color: cs.outlineVariant),
            ),
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Expanded(
                        child: Text(config.nombreVisible,
                            style: const TextStyle(fontWeight: FontWeight.w700)),
                      ),
                      Switch(
                        value: config.activo,
                        onChanged: (v) async {
                          await IARouterService.instance.guardarConfiguracion(config.copyWith(activo: v));
                          await _cargar();
                        },
                      ),
                    ],
                  ),
                  Text(
                    'Modelo: ${config.modelo} · prioridad ${config.prioridad} · '
                    '${config.tieneClave ? "clave guardada" : "sin clave"}',
                    style: TextStyle(fontSize: 12, color: cs.onSurfaceVariant),
                  ),
                  const SizedBox(height: 6),
                  Wrap(
                    spacing: 6,
                    children: [
                      FilledButton.tonalIcon(
                        onPressed: () => _editarClave(config),
                        icon: const Icon(Icons.key_rounded, size: 16),
                        label: Text(config.tieneClave ? 'Reemplazar clave' : 'Guardar clave'),
                      ),
                      OutlinedButton(onPressed: () => _editarModelo(config), child: const Text('Modelo y prioridad')),
                      OutlinedButton(onPressed: () => _probar(config), child: const Text('Probar')),
                      if (config.tieneClave)
                        TextButton(
                          onPressed: () async {
                            await IARouterService.instance.borrarClave(config.proveedor);
                            await _cargar();
                          },
                          child: const Text('Borrar clave'),
                        ),
                    ],
                  ),
                ],
              ),
            ),
          ),
        const SizedBox(height: 8),
        FutureBuilder<bool>(
          future: AlmacenSeguroService.instance.disponible,
          builder: (context, snapshot) {
            final disponible = snapshot.data ?? true;
            if (disponible) return const SizedBox.shrink();
            return Card(
              elevation: 0,
              color: cs.errorContainer,
              child: const Padding(
                padding: EdgeInsets.all(12),
                child: Text(
                  'Aviso: este dispositivo no ofrece almacén seguro del sistema. Las claves solo '
                  'viven en memoria durante la sesión y deberás ingresarlas de nuevo al abrir la app.',
                  style: TextStyle(fontSize: 12),
                ),
              ),
            );
          },
        ),
      ],
    );
  }
}
