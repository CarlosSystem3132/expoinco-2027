import 'package:intl/intl.dart';
import 'package:material_ui/material_ui.dart';

import '../models/bot_models.dart';
import '../services/database_service.dart';

class LogsScreen extends StatefulWidget {
  const LogsScreen({super.key});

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
                                    '← ${log.incomingText}',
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
                                  const SizedBox(height: 6),
                                  Row(
                                    children: [
                                      Text(
                                        '$timeStr${log.ruleName != null ? " • ${log.ruleName}" : ""}',
                                        style: TextStyle(fontSize: 11, color: cs.outline),
                                      ),
                                      const Spacer(),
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
}
