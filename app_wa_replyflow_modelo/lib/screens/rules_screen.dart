import 'package:material_ui/material_ui.dart';

import '../models/bot_models.dart';
import '../services/database_service.dart';
import 'rule_editor_screen.dart';

class RulesScreen extends StatefulWidget {
  const RulesScreen({super.key});

  @override
  State<RulesScreen> createState() => _RulesScreenState();
}

class _RulesScreenState extends State<RulesScreen> {
  bool _loading = true;
  List<RuleItem> _rules = [];
  List<String> _categories = ['Todas'];
  String _selectedCategory = 'Todas';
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
    final cats = await DatabaseService.instance.getCategories();
    final rules = await DatabaseService.instance.getRules(
      search: _searchCtrl.text,
      category: _selectedCategory,
    );
    if (!mounted) return;
    setState(() {
      _categories = ['Todas', ...cats];
      if (!_categories.contains(_selectedCategory)) _selectedCategory = 'Todas';
      _rules = rules;
      _loading = false;
    });
  }

  Future<void> _openEditor([RuleItem? rule]) async {
    final saved = await Navigator.of(context).push<bool>(
      MaterialPageRoute(builder: (_) => RuleEditorScreen(existingRule: rule)),
    );
    if (saved == true) _load();
  }

  Future<void> _deleteRule(RuleItem rule) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Eliminar regla'),
        content: Text('¿Seguro que deseas eliminar "${rule.name}"?'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancelar')),
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: Theme.of(context).colorScheme.error),
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('Eliminar'),
          ),
        ],
      ),
    );
    if (confirmed == true && rule.id != null) {
      await DatabaseService.instance.deleteRule(rule.id!);
      _load();
    }
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;

    return Scaffold(
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
            child: TextField(
              controller: _searchCtrl,
              decoration: InputDecoration(
                hintText: 'Buscar reglas, palabras clave o respuestas...',
                prefixIcon: const Icon(Icons.search_rounded),
                suffixIcon: _searchCtrl.text.isEmpty
                    ? null
                    : IconButton(
                        icon: const Icon(Icons.clear_rounded),
                        onPressed: () {
                          _searchCtrl.clear();
                          _load();
                        },
                      ),
                filled: true,
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(14),
                  borderSide: BorderSide.none,
                ),
                contentPadding: const EdgeInsets.symmetric(vertical: 0),
              ),
              onChanged: (_) => _load(),
            ),
          ),
          SizedBox(
            height: 44,
            child: ListView.separated(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              scrollDirection: Axis.horizontal,
              itemCount: _categories.length,
              separatorBuilder: (_, _) => const SizedBox(width: 8),
              itemBuilder: (_, idx) {
                final cat = _categories[idx];
                return ChoiceChip(
                  label: Text(cat),
                  selected: _selectedCategory == cat,
                  onSelected: (_) {
                    setState(() => _selectedCategory = cat);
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
                : _rules.isEmpty
                    ? Center(
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Icon(Icons.rule_folder_outlined, size: 52, color: cs.outline),
                            const SizedBox(height: 12),
                            const Text('No hay reglas que coincidan'),
                            const SizedBox(height: 8),
                            FilledButton.tonalIcon(
                              onPressed: () => _openEditor(),
                              icon: const Icon(Icons.add_rounded),
                              label: const Text('Crear primera regla'),
                            ),
                          ],
                        ),
                      )
                    : RefreshIndicator(
                        onRefresh: _load,
                        child: ListView.builder(
                          padding: const EdgeInsets.fromLTRB(16, 4, 16, 96),
                          itemCount: _rules.length,
                          itemBuilder: (_, idx) {
                            final rule = _rules[idx];
                            return Card(
                              elevation: 0,
                              margin: const EdgeInsets.only(bottom: 10),
                              shape: RoundedRectangleBorder(
                                borderRadius: BorderRadius.circular(16),
                                side: BorderSide(
                                  color: rule.isActive ? cs.outlineVariant : cs.outlineVariant.withValues(alpha: 0.4),
                                ),
                              ),
                              child: InkWell(
                                borderRadius: BorderRadius.circular(16),
                                onTap: () => _openEditor(rule),
                                child: Padding(
                                  padding: const EdgeInsets.fromLTRB(14, 12, 8, 12),
                                  child: Column(
                                    crossAxisAlignment: CrossAxisAlignment.start,
                                    children: [
                                      Row(
                                        children: [
                                          Expanded(
                                            child: Text(
                                              rule.name,
                                              style: TextStyle(
                                                fontWeight: FontWeight.w700,
                                                fontSize: 15,
                                                color: rule.isActive ? cs.onSurface : cs.outline,
                                              ),
                                            ),
                                          ),
                                          Switch(
                                            value: rule.isActive,
                                            onChanged: (v) async {
                                              if (rule.id != null) {
                                                await DatabaseService.instance.toggleRule(rule.id!, v);
                                                _load();
                                              }
                                            },
                                          ),
                                          PopupMenuButton<String>(
                                            onSelected: (action) async {
                                              if (action == 'edit') _openEditor(rule);
                                              if (action == 'dup') {
                                                await DatabaseService.instance.duplicateRule(rule);
                                                _load();
                                              }
                                              if (action == 'del') _deleteRule(rule);
                                            },
                                            itemBuilder: (_) => const [
                                              PopupMenuItem(value: 'edit', child: Text('Editar')),
                                              PopupMenuItem(value: 'dup', child: Text('Duplicar')),
                                              PopupMenuItem(value: 'del', child: Text('Eliminar')),
                                            ],
                                          ),
                                        ],
                                      ),
                                      Wrap(
                                        spacing: 6,
                                        runSpacing: 4,
                                        children: [
                                          _MiniBadge(text: matchTypeLabel(rule.matchType).toUpperCase(), color: cs.primary),
                                          _MiniBadge(text: 'P${rule.priority}', color: cs.secondary),
                                          if (rule.scheduleMode != 'always')
                                            _MiniBadge(
                                              text: rule.scheduleMode == 'business_hours' ? 'En horario' : 'Fuera horario',
                                              color: Colors.indigo,
                                            ),
                                          if (rule.requiredState != null && rule.requiredState!.isNotEmpty)
                                            _MiniBadge(text: 'Estado: ${rule.requiredState}', color: Colors.teal),
                                          if (rule.nextState != null && rule.nextState!.isNotEmpty)
                                            _MiniBadge(
                                              text: rule.nextState == RuleItem.clearStateToken
                                                  ? '→ limpiar estado'
                                                  : '→ ${rule.nextState}',
                                              color: Colors.deepPurple,
                                            ),
                                          if (rule.pauseChatSec > 0)
                                            _MiniBadge(text: 'Pausa ${rule.pauseChatSec ~/ 60}m', color: Colors.orange.shade800),
                                          if (!rule.stopProcessing)
                                            _MiniBadge(text: 'Encadena', color: Colors.blueGrey),
                                          if (rule.hitCount > 0)
                                            _MiniBadge(text: '${rule.hitCount} usos', color: Colors.green.shade700),
                                        ],
                                      ),
                                      const SizedBox(height: 8),
                                      if (rule.matchType != 'fallback')
                                        Text(
                                          'Patrón: ${rule.pattern.replaceAll('\n', ' | ')}',
                                          maxLines: 1,
                                          overflow: TextOverflow.ellipsis,
                                          style: TextStyle(fontSize: 12, color: cs.onSurfaceVariant),
                                        ),
                                      Text(
                                        rule.responseText.replaceAll('\n', ' ').replaceAll('<<<SPLIT>>>', ' • '),
                                        maxLines: 2,
                                        overflow: TextOverflow.ellipsis,
                                        style: TextStyle(fontSize: 13, color: cs.onSurface.withValues(alpha: 0.85)),
                                      ),
                                    ],
                                  ),
                                ),
                              ),
                            );
                          },
                        ),
                      ),
          ),
        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => _openEditor(),
        icon: const Icon(Icons.add_rounded),
        label: const Text('Nueva regla'),
      ),
    );
  }
}

class _MiniBadge extends StatelessWidget {
  final String text;
  final Color color;

  const _MiniBadge({required this.text, required this.color});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(6),
      ),
      child: Text(
        text,
        style: TextStyle(fontSize: 10, fontWeight: FontWeight.w700, color: color),
      ),
    );
  }
}
