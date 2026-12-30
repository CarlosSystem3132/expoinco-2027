import 'package:material_ui/material_ui.dart';

import '../models/bot_models.dart';
import '../services/database_service.dart';
import '../services/local_matcher.dart';
import '../services/native_bridge.dart';

class _SimBubble {
  final bool isUser;
  final String text;
  final String? meta;
  final bool isIgnored;

  const _SimBubble({
    required this.isUser,
    required this.text,
    this.meta,
    this.isIgnored = false,
  });
}

class SimulatorScreen extends StatefulWidget {
  const SimulatorScreen({super.key});

  @override
  State<SimulatorScreen> createState() => _SimulatorScreenState();
}

class _SimulatorScreenState extends State<SimulatorScreen> {
  final TextEditingController _msgCtrl = TextEditingController();
  final TextEditingController _chatCtrl = TextEditingController(text: 'María González');
  final ScrollController _scrollCtrl = ScrollController();

  String _packageName = 'com.whatsapp';
  bool _isGroup = false;
  bool _persistState = true;
  bool _sending = false;
  String? _currentState;

  final List<_SimBubble> _bubbles = [
    const _SimBubble(
      isUser: false,
      text: 'Prueba tus reglas y menús con estado aquí usando el motor nativo Kotlin real.\n'
          'Ejemplo: escribe "hola", luego "1", o prueba un error como "preiso", o "pedido #4521".',
      meta: 'Simulador local',
    ),
  ];

  @override
  void dispose() {
    _msgCtrl.dispose();
    _chatCtrl.dispose();
    _scrollCtrl.dispose();
    super.dispose();
  }

  String get _chatKey =>
      '$_packageName|${LocalTextMatcher.normalize(_chatCtrl.text.trim())}|$_isGroup';

  Future<void> _send() async {
    final text = _msgCtrl.text.trim();
    if (text.isEmpty || _sending) return;
    _msgCtrl.clear();

    setState(() {
      _sending = true;
      _bubbles.add(_SimBubble(isUser: true, text: text));
    });
    _scrollToEnd();

    try {
      final result = await NativeBridge.instance.simulateMessage(
        packageName: _packageName,
        chatName: _chatCtrl.text.trim().isEmpty ? 'Cliente Demo' : _chatCtrl.text.trim(),
        senderName: _chatCtrl.text.trim().isEmpty ? 'Cliente Demo' : _chatCtrl.text.trim(),
        text: text,
        isGroup: _isGroup,
        persistState: _persistState,
        bypassTiming: true,
      );

      if (!mounted) return;
      setState(() {
        _currentState = result.nextState;
        if (result.shouldReply && result.bubbles.isNotEmpty) {
          final scoreText = result.matchScore != null
              ? ' • ${(result.matchScore! * 100).round()}%'
              : '';
          final meta =
              '${result.ruleName ?? "Regla"} (${matchTypeLabel(result.matchType ?? "")}$scoreText) • delay ${result.delayMs}ms'
              '${result.pauseChatSec > 0 ? " • pausa ${result.pauseChatSec ~/ 60}m" : ""}';
          for (var i = 0; i < result.bubbles.length; i++) {
            _bubbles.add(_SimBubble(
              isUser: false,
              text: result.bubbles[i],
              meta: i == result.bubbles.length - 1 ? meta : null,
            ));
          }
        } else {
          _bubbles.add(_SimBubble(
            isUser: false,
            text: 'No respondió: ${result.reason}',
            meta: statusLabel(result.status),
            isIgnored: true,
          ));
        }
        _sending = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _bubbles.add(_SimBubble(
          isUser: false,
          text: 'Error al simular: $e\n(El simulador nativo requiere ejecutarse en Android).',
          isIgnored: true,
        ));
        _sending = false;
      });
    }
    _scrollToEnd();
  }

  Future<void> _resetSession() async {
    await DatabaseService.instance.clearChatState(_chatKey);
    await DatabaseService.instance.resumeChat(_chatKey);
    if (!mounted) return;
    setState(() {
      _currentState = null;
      _bubbles.add(const _SimBubble(
        isUser: false,
        text: 'Estado y pausa del chat de prueba reiniciados.',
        meta: 'Sistema',
        isIgnored: true,
      ));
    });
    _scrollToEnd();
  }

