import 'package:intl/intl.dart';
import 'package:material_ui/material_ui.dart';

import '../models/bot_models.dart';
import '../services/chatbot_service.dart';
import '../services/database_service.dart';
import '../services/native_bridge.dart';
import 'package:intl/intl.dart' show DateFormat;

class DashboardScreen extends StatefulWidget {
  final VoidCallback onOpenRules;
  final VoidCallback onOpenSimulator;
  final VoidCallback? onOpenConocimiento;
  final VoidCallback? onOpenMisConocimientos;
  final VoidCallback? onOpenLogsIgnorados;

  const DashboardScreen({
    super.key,
    required this.onOpenRules,
    required this.onOpenSimulator,
    this.onOpenConocimiento,
    this.onOpenMisConocimientos,
    this.onOpenLogsIgnorados,
  });

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> with WidgetsBindingObserver {
  bool _loading = true;
  SystemStatus _status = const SystemStatus();
  DashboardStats _stats = const DashboardStats();
  Map<String, String> _settings = {};
  List<ChatSessionItem> _pausedChats = [];

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _refresh();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      _refresh();
    }
  }

  bool _boolSetting(String key, {bool fallback = true}) {
    final val = _settings[key]?.toLowerCase();
    if (val == null) return fallback;
    return val == 'true' || val == '1';
  }

  String _fechaCorta(String iso) {
    final parsed = DateTime.tryParse(iso)?.toLocal();
    if (parsed == null) return iso;
    return DateFormat('dd/MM HH:mm').format(parsed);
  }

  Future<void> _refresh() async {
    final status = await NativeBridge.instance.getSystemStatus();
    final stats = await DatabaseService.instance.getDashboardStats();
    final settings = await DatabaseService.instance.getSettings();
    final paused = await DatabaseService.instance.getPausedSessions();
    await ChatbotService.instance.recargarDesdeLocal();
    if (!mounted) return;
    setState(() {
      _status = status;
      _stats = stats;
      _settings = settings;
      _pausedChats = paused;
      _loading = false;
    });
  }

  Future<void> _toggleSetting(String key, bool value) async {
    await DatabaseService.instance.setSetting(key, value ? 'true' : 'false');
    await _refresh();
  }

  Future<void> _resumeChat(ChatSessionItem session) async {
    await DatabaseService.instance.resumeChat(session.chatKey);
    await _refresh();
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text('Bot reanudado para ${session.chatName}')),
    );
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final esAndroid = NativeBridge.instance.esAndroid;
    final botEnabled = _boolSetting('bot_enabled');
    final waEnabled = _boolSetting('enable_whatsapp');
    final waBizEnabled = _boolSetting('enable_whatsapp_business');

    return RefreshIndicator(
      onRefresh: _refresh,
      child: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.fromLTRB(16, 12, 16, 96),
              children: [
                // Master Switch Card
                Card(
                  elevation: 0,
                  color: botEnabled ? cs.primaryContainer : cs.surfaceContainerHighest,
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
                  child: Padding(
                    padding: const EdgeInsets.all(18),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            CircleAvatar(
                              radius: 24,
                              backgroundColor: botEnabled ? cs.primary : cs.outline,
                              child: Icon(
                                botEnabled ? Icons.smart_toy_rounded : Icons.pause_rounded,
                                color: Colors.white,
                              ),
                            ),
                            const SizedBox(width: 14),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(
                                    botEnabled ? 'ReplyFlow Activo' : 'ReplyFlow En Pausa',
                                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                                          fontWeight: FontWeight.w700,
                                          color: botEnabled ? cs.onPrimaryContainer : cs.onSurface,
                                        ),
                                  ),
                                  Text(
                                    !esAndroid
                                        ? 'Se ejecuta en tu teléfono Android • configuración local'
                                        : _status.listenerConnected
                                            ? 'Servicio conectado • 100% local (\$0)'
                                            : (_status.listenerEnabled
                                                ? 'Permiso activo • esperando enlace'
                                                : 'Falta activar acceso a notificaciones'),
                                    style: Theme.of(context).textTheme.bodySmall?.copyWith(
                                          color: botEnabled
                                              ? cs.onPrimaryContainer.withValues(alpha: 0.8)
                                              : cs.onSurfaceVariant,
                                        ),
                                  ),
                                ],
                              ),
                            ),
                            Switch(
                              value: botEnabled,
                              onChanged: (v) => _toggleSetting('bot_enabled', v),
                            ),
                          ],
                        ),
                        const SizedBox(height: 14),
                        Wrap(
                          spacing: 8,
                          runSpacing: 8,
                          children: [
                            FilterChip(
                              selected: waEnabled,
                              label: const Text('WhatsApp'),
                              avatar: Icon(
                                Icons.chat_rounded,
                                size: 18,
                                color: _status.whatsappInstalled ? cs.primary : cs.outline,
                              ),
                              onSelected: (v) => _toggleSetting('enable_whatsapp', v),
                            ),
                            FilterChip(
                              selected: waBizEnabled,
                              label: const Text('WA Business'),
                              avatar: Icon(
                                Icons.business_center_rounded,
                                size: 18,
                                color: _status.whatsappBusinessInstalled ? cs.primary : cs.outline,
                              ),
                              onSelected: (v) => _toggleSetting('enable_whatsapp_business', v),
                            ),
                            ActionChip(
                              avatar: const Icon(Icons.play_arrow_rounded, size: 18),
                              label: const Text('Simular'),
                              onPressed: widget.onOpenSimulator,
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                ),

                const SizedBox(height: 14),

                // ChatBot EXPOINCO (A3): contexto oficial y colas
                ListenableBuilder(
                  listenable: ChatbotService.instance,
                  builder: (context, _) {
                    final bot = ChatbotService.instance;
                    final contextoOk = bot.contexto != null;
                    return Card(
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
                                Icon(
                                  Icons.smart_toy_rounded,
                                  color: contextoOk ? cs.primary : Colors.orange.shade700,
                                ),
                                const SizedBox(width: 8),
                                const Expanded(
                                  child: Text(
                                    'ChatBot EXPOINCO',
                                    style: TextStyle(fontWeight: FontWeight.w700),
                                  ),
                                ),
                                if (bot.ocupado)
                                  const SizedBox(
                                    width: 16,
                                    height: 16,
                                    child: CircularProgressIndicator(strokeWidth: 2),
                                  ),
                              ],
                            ),
                            const SizedBox(height: 6),
                            Text(
                              contextoOk
                                  ? 'Conocimiento oficial sincronizado.'
                                      '${bot.contextoActualizadoEn != null ? " Última: ${_fechaCorta(bot.contextoActualizadoEn!)}" : ""}'
                                  : 'Sin conocimiento oficial: sincroniza para que el ChatBot cite cifras oficiales.',
                              style: TextStyle(fontSize: 12, color: cs.onSurfaceVariant),
                            ),
                            if (bot.conversacionesPendientes > 0 || bot.accionesPendientes > 0)
                              Padding(
                                padding: const EdgeInsets.only(top: 4),
                                child: Text(
                                  'Pendientes por subir: ${bot.conversacionesPendientes} conversaciones · '
                                  '${bot.accionesPendientes} acciones',
                                  style: TextStyle(fontSize: 12, color: Colors.orange.shade800),
                                ),
                              ),
                            if (bot.ultimoError != null)
                              Padding(
                                padding: const EdgeInsets.only(top: 4),
                                child: Text(
                                  bot.ultimoError!,
                                  style: TextStyle(fontSize: 12, color: cs.error),
                                ),
                              ),
                            const SizedBox(height: 8),
                            Wrap(
                              spacing: 8,
                              runSpacing: 6,
                              children: [
                                ActionChip(
                                  avatar: const Icon(Icons.verified_rounded, size: 16),
                                  label: const Text('Conocimiento oficial'),
                                  onPressed: widget.onOpenConocimiento,
                                ),
                                ActionChip(
                                  avatar: const Icon(Icons.lightbulb_rounded, size: 16),
                                  label: const Text('Mis conocimientos'),
                                  onPressed: widget.onOpenMisConocimientos,
                                ),
                                ActionChip(
                                  avatar: const Icon(Icons.sync_rounded, size: 16),
                                  label: const Text('Sincronizar'),
                                  onPressed: bot.ocupado
                                      ? null
                                      : () async {
                                          await ChatbotService.instance.alSincronizar();
                                          await _refresh();
                                        },
                                ),
                              ],
                            ),
                          ],
                        ),
                      ),
                    );
                  },
                ),

                const SizedBox(height: 14),

                // Stats Grid
                Row(
                  children: [
                    Expanded(
                      child: _StatCard(
                        icon: Icons.mark_chat_read_rounded,
                        label: 'Respuestas hoy',
                        value: '${_stats.repliesToday}',
                        subtitle: '${_stats.replies7d} últimos 7 días',
                        color: cs.primary,
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: _StatCard(
                        icon: Icons.rule_rounded,
                        label: 'Reglas activas',
                        value: '${_stats.activeRules}',
                        subtitle: 'de ${_stats.totalRules} totales',
                        color: cs.tertiary,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 10),
                Row(
                  children: [
                    Expanded(
                      child: _StatCard(
                        icon: Icons.pause_circle_outline_rounded,
                        label: 'Chats pausados',
                        value: '${_stats.pausedChats}',
                        subtitle: 'handoff humano',
                        color: Colors.orange.shade700,
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: InkWell(
                        borderRadius: BorderRadius.circular(16),
                        onTap: widget.onOpenLogsIgnorados,
                        child: _StatCard(
                          icon: Icons.filter_alt_outlined,
                          label: 'Ignorados hoy',
                          value: '${_stats.ignoredToday}',
                          subtitle: 'toca para verlos y crear respuestas',
                          color: cs.secondary,
                        ),
                      ),
                    ),
                  ],
                ),

                const SizedBox(height: 18),

                // Android 15 Health Checklist — en escritorio, banner de supervisión (RF-24)
                if (!esAndroid) ...[
                  Card(
                    elevation: 0,
                    color: cs.secondaryContainer,
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
                    child: const Padding(
                      padding: EdgeInsets.all(16),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              Icon(Icons.desktop_windows_rounded),
                              SizedBox(width: 8),
                              Expanded(
                                child: Text(
                                  'Modo escritorio: configuración y supervisión',
                                  style: TextStyle(fontWeight: FontWeight.w700),
                                ),
                              ),
                            ],
                          ),
                          SizedBox(height: 6),
                          Text(
                            'El ChatBot responde WhatsApp desde tu teléfono Android (RF-24). Aquí '
                            'configuras reglas, horarios y filtros, revisas los registros y usas el '
                            'simulador con el motor local. Todo se sincroniza con tu teléfono.',
                            style: TextStyle(fontSize: 13),
                          ),
                        ],
                      ),
                    ),
                  ),
                ],
                Text(
                  esAndroid
                      ? 'Estado del Sistema (Android ${_status.sdkInt > 0 ? _status.sdkInt : "15"})'
                      : 'Permisos del ChatBot (se configuran en el teléfono Android)',
                  style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 8),
                Card(
                  elevation: 0,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(16),
                    side: BorderSide(color: cs.outlineVariant),
                  ),
                  child: Column(
                    children: [
                      _CheckRow(
                        title: '1. Ajustes restringidos (APK sideload)',
                        subtitle: esAndroid
                            ? 'En Android 13-15: Info app → menú ⋮ → Permitir ajustes restringidos'
                            : 'Se configura en el teléfono Android',
                        ok: _status.listenerEnabled,
                        actionLabel: esAndroid ? 'Info app' : 'En el teléfono',
                        onAction: () => NativeBridge.instance.openAppDetailsSettings(),
                      ),
                      const Divider(height: 1),
                      _CheckRow(
                        title: '2. Acceso a notificaciones',
                        subtitle: _status.listenerConnected
                            ? 'Conectado • Último: ${_status.lastEventSummary}'
                            : (_status.listenerEnabled
                                ? 'Permitido (si no responde, pulsa Reconectar)'
                                : 'Obligatorio para leer y responder WhatsApp'),
                        ok: _status.listenerEnabled,
                        actionLabel: _status.listenerEnabled ? 'Reconectar' : 'Activar',
                        onAction: () async {
                          if (_status.listenerEnabled) {
                            await NativeBridge.instance.rebindListener();
                            await Future<void>.delayed(const Duration(milliseconds: 500));
                            await _refresh();
                          } else {
                            await NativeBridge.instance.openNotificationListenerSettings();
                          }
                        },
                      ),
                      const Divider(height: 1),
                      _CheckRow(
                        title: '3. Batería sin restricciones',
                        subtitle: _status.ignoringBattery
                            ? 'Optimización de batería desactivada'
                            : 'Evita que ${_status.manufacturer.isNotEmpty ? _status.manufacturer : "Android"} mate el servicio',
                        ok: _status.ignoringBattery,
                        actionLabel: _status.ignoringBattery ? 'Revisar' : 'Exentar',
                        onAction: () => NativeBridge.instance.requestIgnoreBatteryOptimization(),
                      ),
                      const Divider(height: 1),
                      _CheckRow(
                        title: '4. Alertas de asesor humano',
                        subtitle: _status.postNotificationsGranted
                            ? 'Permitido para avisarte cuando un chat pide humano'
                            : 'Opcional: te notifica cuando el bot se pausa',
                        ok: _status.postNotificationsGranted,
                        actionLabel: _status.postNotificationsGranted ? 'Probar' : 'Permitir',
                        onAction: () async {
                          if (_status.postNotificationsGranted) {
                            await NativeBridge.instance.sendTestHandoffNotification();
                          } else {
                            await NativeBridge.instance.requestPostNotificationsPermission();
                            await _refresh();
                          }
                        },
                      ),
                    ],
                  ),
                ),

                if (_pausedChats.isNotEmpty) ...[
                  const SizedBox(height: 18),
                  Text(
                    'Chats en pausa (atención humana)',
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700),
                  ),
                  const SizedBox(height: 8),
                  Card(
                    elevation: 0,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(16),
                      side: BorderSide(color: cs.outlineVariant),
                    ),
                    child: Column(
                      children: [
                        for (var i = 0; i < _pausedChats.length; i++) ...[
                          if (i > 0) const Divider(height: 1),
                          ListTile(
                            leading: CircleAvatar(
                              backgroundColor: Colors.orange.shade100,
                              child: Icon(Icons.support_agent_rounded, color: Colors.orange.shade800),
                            ),
                            title: Text(_pausedChats[i].chatName),
                            subtitle: Text(
                              '${appLabel(_pausedChats[i].packageName)} • ${_pausedChats[i].pausedUntil == -1 ? "Pausa indefinida" : "Hasta ${DateFormat('HH:mm dd/MM').format(DateTime.fromMillisecondsSinceEpoch(_pausedChats[i].pausedUntil!))}"}',
                            ),
                            trailing: FilledButton.tonal(
                              onPressed: () => _resumeChat(_pausedChats[i]),
                              child: const Text('Reanudar'),
                            ),
                          ),
                        ],
                      ],
                    ),
                  ),
                ],

                if (_stats.topRules.isNotEmpty) ...[
                  const SizedBox(height: 18),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Expanded(
                        child: Text(
                          'Reglas más disparadas',
                          style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700),
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                      TextButton(
                        onPressed: widget.onOpenRules,
                        child: const Text('Ver todas'),
                      ),
                    ],
                  ),
                  Card(
                    elevation: 0,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(16),
                      side: BorderSide(color: cs.outlineVariant),
                    ),
                    child: Column(
                      children: [
                        for (var i = 0; i < _stats.topRules.length; i++) ...[
                          if (i > 0) const Divider(height: 1),
                          ListTile(
                            title: Text(_stats.topRules[i].name),
                            subtitle: Text('${_stats.topRules[i].category} • ${matchTypeLabel(_stats.topRules[i].matchType)}'),
                            trailing: Chip(
                              label: Text('${_stats.topRules[i].hitCount}'),
                              visualDensity: VisualDensity.compact,
                            ),
                          ),
                        ],
                      ],
                    ),
                  ),
                ],
              ],
            ),
    );
  }
}

