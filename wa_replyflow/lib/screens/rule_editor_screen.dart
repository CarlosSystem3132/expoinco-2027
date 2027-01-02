import 'package:material_ui/material_ui.dart';

import '../models/bot_models.dart';
import '../services/database_service.dart';

class RuleEditorScreen extends StatefulWidget {
  final RuleItem? existingRule;

  /// Patrón prellenado al crear una respuesta desde un mensaje recibido (Logs).
  final String? patronInicial;

  /// Nombre sugerido para la regla nueva creada desde Logs.
  final String? nombreSugerido;

  const RuleEditorScreen({super.key, this.existingRule, this.patronInicial, this.nombreSugerido});

  @override
  State<RuleEditorScreen> createState() => _RuleEditorScreenState();
}

class _RuleEditorScreenState extends State<RuleEditorScreen> {
  final _formKey = GlobalKey<FormState>();

  late final TextEditingController _nameCtrl;
  late final TextEditingController _categoryCtrl;
  late final TextEditingController _patternCtrl;
  late final TextEditingController _responseCtrl;
  late final TextEditingController _priorityCtrl;
  late final TextEditingController _requiredStateCtrl;
  late final TextEditingController _nextStateCtrl;
  late final TextEditingController _stateTtlCtrl;
  late final TextEditingController _cooldownCtrl;
  late final TextEditingController _pauseMinCtrl;
  late final TextEditingController _delayMinCtrl;
  late final TextEditingController _delayMaxCtrl;

  String _matchType = 'fuzzy';
  double _fuzzyThreshold = 0.72;
  bool _caseSensitive = false;
  bool _ignoreAccents = true;
  String _scope = 'all';
  String _targetApp = 'all';
  String _scheduleMode = 'always';
  bool _notifyHuman = false;
  bool _stopProcessing = true;
  bool _isActive = true;
  bool _saving = false;

  @override
  void initState() {
    super.initState();
    final r = widget.existingRule;
    _nameCtrl = TextEditingController(text: r?.name ?? widget.nombreSugerido ?? '');
    _categoryCtrl = TextEditingController(text: r?.category ?? 'FAQs');
    _patternCtrl = TextEditingController(text: r?.pattern ?? widget.patronInicial ?? '');
    _responseCtrl = TextEditingController(text: r?.responseText ?? '');
    _priorityCtrl = TextEditingController(text: '${r?.priority ?? 80}');
    _requiredStateCtrl = TextEditingController(text: r?.requiredState ?? '');
    _nextStateCtrl = TextEditingController(text: r?.nextState ?? '');
    _stateTtlCtrl = TextEditingController(text: '${(r?.stateTtlSec ?? 900) ~/ 60}');
    _cooldownCtrl = TextEditingController(text: '${r?.cooldownSec ?? 0}');
    _pauseMinCtrl = TextEditingController(text: '${(r?.pauseChatSec ?? 0) ~/ 60}');
    _delayMinCtrl = TextEditingController(text: r?.delayMinMs?.toString() ?? '');
    _delayMaxCtrl = TextEditingController(text: r?.delayMaxMs?.toString() ?? '');

    if (r == null && widget.patronInicial != null && widget.patronInicial!.trim().isNotEmpty) {
      // Un mensaje recibido se convierte en regla por coincidencia de contenido.
      _matchType = 'contains_any';
    }
    if (r != null) {
      _matchType = r.matchType;
      _fuzzyThreshold = r.fuzzyThreshold.clamp(0.45, 0.99);
      _caseSensitive = r.caseSensitive;
      _ignoreAccents = r.ignoreAccents;
      _scope = r.scope;
      _targetApp = r.targetApp;
      _scheduleMode = r.scheduleMode;
      _notifyHuman = r.notifyHuman;
      _stopProcessing = r.stopProcessing;
      _isActive = r.isActive;
    }
  }

  @override
  void dispose() {
    _nameCtrl.dispose();
    _categoryCtrl.dispose();
    _patternCtrl.dispose();
    _responseCtrl.dispose();
    _priorityCtrl.dispose();
    _requiredStateCtrl.dispose();
    _nextStateCtrl.dispose();
    _stateTtlCtrl.dispose();
    _cooldownCtrl.dispose();
    _pauseMinCtrl.dispose();
    _delayMinCtrl.dispose();
    _delayMaxCtrl.dispose();
    super.dispose();
  }

