import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../widgets/liberar_controladores.dart';

import '../models/bot_models.dart';
import '../screens/perfil_screen.dart';
import '../services/chatbot_service.dart';
import '../services/database_service.dart';
import '../services/native_bridge.dart';
import '../services/sync_service.dart';

class SettingsScreen extends StatefulWidget {
  const SettingsScreen({super.key});

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  bool _loading = true;
  Map<String, String> _settings = {};
  List<ContactFilterItem> _filters = [];
  List<ScheduleWindowItem> _schedules = [];
  String _dbPath = '';
  SystemStatus? _status;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final settings = await DatabaseService.instance.getSettings();
    final filters = await DatabaseService.instance.getFilters();
    final schedules = await DatabaseService.instance.getSchedules();
    String dbPath = '';
    try {
      dbPath = (await NativeBridge.instance.getDatabasePath()) ?? '';
    } catch (_) {}
    SystemStatus? status;
    try {
      status = await NativeBridge.instance.getSystemStatus();
    } catch (_) {}
    if (!mounted) return;
    setState(() {
      _settings = settings;
      _filters = filters;
      _schedules = schedules;
      _dbPath = dbPath;
      _status = status;
      _loading = false;
    });
  }

  bool _bool(String key, {bool fallback = false}) {
    final v = _settings[key]?.toLowerCase();
    if (v == null) return fallback;
    return v == 'true' || v == '1';
  }

  String _str(String key, [String fallback = '']) => _settings[key] ?? fallback;

  Future<void> _set(String key, String value) async {
    await DatabaseService.instance.setSetting(key, value);
    setState(() => _settings[key] = value);
  }

  Future<void> _editStringSetting(String key, String title, String hint, {bool numeric = false}) async {
    final ctrl = TextEditingController(text: _str(key));
    final saved = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(title),
        content: TextField(
          controller: ctrl,
          keyboardType: numeric ? TextInputType.number : TextInputType.text,
          decoration: InputDecoration(hintText: hint, border: const OutlineInputBorder()),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancelar')),
          FilledButton(onPressed: () => Navigator.pop(ctx, ctrl.text.trim()), child: const Text('Guardar')),
        ],
      ),
    );
    liberarControladores([ctrl]);
    if (saved != null) {
      await _set(key, saved);
    }
  }

  Future<void> _editApiUrl() async {
    final ctrl = TextEditingController(text: SyncService.instance.apiBaseUrl);
    final saved = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Dirección de la API'),
        content: TextField(
          controller: ctrl,
          keyboardType: TextInputType.url,
          decoration: const InputDecoration(
            hintText: 'https://api.dominio',
            border: OutlineInputBorder(),
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancelar')),
          FilledButton(onPressed: () => Navigator.pop(ctx, ctrl.text.trim()), child: const Text('Guardar')),
        ],
      ),
    );
    liberarControladores([ctrl]);
    if (saved != null && saved.isNotEmpty) {
      final uri = Uri.tryParse(saved);
      if (uri != null && (uri.scheme == 'http' || uri.scheme == 'https')) {
        await SyncService.instance.updateApiBaseUrl(saved);
      } else if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Usa una URL http:// o https:// válida.')),
        );
      }
    }
  }

  Future<void> _addFilterDialog() async {
    final patternCtrl = TextEditingController();
    final noteCtrl = TextEditingController();
    String mode = _str('filter_mode', 'blocklist') == 'allowlist' ? 'allow' : 'block';
    String matchType = 'contains';
    int isGroup = 0;

    final saved = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setLocal) => AlertDialog(
          title: const Text('Nuevo filtro de contacto/grupo'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                TextField(
                  controller: patternCtrl,
                  decoration: const InputDecoration(
                    labelText: 'Nombre o patrón',
                    hintText: 'Ej. Familia, Mamá, VIP',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 10),
                DropdownButtonFormField<String>(
                  initialValue: mode,
                  decoration: const InputDecoration(labelText: 'Acción', border: OutlineInputBorder()),
                  items: const [
                    DropdownMenuItem(value: 'block', child: Text('Bloquear (no responder)')),
                    DropdownMenuItem(value: 'allow', child: Text('Permitir (solo en allowlist)')),
                  ],
                  onChanged: (v) => setLocal(() => mode = v ?? 'block'),
                ),
                const SizedBox(height: 10),
                DropdownButtonFormField<String>(
                  initialValue: matchType,
                  decoration: const InputDecoration(labelText: 'Coincidencia', border: OutlineInputBorder()),
                  items: const [
                    DropdownMenuItem(value: 'exact', child: Text('Exacta')),
                    DropdownMenuItem(value: 'contains', child: Text('Contiene')),
                    DropdownMenuItem(value: 'regex', child: Text('Regex')),
                  ],
                  onChanged: (v) => setLocal(() => matchType = v ?? 'contains'),
                ),
                const SizedBox(height: 10),
                DropdownButtonFormField<int>(
                  initialValue: isGroup,
                  decoration: const InputDecoration(labelText: 'Tipo de chat', border: OutlineInputBorder()),
                  items: const [
                    DropdownMenuItem(value: 0, child: Text('Todos (1:1 y grupos)')),
                    DropdownMenuItem(value: 2, child: Text('Solo 1:1')),
                    DropdownMenuItem(value: 1, child: Text('Solo grupos')),
                  ],
                  onChanged: (v) => setLocal(() => isGroup = v ?? 0),
                ),
                const SizedBox(height: 10),
                TextField(
                  controller: noteCtrl,
                  decoration: const InputDecoration(
                    labelText: 'Nota (opcional)',
                    border: OutlineInputBorder(),
                  ),
                ),
              ],
            ),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancelar')),
            FilledButton(
              onPressed: () {
                if (patternCtrl.text.trim().isNotEmpty) Navigator.pop(ctx, true);
              },
              child: const Text('Guardar'),
            ),
          ],
        ),
      ),
    );

    if (saved == true && patternCtrl.text.trim().isNotEmpty) {
      await DatabaseService.instance.saveFilter(
        ContactFilterItem(
          chatPattern: patternCtrl.text.trim(),
          matchType: matchType,
          mode: mode,
          isGroup: isGroup,
          note: noteCtrl.text.trim().isEmpty ? null : noteCtrl.text.trim(),
          createdAt: DateTime.now().millisecondsSinceEpoch,
        ),
      );
      _load();
    }
    patternCtrl.dispose();
    noteCtrl.dispose();
  }

  Future<void> _addScheduleDialog() async {
    int day = 1;
    TimeOfDay start = const TimeOfDay(hour: 8, minute: 30);
    TimeOfDay end = const TimeOfDay(hour: 18, minute: 30);

    final saved = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setLocal) => AlertDialog(
          title: const Text('Nueva franja de horario laboral'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              DropdownButtonFormField<int>(
                initialValue: day,
                decoration: const InputDecoration(labelText: 'Día', border: OutlineInputBorder()),
                items: [
                  for (var d = 1; d <= 7; d++)
                    DropdownMenuItem(value: d, child: Text(ScheduleWindowItem.dayName(d))),
                ],
                onChanged: (v) => setLocal(() => day = v ?? 1),
              ),
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton(
                      onPressed: () async {
                        final picked = await showTimePicker(context: ctx, initialTime: start);
                        if (picked != null) setLocal(() => start = picked);
                      },
                      child: Text('Desde ${start.format(ctx)}'),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: OutlinedButton(
                      onPressed: () async {
                        final picked = await showTimePicker(context: ctx, initialTime: end);
                        if (picked != null) setLocal(() => end = picked);
                      },
                      child: Text('Hasta ${end.format(ctx)}'),
                    ),
                  ),
                ],
              ),
            ],
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancelar')),
            FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Agregar')),
          ],
        ),
      ),
    );

    if (saved == true) {
      final startMin = start.hour * 60 + start.minute;
      final endMin = end.hour * 60 + end.minute;
      if (endMin > startMin) {
        await DatabaseService.instance.saveSchedule(
          ScheduleWindowItem(dayOfWeek: day, startMinute: startMin, endMinute: endMin),
        );
        _load();
      } else if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('La hora final debe ser mayor a la inicial')),
        );
      }
    }
  }

  Future<void> _exportFile() async {
    final json = await DatabaseService.instance.exportBackupJson();
    final now = DateTime.now();
    final fileName = 'replyflow_backup_${now.year}${now.month.toString().padLeft(2, '0')}${now.day.toString().padLeft(2, '0')}.json';
    try {
      final ok = await NativeBridge.instance.exportJsonToFile(fileName: fileName, content: json);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(ok ? 'Respaldo exportado: $fileName' : 'Exportación cancelada')),
      );
    } catch (e) {
      await Clipboard.setData(ClipboardData(text: json));
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('JSON copiado al portapapeles')),
      );
    }
  }

  Future<void> _importFile() async {
    try {
      final content = await NativeBridge.instance.importJsonFromFile();
      if (content == null || content.isEmpty) return;
      final summary = await DatabaseService.instance.importBackupJson(content, replaceExisting: true);
      await _load();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            'Importado: ${summary['rules']} reglas, ${summary['filters']} filtros, ${summary['schedules']} horarios',
          ),
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Error al importar: $e')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) return const Center(child: CircularProgressIndicator());

    final cs = Theme.of(context).colorScheme;

    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 12, 16, 40),
      children: [
        _SectionTitle('Alcance y filtros'),
        SwitchListTile(
          title: const Text('Responder en chats individuales (1:1)'),
          value: _bool('reply_in_dm', fallback: true),
          onChanged: (v) => _set('reply_in_dm', v.toString()),
        ),
        SwitchListTile(
          title: const Text('Responder en grupos'),
          value: _bool('reply_in_groups', fallback: false),
          onChanged: (v) => _set('reply_in_groups', v.toString()),
        ),
        ListTile(
          title: const Text('Prefijo obligatorio en grupos'),
          subtitle: Text(_str('group_trigger_prefix').isEmpty ? 'Ninguno (responde a cualquier match)' : _str('group_trigger_prefix')),
          trailing: const Icon(Icons.edit_rounded, size: 18),
          onTap: () => _editStringSetting('group_trigger_prefix', 'Prefijo en grupos', 'Ej. !bot o /bot'),
        ),
        ListTile(
          title: const Text('Modo de lista de contactos'),
          subtitle: Text(_str('filter_mode', 'blocklist') == 'allowlist'
              ? 'Lista blanca (solo responde a permitidos)'
              : 'Lista negra (responde a todos menos bloqueados)'),
          trailing: SegmentedButton<String>(
            segments: const [
              ButtonSegment(value: 'blocklist', label: Text('Negra')),
              ButtonSegment(value: 'allowlist', label: Text('Blanca')),
            ],
            selected: {_str('filter_mode', 'blocklist')},
            onSelectionChanged: (s) => _set('filter_mode', s.first),
          ),
        ),

        const Divider(height: 28),
        _SectionTitle('Anti-bucle y tiempos humanos'),
        ListTile(
          title: const Text('Delay humano mínimo (ms)'),
          subtitle: Text('${_str('delay_min_ms', '1200')} ms'),
          onTap: () => _editStringSetting('delay_min_ms', 'Delay mínimo (ms)', '1200', numeric: true),
        ),
        ListTile(
          title: const Text('Delay humano máximo (ms)'),
          subtitle: Text('${_str('delay_max_ms', '2800')} ms'),
          onTap: () => _editStringSetting('delay_max_ms', 'Delay máximo (ms)', '2800', numeric: true),
        ),
        ListTile(
          title: const Text('Espaciado entre burbujas (ms)'),
          subtitle: Text('${_str('bubble_interval_ms', '900')} ms'),
          onTap: () => _editStringSetting('bubble_interval_ms', 'Espaciado multi-burbuja (ms)', '900', numeric: true),
        ),
        ListTile(
          title: const Text('Cooldown global por chat (seg)'),
          subtitle: Text('${_str('global_cooldown_sec', '2')} seg'),
          onTap: () => _editStringSetting('global_cooldown_sec', 'Cooldown global (seg)', '2', numeric: true),
        ),
        ListTile(
          title: const Text('Máx. respuestas por chat / hora'),
          subtitle: Text('${_str('max_replies_per_hour', '25')} respuestas/hora'),
          onTap: () => _editStringSetting('max_replies_per_hour', 'Límite por hora', '25', numeric: true),
        ),
        ListTile(
          title: const Text('Ventana de deduplicación (seg)'),
          subtitle: Text('${_str('dedup_window_sec', '45')} seg'),
          onTap: () => _editStringSetting('dedup_window_sec', 'Deduplicación (seg)', '45', numeric: true),
        ),
        ListTile(
          title: const Text('Palabras para reiniciar menú'),
          subtitle: Text(_str('reset_keywords', 'menu|inicio|salir|cancelar|volver')),
          onTap: () => _editStringSetting('reset_keywords', 'Palabras de reinicio', 'menu|inicio|salir'),
        ),
        ListTile(
          title: const Text('Mis nombres propios (separados por coma)'),
          subtitle: Text(_str('self_names').isEmpty ? 'No configurado' : _str('self_names')),
          onTap: () => _editStringSetting('self_names', 'Nombres propios a ignorar', 'Ej. Mi Nombre, Mi Negocio'),
        ),

        const Divider(height: 28),
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            _SectionTitle('Contactos y grupos (${_filters.length})'),
            FilledButton.tonalIcon(
              onPressed: _addFilterDialog,
              icon: const Icon(Icons.add_rounded, size: 18),
              label: const Text('Agregar'),
            ),
          ],
        ),
        if (_filters.isEmpty)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 8),
            child: Text('Sin filtros configurados.', style: TextStyle(color: cs.onSurfaceVariant)),
          ),
        for (final f in _filters)
          ListTile(
            leading: Icon(
              f.mode == 'block' ? Icons.block_rounded : Icons.verified_user_rounded,
              color: f.mode == 'block' ? Colors.red.shade600 : Colors.green.shade700,
            ),
            title: Text(f.chatPattern),
            subtitle: Text('${f.mode == 'block' ? 'Bloqueado' : 'Permitido'} • ${f.matchType}${f.note != null ? " • ${f.note}" : ""}'),
            trailing: IconButton(
              icon: const Icon(Icons.delete_outline_rounded),
              onPressed: () async {
                if (f.id != null) {
                  await DatabaseService.instance.deleteFilter(f.id!);
                  _load();
                }
              },
            ),
          ),

        const Divider(height: 28),
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            _SectionTitle('Horarios laborales (${_schedules.length})'),
            FilledButton.tonalIcon(
              onPressed: _addScheduleDialog,
              icon: const Icon(Icons.add_rounded, size: 18),
              label: const Text('Agregar'),
            ),
          ],
        ),
        if (_schedules.isEmpty)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 8),
            child: Text('Sin franjas: se considera siempre horario laboral.', style: TextStyle(color: cs.onSurfaceVariant)),
          ),
        for (final s in _schedules)
          ListTile(
            leading: const Icon(Icons.schedule_rounded),
            title: Text(ScheduleWindowItem.dayName(s.dayOfWeek)),
            subtitle: Text('${ScheduleWindowItem.formatMinute(s.startMinute)} – ${ScheduleWindowItem.formatMinute(s.endMinute)}'),
            trailing: IconButton(
              icon: const Icon(Icons.delete_outline_rounded),
              onPressed: () async {
                if (s.id != null) {
                  await DatabaseService.instance.deleteSchedule(s.id!);
                  _load();
                }
              },
            ),
          ),

        const Divider(height: 28),
        _SectionTitle('Cuenta y sincronización EMC'),
        ListenableBuilder(
          listenable: SyncService.instance,
          builder: (context, _) {
            final sync = SyncService.instance;
            final user = sync.session?.user;
            return Column(
              children: [
                if (user != null)
                  ListTile(
                    leading: const Icon(Icons.account_circle_outlined),
                    title: Text(user.nombreCompleto),
                    subtitle: Text('${user.correo} · Rol: ${user.rol}'),
                    trailing: const Icon(Icons.chevron_right_rounded),
                    onTap: () => Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => Scaffold(
                          appBar: AppBar(title: const Text('Mi perfil')),
                          body: const PerfilScreen(),
                        ),
                      ),
                    ),
                  ),
                ListTile(
                  leading: const Icon(Icons.dns_outlined),
                  title: const Text('Servidor API'),
                  subtitle: Text(sync.apiBaseUrl),
                  onTap: () => _editApiUrl(),
                ),
                ListTile(
                  leading: const Icon(Icons.sync_rounded),
                  title: const Text('Sincronizar ahora'),
                  subtitle: Text(
                    sync.lastSyncAt == null
                        ? 'Sin sincronización registrada'
                        : 'Última: ${sync.lastSyncAt}',
                  ),
                  trailing: sync.syncing
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.chevron_right_rounded),
                  onTap: sync.syncing ? null : sync.syncNow,
                ),
                ListTile(
                  leading: Icon(Icons.logout_rounded, color: cs.error),
                  title: Text('Cerrar sesión', style: TextStyle(color: cs.error)),
                  subtitle: const Text('Limpia el acceso y los datos sincronizados del teléfono.'),
                  onTap: sync.logout,
                ),
              ],
            );
          },
        ),

        const Divider(height: 28),
        _SectionTitle('Permisos y salud del ChatBot'),
        _seccionPermisos(cs),

        const Divider(height: 28),
        _SectionTitle('ChatBot EXPOINCO (A3)'),
        SwitchListTile(
          title: const Text('Flujo oficial EXPOINCO'),
          subtitle: const Text(
            'Constancia, pago, guiones en vivo, cliente directo y derivación (docs/05 §1 y §4).',
          ),
          value: _bool('chatbot_flow_enabled', fallback: true),
          onChanged: (v) => _set('chatbot_flow_enabled', v.toString()),
        ),
        SwitchListTile(
          title: const Text('Respuesta fija cuando no hay respuesta segura'),
          subtitle: const Text('Mensaje fijo y aviso al ejecutivo (docs/08 orden 6).'),
          value: _bool('fixed_fallback_enabled', fallback: true),
          onChanged: (v) => _set('fixed_fallback_enabled', v.toString()),
        ),
        ListTile(
          title: const Text('Texto de la respuesta fija'),
          subtitle: Text(
            _str('fixed_fallback_text').isEmpty
                ? 'Texto oficial por defecto'
                : _str('fixed_fallback_text'),
            maxLines: 3,
            overflow: TextOverflow.ellipsis,
          ),
          trailing: const Icon(Icons.edit_rounded, size: 18),
          onTap: () => _editStringSetting(
            'fixed_fallback_text',
            'Respuesta fija (sin respuesta segura)',
            'Gracias por escribir a EXPOINCO 2027…',
          ),
        ),
        ListTile(
          leading: const Icon(Icons.pause_circle_outline_rounded),
          title: const Text('Pausa del chat al derivar'),
          subtitle: Text(
            '${_str('pausa_derivacion_horas', '2')} horas · la publica el Admin y la app la consume (docs/08).',
          ),
        ),
        ListenableBuilder(
          listenable: ChatbotService.instance,
          builder: (context, _) {
            final bot = ChatbotService.instance;
            return Column(
              children: [
                ListTile(
                  leading: const Icon(Icons.verified_outlined),
                  title: const Text('Contexto oficial del ChatBot'),
                  subtitle: Text(
                    bot.contextoActualizadoEn == null
                        ? 'Sin sincronizar.'
                        : 'Sincronizado: ${bot.contextoActualizadoEn}',
                  ),
                  trailing: bot.ocupado
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.sync_rounded),
                  onTap: bot.ocupado
                      ? null
                      : () async {
                          await ChatbotService.instance.alSincronizar();
                          if (context.mounted) {
                            ScaffoldMessenger.of(context).showSnackBar(
                              const SnackBar(content: Text('ChatBot actualizado desde la API.')),
                            );
                          }
                        },
                ),
                ListTile(
                  leading: const Icon(Icons.upload_rounded),
                  title: const Text('Cola pendiente'),
                  subtitle: Text(
                    '${bot.conversacionesPendientes} conversaciones y ${bot.accionesPendientes} acciones por subir.',
                  ),
                ),
              ],
            );
          },
        ),

        const Divider(height: 28),
        _SectionTitle('Respaldo local y privacidad'),
        ListTile(
          leading: const Icon(Icons.verified_user_outlined),
          title: const Text('Conectado a la API de EMC (permiso INTERNET activo)'),
          subtitle: Text(
            'Sincroniza tu cartera, catálogo y reglas. Tus claves de IA y chats personales no se suben.\n'
            '${_dbPath.isEmpty ? 'SQLite WAL: replyflow.db' : 'BD: $_dbPath'}',
          ),
        ),
        Wrap(
          spacing: 10,
          runSpacing: 10,
          children: [
            FilledButton.icon(
              onPressed: _exportFile,
              icon: const Icon(Icons.upload_file_rounded, size: 18),
              label: const Text('Exportar JSON'),
            ),
            FilledButton.tonalIcon(
              onPressed: _importFile,
              icon: const Icon(Icons.download_rounded, size: 18),
              label: const Text('Importar JSON'),
            ),
            OutlinedButton.icon(
              onPressed: () async {
                final json = await DatabaseService.instance.exportBackupJson();
                await Clipboard.setData(ClipboardData(text: json));
                if (!context.mounted) return;
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(content: Text('Respaldo JSON copiado al portapapeles')),
                );
              },
              icon: const Icon(Icons.copy_rounded, size: 18),
              label: const Text('Copiar JSON'),
            ),
          ],
        ),
        const SizedBox(height: 12),
        SwitchListTile(
          title: const Text('Registrar mensajes ignorados en logs'),
          value: _bool('log_ignored', fallback: true),
          onChanged: (v) => _set('log_ignored', v.toString()),
        ),
        SwitchListTile(
          title: const Text('Notificaciones de derivación a humano'),
          value: _bool('handoff_notifications', fallback: true),
          onChanged: (v) => _set('handoff_notifications', v.toString()),
        ),
      ],
    );
  }

  /// Permisos de sistema que el ChatBot necesita en Android (los mismos cuatro del
  /// panel del ChatBot, ahora también accesibles desde Configuración — petición del
  /// propietario: las configuraciones de permisos no debían desaparecer).
  Widget _seccionPermisos(ColorScheme cs) {
    final esAndroid = NativeBridge.instance.esAndroid;
    if (!esAndroid) {
      return Card(
        elevation: 0,
        color: cs.surfaceContainerLow,
        child: const ListTile(
          leading: Icon(Icons.phone_android_rounded),
          title: Text('Los permisos del ChatBot se configuran en el teléfono Android'),
          subtitle: Text(
            'En el teléfono: Configuración → Permisos y salud del ChatBot. Aquí, en '
            'escritorio, el ChatBot se configura y supervisa pero no responde WhatsApp.',
          ),
        ),
      );
    }
    final status = _status;
    if (status == null) {
      return const Padding(
        padding: EdgeInsets.all(12),
        child: Center(child: CircularProgressIndicator()),
      );
    }
    Widget permiso({
      required String titulo,
      required String detalle,
      required bool ok,
      required String accion,
      required Future<void> Function() onAccion,
    }) {
      return ListTile(
        leading: Icon(
          ok ? Icons.check_circle_rounded : Icons.error_outline_rounded,
          color: ok ? Colors.green.shade600 : Colors.orange.shade700,
        ),
        title: Text(titulo),
        subtitle: Text(detalle),
        trailing: TextButton(
          onPressed: () async {
            await onAccion();
            await Future<void>.delayed(const Duration(milliseconds: 400));
            await _recargarEstado();
          },
          child: Text(accion),
        ),
      );
    }

    return Card(
      elevation: 0,
      color: cs.surfaceContainerLow,
      child: Column(
        children: [
          permiso(
            titulo: '1. Ajustes restringidos (APK instalado a mano)',
            detalle: 'Android 13-15: Info de la app → menú ⋮ → Permitir ajustes restringidos',
            ok: status.listenerEnabled,
            accion: 'Info app',
            onAccion: () => NativeBridge.instance.openAppDetailsSettings(),
          ),
          const Divider(height: 1),
          permiso(
            titulo: '2. Acceso a notificaciones',
            detalle: status.listenerConnected
                ? 'Conectado · Último evento: ${status.lastEventSummary}'
                : (status.listenerEnabled
                    ? 'Permitido. Si no responde, pulsa Reconectar'
                    : 'Obligatorio para leer y responder WhatsApp'),
            ok: status.listenerEnabled,
            accion: status.listenerEnabled ? 'Reconectar' : 'Activar',
            onAccion: () async {
              if (status.listenerEnabled) {
                await NativeBridge.instance.rebindListener();
              } else {
                await NativeBridge.instance.openNotificationListenerSettings();
              }
            },
          ),
          const Divider(height: 1),
          permiso(
            titulo: '3. Batería sin restricciones',
            detalle: status.ignoringBattery
                ? 'Optimización de batería desactivada'
                : 'Evita que ${status.manufacturer.isNotEmpty ? status.manufacturer : "Android"} cierre el servicio',
            ok: status.ignoringBattery,
            accion: status.ignoringBattery ? 'Revisar' : 'Exentar',
            onAccion: () => NativeBridge.instance.requestIgnoreBatteryOptimization(),
          ),
          const Divider(height: 1),
          permiso(
            titulo: '4. Alertas de asesor humano',
            detalle: status.postNotificationsGranted
                ? 'Permitido: te avisa cuando un chat pide hablar con una persona'
                : 'Opcional: notifica cuando el bot se pausa o deriva',
            ok: status.postNotificationsGranted,
            accion: status.postNotificationsGranted ? 'Probar' : 'Permitir',
            onAccion: () async {
              if (status.postNotificationsGranted) {
                await NativeBridge.instance.sendTestHandoffNotification();
              } else {
                await NativeBridge.instance.requestPostNotificationsPermission();
              }
            },
          ),
          const Divider(height: 1),
          ListTile(
            leading: const Icon(Icons.health_and_safety_outlined),
            title: const Text('Estado del servicio'),
            subtitle: Text(
              status.listenerConnected
                  ? 'Escuchando notificaciones de WhatsApp · ${status.model.isEmpty ? status.manufacturer : status.model} (API ${status.sdkInt})'
                  : 'Servicio a la espera: concede el acceso a notificaciones',
            ),
            trailing: IconButton(
              tooltip: 'Actualizar estado',
              icon: const Icon(Icons.refresh_rounded),
              onPressed: _recargarEstado,
            ),
          ),
        ],
      ),
    );
  }

  Future<void> _recargarEstado() async {
    try {
      final status = await NativeBridge.instance.getSystemStatus();
      if (mounted) setState(() => _status = status);
    } catch (_) {}
  }
}

class _SectionTitle extends StatelessWidget {
  final String text;
  const _SectionTitle(this.text);

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 6),
      child: Text(
        text,
        style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700),
      ),
    );
  }
}