class _StatCard extends StatelessWidget {
  final IconData icon;
  final String label;
  final String value;
  final String subtitle;
  final Color color;

  const _StatCard({
    required this.icon,
    required this.label,
    required this.value,
    required this.subtitle,
    required this.color,
  });

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    return Card(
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
            Icon(icon, color: color, size: 22),
            const SizedBox(height: 8),
            Text(
              value,
              style: Theme.of(context).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w800),
            ),
            Text(label, style: Theme.of(context).textTheme.labelMedium),
            Text(
              subtitle,
              style: Theme.of(context).textTheme.bodySmall?.copyWith(color: cs.onSurfaceVariant),
            ),
          ],
        ),
      ),
    );
  }
}

class _CheckRow extends StatelessWidget {
  final String title;
  final String subtitle;
  final bool ok;
  final String actionLabel;
  final VoidCallback onAction;

  const _CheckRow({
    required this.title,
    required this.subtitle,
    required this.ok,
    required this.actionLabel,
    required this.onAction,
  });

  @override
  Widget build(BuildContext context) {
    return ListTile(
      leading: Icon(
        ok ? Icons.check_circle_rounded : Icons.warning_amber_rounded,
        color: ok ? Colors.green.shade600 : Colors.orange.shade700,
      ),
      title: Text(title, style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600)),
      subtitle: Text(subtitle, style: const TextStyle(fontSize: 12)),
      trailing: TextButton(
        onPressed: onAction,
        child: Text(actionLabel),
      ),
    );
  }
}