  void _scrollToEnd() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollCtrl.hasClients) {
        _scrollCtrl.animateTo(
          _scrollCtrl.position.maxScrollExtent,
          duration: const Duration(milliseconds: 220),
          curve: Curves.easeOut,
        );
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;

    return Column(
      children: [
        // Config strip
        Container(
          padding: const EdgeInsets.fromLTRB(12, 8, 12, 8),
          decoration: BoxDecoration(
            color: cs.surfaceContainerLow,
            border: Border(bottom: BorderSide(color: cs.outlineVariant)),
          ),
          child: Column(
            children: [
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _chatCtrl,
                      decoration: const InputDecoration(
                        isDense: true,
                        labelText: 'Nombre del chat',
                        border: OutlineInputBorder(),
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  SegmentedButton<String>(
                    segments: const [
                      ButtonSegment(value: 'com.whatsapp', label: Text('WA')),
                      ButtonSegment(value: 'com.whatsapp.w4b', label: Text('Biz')),
                    ],
                    selected: {_packageName},
                    onSelectionChanged: (s) => setState(() => _packageName = s.first),
                  ),
                ],
              ),
              const SizedBox(height: 6),
              Row(
                children: [
                  FilterChip(
                    visualDensity: VisualDensity.compact,
                    label: Text(_isGroup ? 'Grupo' : 'Chat 1:1'),
                    selected: _isGroup,
                    onSelected: (v) => setState(() => _isGroup = v),
                  ),
                  const SizedBox(width: 6),
                  FilterChip(
                    visualDensity: VisualDensity.compact,
                    label: const Text('Guardar estado'),
                    selected: _persistState,
                    onSelected: (v) => setState(() => _persistState = v),
                  ),
                  const Spacer(),
                  if (_currentState != null)
                    Chip(
                      visualDensity: VisualDensity.compact,
                      avatar: const Icon(Icons.account_tree_rounded, size: 14),
                      label: Text(_currentState!, style: const TextStyle(fontSize: 11)),
                    ),
                  IconButton(
                    tooltip: 'Reiniciar estado y pausa',
                    onPressed: _resetSession,
                    icon: const Icon(Icons.restart_alt_rounded),
                  ),
                ],
              ),
            ],
          ),
        ),

        // Chat bubbles
        Expanded(
          child: ListView.builder(
            controller: _scrollCtrl,
            padding: const EdgeInsets.all(14),
            itemCount: _bubbles.length,
            itemBuilder: (_, idx) {
              final b = _bubbles[idx];
              final align = b.isUser ? Alignment.centerRight : Alignment.centerLeft;
              final bg = b.isUser
                  ? cs.primaryContainer
                  : (b.isIgnored ? cs.surfaceContainerHighest : cs.secondaryContainer);

              return Align(
                alignment: align,
                child: Container(
                  constraints: BoxConstraints(maxWidth: MediaQuery.of(context).size.width * 0.82),
                  margin: const EdgeInsets.only(bottom: 10),
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                  decoration: BoxDecoration(
                    color: bg,
                    borderRadius: BorderRadius.circular(16),
                  ),
                  child: Column(
                    crossAxisAlignment: b.isUser ? CrossAxisAlignment.end : CrossAxisAlignment.start,
                    children: [
                      Text(b.text, style: const TextStyle(fontSize: 14)),
                      if (b.meta != null) ...[
                        const SizedBox(height: 4),
                        Text(
                          b.meta!,
                          style: TextStyle(fontSize: 10, color: cs.onSurfaceVariant),
                        ),
                      ],
                    ],
                  ),
                ),
              );
            },
          ),
        ),

        // Quick test chips
        SizedBox(
          height: 38,
          child: ListView(
            padding: const EdgeInsets.symmetric(horizontal: 12),
            scrollDirection: Axis.horizontal,
            children: [
              for (final sample in ['hola', '1', 'preiso', 'orario', 'pedido #4521', '4', 'menu'])
                Padding(
                  padding: const EdgeInsets.only(right: 6),
                  child: ActionChip(
                    visualDensity: VisualDensity.compact,
                    label: Text(sample, style: const TextStyle(fontSize: 12)),
                    onPressed: () {
                      _msgCtrl.text = sample;
                      _send();
                    },
                  ),
                ),
            ],
          ),
        ),

        // Composer
        SafeArea(
          top: false,
          child: Padding(
            padding: const EdgeInsets.fromLTRB(12, 6, 12, 10),
            child: Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _msgCtrl,
                    textInputAction: TextInputAction.send,
                    onSubmitted: (_) => _send(),
                    decoration: InputDecoration(
                      hintText: 'Escribe un mensaje simulado...',
                      filled: true,
                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(24),
                        borderSide: BorderSide.none,
                      ),
                      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                IconButton.filled(
                  onPressed: _sending ? null : _send,
                  icon: const Icon(Icons.send_rounded),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }
}
