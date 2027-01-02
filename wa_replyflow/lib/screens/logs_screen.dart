import 'package:intl/intl.dart';
import 'package:material_ui/material_ui.dart';

import '../models/bot_models.dart';
import '../services/database_service.dart';
import 'rule_editor_screen.dart';

class LogsScreen extends StatefulWidget {
  /// Filtro con el que abre la pantalla ('all', 'replied', 'ignored'…).
  final String filtroInicial;

  const LogsScreen({super.key, this.filtroInicial = 'all'});

  @override
  State<LogsScreen> createState() => _LogsScreenState();
}

class _LogsScreenState extends State<LogsScreen> {
  bool _loading = true;
  String _filter = 'all';
  List<ReplyLogItem> _logs = [];
  final TextEditingController _searchCtrl = TextEditingController();

  @override
  void initState() {
    super.initState();
    _filter = widget.filtroInicial;
    _load();
  }

  @override
  void dispose() {
    _searchCtrl.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    final logs = await DatabaseService.instance.getLogs(
      filter: _filter,
      search: _searchCtrl.text,
    );
    if (!mounted) return;
    setState(() {
      _logs = logs;
      _loading = false;
    });
  }

  Future<void> _confirmClear() async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Limpiar historial'),
        content: const Text('¿Eliminar todos los registros de actividad local?'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancelar')),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Limpiar')),
        ],
      ),
    );
    if (ok == true) {
      await DatabaseService.instance.clearLogs();
      _load();
    }
  }

  Color _statusColor(String status) {
    if (status == 'replied') return Colors.green.shade700;
    if (status == 'simulated') return Colors.blue.shade700;
    if (status.startsWith('error_')) return Colors.red.shade700;
    return Colors.grey.shade700;
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final filters = [
      ('all', 'Todos'),
      ('replied', 'Respondidos'),
      ('simulated', 'Simulados'),
      ('ignored', 'Ignorados'),
      ('error', 'Errores'),
    ];

    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 12, 8, 6),
          child: Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _searchCtrl,
                  decoration: InputDecoration(
                    isDense: true,
                    hintText: 'Filtrar por contacto, mensaje o regla...',
                    prefixIcon: const Icon(Icons.search_rounded),
                    filled: true,
                    border: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(14),
                      borderSide: BorderSide.none,
                    ),
                  ),
                  onChanged: (_) => _load(),
                ),
              ),
              IconButton(
                tooltip: 'Limpiar historial',
                onPressed: _logs.isEmpty ? null : _confirmClear,
                icon: const Icon(Icons.delete_sweep_outlined),
              ),
            ],
          ),
        ),
        SizedBox(
          height: 42,
          child: ListView.separated(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            scrollDirection: Axis.horizontal,
            itemCount: filters.length,
            separatorBuilder: (_, _) => const SizedBox(width: 8),
            itemBuilder: (_, idx) {
              final (key, label) = filters[idx];
              return ChoiceChip(
                label: Text(label),
                selected: _filter == key,
                onSelected: (_) {
                  setState(() => _filter = key);
                  _load();
                },
              );
            },
          ),
        ),
        const SizedBox(height: 6),
        Expanded(
          child: _loading
              ? const Center(child: CircularProgressIndicator())
              : _logs.isEmpty
                  ? Center(
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(Icons.history_rounded, size: 48, color: cs.outline),
                          const SizedBox(height: 8),
                          const Text('Sin actividad registrada aún'),
                        ],
                      ),
                    )
                  : RefreshIndicator(
                      onRefresh: _load,
                      child: ListView.builder(
                        padding: const EdgeInsets.fromLTRB(16, 4, 16, 24),
                        itemCount: _logs.length,
                        itemBuilder: (_, idx) {
                          final log = _logs[idx];
                          final color = _statusColor(log.status);
                          final timeStr = DateFormat('dd/MM HH:mm:ss')
                              .format(DateTime.fromMillisecondsSinceEpoch(log.createdAt));

                          return Card(
                            elevation: 0,
                            margin: const EdgeInsets.only(bottom: 8),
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
                                          '${log.chatName} • ${appLabel(log.packageName)}',
                                          style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13),
                                          overflow: TextOverflow.ellipsis,
                                        ),
                                      ),
                                      Container(
                                        padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                                        decoration: BoxDecoration(
                                          color: color.withValues(alpha: 0.12),
                                          borderRadius: BorderRadius.circular(6),
                                        ),
                                        child: Text(
                                          statusLabel(log.status),
                                          style: TextStyle(fontSize: 10, fontWeight: FontWeight.w700, color: color),
                                        ),
                                      ),
                                    ],
                                  ),
                                  const SizedBox(height: 4),
                                  Text(
                                    '← ${log.senderName.isEmpty ? log.chatName : log.senderName}: ${log.incomingText}',
                                    maxLines: 2,
                                    overflow: TextOverflow.ellipsis,
                                    style: const TextStyle(fontSize: 13),
                                  ),
                                  if (log.replyText != null && log.replyText!.isNotEmpty) ...[
                                    const SizedBox(height: 3),
                                    Text(
                                      '→ ${log.replyText}',
                                      maxLines: 2,
                                      overflow: TextOverflow.ellipsis,
                                      style: TextStyle(fontSize: 12, color: cs.onSurfaceVariant),
                                    ),
                                  ],
                                  const SizedBox(height: 4),
                                  // Quién respondió y con qué (petición del propietario:
                                  // en los logs debe verse quién y qué respondió el ChatBot).
                                  Text(
                                    _quienRespondio(log),
                                    style: TextStyle(fontSize: 11.5, color: cs.primary, fontWeight: FontWeight.w600),
                                  ),
                                  const SizedBox(height: 4),
                                  Wrap(
                                    spacing: 4,
                                    runSpacing: 0,
                                    crossAxisAlignment: WrapCrossAlignment.center,
                                    children: [
                                      Text(
                                        timeStr,
                                        style: TextStyle(fontSize: 11, color: cs.outline),
                                      ),
                                      // Agregar respuesta a un mensaje recibido (petición del
                                      // propietario): crea una regla con el mensaje ya cargado.
                                      TextButton(
                                        style: TextButton.styleFrom(
                                          visualDensity: VisualDensity.compact,
                                          padding: const EdgeInsets.symmetric(horizontal: 8),
                                        ),
                                        onPressed: () => _crearRespuestaDesde(log),
                                        child: const Text('Crear respuesta', style: TextStyle(fontSize: 11)),
                                      ),
                                      TextButton(
                                        style: TextButton.styleFrom(
                                          visualDensity: VisualDensity.compact,
                                          padding: const EdgeInsets.symmetric(horizontal: 8),
                                        ),
                                        onPressed: () async {
                                          await DatabaseService.instance.pauseChat(
                                            chatKey: log.chatKey,
                                            packageName: log.packageName,
                                            chatName: log.chatName,
                                            isGroup: log.isGroup,
                                            durationSec: 7200,
                                            reason: 'Pausa manual desde Logs',
                                          );
                                          if (!context.mounted) return;
                                          ScaffoldMessenger.of(context).showSnackBar(
                                            SnackBar(content: Text('Chat ${log.chatName} pausado 2h')),
                                          );
                                        },
                                        child: const Text('Pausar 2h', style: TextStyle(fontSize: 11)),
                                      ),
                                    ],
                                  ),
                                ],
                              ),
                            ),
                          );
                        },
                      ),
                    ),
        ),
      ],
    );
  }

  /// Describe quién respondió este mensaje: el ChatBot con una regla, el flujo
  /// EXPOINCO, una simulación, o nadie (ignorado / enviado por ti).
  String _quienRespondio(ReplyLogItem log) {
    final regla = log.ruleName ?? '';
    if (log.status == 'replied_flow') {
      return 'Respondió: ChatBot EXPOINCO (${regla.replaceFirst('ChatBot EXPOINCO · ', '').isEmpty ? 'flujo oficial' : regla.replaceFirst('ChatBot EXPOINCO · ', '')})';
    }
    if (log.status == 'replied') {
      return 'Respondió: ChatBot · regla «${regla.isEmpty ? 'sin nombre' : regla}»'
          '${log.matchType != null ? ' (${matchTypeLabel(log.matchType!)})' : ''}';
    }
    if (log.status == 'simulated') {
      return 'Simulación del simulador${regla.isEmpty ? '' : ' · $regla'} (no se envió)';
    }
    if (log.status == 'ignored_no_match') {
      return 'No respondió: ninguna regla coincidió — crea una respuesta con el botón de abajo';
    }
    if (log.status == 'ignored_paused') {
      return 'No respondió: chat en pausa (derivado a un humano)';
    }
    if (log.status == 'error_send_failed') {
      return 'Falló el envío de la respuesta${regla.isEmpty ? '' : ' · $regla'}';
    }
    if (log.status.startsWith('ignored')) {
      return 'No respondió: ${statusLabel(log.status).toLowerCase()}';
    }
    return regla.isEmpty ? '' : 'Respondió: $regla';
  }

  /// Abre el editor de reglas con el mensaje recibido ya cargado como patrón,
  /// para agregarle una respuesta en un toque (petición del propietario).
  Future<void> _crearRespuestaDesde(ReplyLogItem log) async {
    final creada = await Navigator.of(context).push<bool>(
      MaterialPageRoute(
        builder: (_) => RuleEditorScreen(
          patronInicial: log.incomingText,
          nombreSugerido: 'Respuesta a «${log.incomingText.length > 30 ? '${log.incomingText.substring(0, 30)}…' : log.incomingText}»',
        ),
      ),
    );
    if (creada == true && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Respuesta creada: el ChatBot ya la usará.')),
      );
      _load();
    }
  }
}