  void _insertToken(String token) {
    final text = _responseCtrl.text;
    final sel = _responseCtrl.selection;
    final start = sel.isValid ? sel.start : text.length;
    final end = sel.isValid ? sel.end : text.length;
    final nextText = text.replaceRange(start, end, token);
    _responseCtrl.value = TextEditingValue(
      text: nextText,
      selection: TextSelection.collapsed(offset: start + token.length),
    );
  }

  Future<void> _save() async {
    if (!_formKey.currentState!.validate()) return;
    if (_matchType == 'regex') {
      try {
        RegExp(_patternCtrl.text.trim(), caseSensitive: _caseSensitive);
      } catch (e) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Regex inválida: $e')),
        );
        return;
      }
    }

    setState(() => _saving = true);
    final now = DateTime.now().millisecondsSinceEpoch;
    final rule = RuleItem(
      id: widget.existingRule?.id,
      name: _nameCtrl.text.trim(),
      category: _categoryCtrl.text.trim().isEmpty ? 'General' : _categoryCtrl.text.trim(),
      pattern: _matchType == 'fallback' ? '' : _patternCtrl.text.trim(),
      matchType: _matchType,
      fuzzyThreshold: _fuzzyThreshold,
      responseText: _responseCtrl.text.trim(),
      priority: int.tryParse(_priorityCtrl.text.trim()) ?? 10,
      caseSensitive: _caseSensitive,
      ignoreAccents: _ignoreAccents,
      scope: _scope,
      targetApp: _targetApp,
      scheduleMode: _scheduleMode,
      requiredState: _requiredStateCtrl.text.trim().isEmpty ? null : _requiredStateCtrl.text.trim(),
      nextState: _nextStateCtrl.text.trim().isEmpty ? null : _nextStateCtrl.text.trim(),
      stateTtlSec: (int.tryParse(_stateTtlCtrl.text.trim()) ?? 15) * 60,
      cooldownSec: int.tryParse(_cooldownCtrl.text.trim()) ?? 0,
      delayMinMs: int.tryParse(_delayMinCtrl.text.trim()),
      delayMaxMs: int.tryParse(_delayMaxCtrl.text.trim()),
      pauseChatSec: (int.tryParse(_pauseMinCtrl.text.trim()) ?? 0) * 60,
      notifyHuman: _notifyHuman,
      stopProcessing: _stopProcessing,
      isActive: _isActive,
      hitCount: widget.existingRule?.hitCount ?? 0,
      createdAt: widget.existingRule?.createdAt ?? now,
      updatedAt: now,
    );

    await DatabaseService.instance.saveRule(rule);
    if (!mounted) return;
    Navigator.of(context).pop(true);
  }

  String _matchHelper(String type) => switch (type) {
        'exact' => 'Coincide solo si todo el mensaje es igual a alguna frase (separa con | o salto de línea).',
        'contains_any' => 'Se dispara si contiene CUALQUIERA de las palabras/frases separadas por | o línea.',
        'contains_all' => 'Se dispara solo si el mensaje contiene TODAS las palabras separadas por | o línea.',
        'starts_with' => 'Ideal para comandos como /precio o #info.',
        'regex' => 'Expresión regular completa. Puedes usar grupos (\$1, \$2) en la respuesta.',
        'fuzzy' => 'Tolera errores de ortografía (ej. "preiso" → "precio") sin usar IA.',
        'fallback' => 'Respuesta por defecto si ninguna otra regla coincide.',
        _ => '',
      };

  @override
  Widget build(BuildContext context) {
    final isEditing = widget.existingRule != null;
    final cs = Theme.of(context).colorScheme;

    return Scaffold(
      appBar: AppBar(
        title: Text(isEditing ? 'Editar regla' : 'Nueva regla'),
        actions: [
          FilledButton.icon(
            onPressed: _saving ? null : _save,
            icon: const Icon(Icons.save_rounded, size: 18),
            label: const Text('Guardar'),
          ),
          const SizedBox(width: 12),
        ],
      ),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 40),
          children: [
            SwitchListTile(
              title: const Text('Regla activa'),
              value: _isActive,
              onChanged: (v) => setState(() => _isActive = v),
              contentPadding: EdgeInsets.zero,
            ),
            TextFormField(
              controller: _nameCtrl,
              decoration: const InputDecoration(
                labelText: 'Nombre de la regla *',
                hintText: 'Ej. FAQ Precios',
                border: OutlineInputBorder(),
              ),
              validator: (v) => (v == null || v.trim().isEmpty) ? 'Ingresa un nombre' : null,
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                Expanded(
                  flex: 2,
                  child: TextFormField(
                    controller: _categoryCtrl,
                    decoration: const InputDecoration(
                      labelText: 'Categoría',
                      hintText: 'FAQs, Menú, Pedidos...',
                      border: OutlineInputBorder(),
                    ),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: TextFormField(
                    controller: _priorityCtrl,
                    keyboardType: TextInputType.number,
                    decoration: const InputDecoration(
                      labelText: 'Prioridad',
                      hintText: '80',
                      border: OutlineInputBorder(),
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 16),

            // Matching
            DropdownButtonFormField<String>(
              initialValue: _matchType,
              decoration: const InputDecoration(
                labelText: 'Tipo de coincidencia',
                border: OutlineInputBorder(),
              ),
              items: const [
                DropdownMenuItem(value: 'fuzzy', child: Text('Fuzzy (tolera typos)')),
                DropdownMenuItem(value: 'contains_any', child: Text('Contiene alguna palabra/frase')),
                DropdownMenuItem(value: 'contains_all', child: Text('Contiene todas las palabras')),
                DropdownMenuItem(value: 'exact', child: Text('Coincidencia exacta')),
                DropdownMenuItem(value: 'starts_with', child: Text('Empieza con')),
                DropdownMenuItem(value: 'regex', child: Text('Expresión regular (Regex)')),
                DropdownMenuItem(value: 'fallback', child: Text('Fallback (si nada coincide)')),
              ],
              onChanged: (v) {
                if (v != null) setState(() => _matchType = v);
              },
            ),
            Padding(
              padding: const EdgeInsets.only(top: 6, left: 4),
              child: Text(
                _matchHelper(_matchType),
                style: TextStyle(fontSize: 12, color: cs.onSurfaceVariant),
              ),
            ),
            if (_matchType != 'fallback') ...[
              const SizedBox(height: 12),
              TextFormField(
                controller: _patternCtrl,
                minLines: 2,
                maxLines: 5,
                decoration: InputDecoration(
                  labelText: _matchType == 'regex' ? 'Expresión regular *' : 'Palabras clave / frases *',
                  hintText: _matchType == 'regex' ? r'pedido\s+#?(\d{3,8})' : 'precio|costo|cuanto vale',
                  border: const OutlineInputBorder(),
                ),
                validator: (v) =>
                    (_matchType != 'fallback' && (v == null || v.trim().isEmpty)) ? 'Ingresa un patrón' : null,
              ),
            ],
            if (_matchType == 'fuzzy') ...[
              const SizedBox(height: 10),
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  const Text('Umbral de similitud Fuzzy', style: TextStyle(fontWeight: FontWeight.w600)),
                  Text('${(_fuzzyThreshold * 100).round()}%'),
                ],
              ),
              Slider(
                value: _fuzzyThreshold,
                min: 0.45,
                max: 0.99,
                divisions: 54,
                label: '${(_fuzzyThreshold * 100).round()}%',
                onChanged: (v) => setState(() => _fuzzyThreshold = v),
              ),
            ],
            const SizedBox(height: 12),

            // Response
            TextFormField(
              controller: _responseCtrl,
              minLines: 4,
              maxLines: 10,
              decoration: const InputDecoration(
                labelText: 'Respuesta (texto plano) *',
                hintText: 'Hola {first_name}, nuestro horario es...',
                border: OutlineInputBorder(),
                alignLabelWithHint: true,
              ),
              validator: (v) => (v == null || v.trim().isEmpty) ? 'Ingresa una respuesta' : null,
            ),
            const SizedBox(height: 8),
            Wrap(
              spacing: 6,
              runSpacing: 6,
              children: [
                for (final token in [
                  '{first_name}',
                  '{name}',
                  '{chat}',
                  '{time}',
                  '{date}',
                  '{day}',
                  '{app}',
                  r'$1',
                  '\n---\n',
                  '<<<SPLIT>>>',
                ])
                  ActionChip(
                    visualDensity: VisualDensity.compact,
                    label: Text(
                      token == '\n---\n' ? '--- (variante)' : (token == '<<<SPLIT>>>' ? 'SPLIT (burbuja)' : token),
                      style: const TextStyle(fontSize: 11),
                    ),
                    onPressed: () => _insertToken(token),
                  ),
              ],
            ),
            const SizedBox(height: 16),

            // Scope, App & Schedule
            Row(
              children: [
                Expanded(
                  child: DropdownButtonFormField<String>(
                    initialValue: _targetApp,
                    decoration: const InputDecoration(labelText: 'App', border: OutlineInputBorder()),
                    items: const [
                      DropdownMenuItem(value: 'all', child: Text('Ambas')),
                      DropdownMenuItem(value: 'whatsapp', child: Text('WhatsApp')),
                      DropdownMenuItem(value: 'whatsapp_business', child: Text('WA Business')),
                    ],
                    onChanged: (v) => setState(() => _targetApp = v ?? 'all'),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: DropdownButtonFormField<String>(
                    initialValue: _scope,
                    decoration: const InputDecoration(labelText: 'Dónde responder', border: OutlineInputBorder()),
                    items: const [
                      DropdownMenuItem(value: 'all', child: Text('Todos')),
                      DropdownMenuItem(value: 'dm', child: Text('Solo 1:1')),
                      DropdownMenuItem(value: 'group', child: Text('Solo grupos')),
                    ],
                    onChanged: (v) => setState(() => _scope = v ?? 'all'),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            DropdownButtonFormField<String>(
              initialValue: _scheduleMode,
              decoration: const InputDecoration(labelText: 'Horario', border: OutlineInputBorder()),
              items: const [
                DropdownMenuItem(value: 'always', child: Text('Siempre activo')),
                DropdownMenuItem(value: 'business_hours', child: Text('Solo dentro de horario laboral')),
                DropdownMenuItem(value: 'after_hours', child: Text('Solo fuera de horario laboral')),
              ],
              onChanged: (v) => setState(() => _scheduleMode = v ?? 'always'),
            ),
            const SizedBox(height: 12),

            ExpansionTile(
              title: const Text('Menús con estado y flujos (avanzado)'),
              subtitle: const Text('Ej. responder "1" solo después de enviar el menú'),
              tilePadding: EdgeInsets.zero,
              children: [
                const SizedBox(height: 8),
                TextFormField(
                  controller: _requiredStateCtrl,
                  decoration: const InputDecoration(
                    labelText: 'Estado requerido (vacío = global)',
                    hintText: 'main_menu',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 10),
                TextFormField(
                  controller: _nextStateCtrl,
                  decoration: InputDecoration(
                    labelText: 'Siguiente estado',
                    hintText: 'main_menu o ${RuleItem.clearStateToken}',
                    border: const OutlineInputBorder(),
                    suffixIcon: TextButton(
                      onPressed: () => _nextStateCtrl.text = RuleItem.clearStateToken,
                      child: const Text('Limpiar'),
                    ),
                  ),
                ),
                const SizedBox(height: 10),
                TextFormField(
                  controller: _stateTtlCtrl,
                  keyboardType: TextInputType.number,
                  decoration: const InputDecoration(
                    labelText: 'Duración del estado (minutos)',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 8),
              ],
            ),

            ExpansionTile(
              title: const Text('Tiempos, cooldown, pausa humana y encadenado'),
              tilePadding: EdgeInsets.zero,
              children: [
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: TextFormField(
                        controller: _cooldownCtrl,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(
                          labelText: 'Cooldown regla (seg)',
                          border: OutlineInputBorder(),
                        ),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: TextFormField(
                        controller: _pauseMinCtrl,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(
                          labelText: 'Pausar chat (min)',
                          hintText: '0 = no pausar',
                          border: OutlineInputBorder(),
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 10),
                Row(
                  children: [
                    Expanded(
                      child: TextFormField(
                        controller: _delayMinCtrl,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(
                          labelText: 'Delay mín (ms, opc.)',
                          border: OutlineInputBorder(),
                        ),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: TextFormField(
                        controller: _delayMaxCtrl,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(
                          labelText: 'Delay máx (ms, opc.)',
                          border: OutlineInputBorder(),
                        ),
                      ),
                    ),
                  ],
                ),
                SwitchListTile(
                  title: const Text('Notificarme para atención humana'),
                  subtitle: const Text('Muestra alerta local con botón "Reanudar bot"'),
                  value: _notifyHuman,
                  onChanged: (v) => setState(() => _notifyHuman = v),
                ),
                SwitchListTile(
                  title: const Text('Detener evaluación si coincide'),
                  subtitle: const Text('Desactiva para encadenar con reglas de menor prioridad'),
                  value: _stopProcessing,
                  onChanged: (v) => setState(() => _stopProcessing = v),
                ),
                SwitchListTile(
                  title: const Text('Sensible a mayúsculas'),
                  value: _caseSensitive,
                  onChanged: (v) => setState(() => _caseSensitive = v),
                ),
                SwitchListTile(
                  title: const Text('Ignorar tildes/acentos'),
                  value: _ignoreAccents,
                  onChanged: (v) => setState(() => _ignoreAccents = v),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
