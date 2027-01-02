import 'dart:math' as math;

import 'package:material_ui/material_ui.dart';

import '../models/sales_models.dart';
import '../services/api_client.dart';
import '../services/database_service.dart';
import '../services/sync_service.dart';
import '../theme/marca_expoinco.dart';
import '../widgets/aviso_sin_conexion.dart';
import 'operacion_detalle_screen.dart';
import 'sales_screen.dart';

/// Plano interactivo del ejecutivo (RF-19, RF-20, docs/03 §3).
///
/// **Misma arena y mismos colores que la página oficial**: fondo oscuro elíptico con
/// escenario y accesos, y los 52 stands en sus coordenadas exactas del sitio público
/// (`InteractivePlano.tsx`, lienzo de 700×640). La app muestra los cinco estados con
/// la estética web y solo permite seleccionar stands disponibles (sin máximo).

/// Coordenadas del plano oficial, idénticas a `STAND_COORDS` del sitio público.
const Map<int, Offset> _coordenadasStands = {
  1: Offset(434, 292), 2: Offset(434, 264), 3: Offset(434, 236), 4: Offset(343, 168),
  5: Offset(304, 168), 6: Offset(212, 236), 7: Offset(212, 264), 8: Offset(212, 292),
  9: Offset(212, 372), 10: Offset(212, 400), 11: Offset(212, 428), 12: Offset(304, 496),
  13: Offset(343, 496), 14: Offset(434, 428), 15: Offset(434, 400), 16: Offset(434, 372),
  17: Offset(382, 456), 18: Offset(382, 428), 19: Offset(382, 400), 20: Offset(382, 372),
  21: Offset(382, 344), 22: Offset(382, 292), 23: Offset(382, 264), 24: Offset(382, 236),
  25: Offset(382, 208), 26: Offset(343, 456), 27: Offset(343, 428), 28: Offset(343, 400),
  29: Offset(343, 372), 30: Offset(343, 344), 31: Offset(343, 292), 32: Offset(343, 264),
  33: Offset(343, 236), 34: Offset(343, 208), 35: Offset(304, 456), 36: Offset(304, 428),
  37: Offset(304, 400), 38: Offset(304, 372), 39: Offset(304, 344), 40: Offset(304, 292),
  41: Offset(304, 264), 42: Offset(304, 236), 43: Offset(304, 208), 44: Offset(265, 456),
  45: Offset(265, 428), 46: Offset(265, 400), 47: Offset(265, 372), 48: Offset(265, 344),
  49: Offset(265, 292), 50: Offset(265, 264), 51: Offset(265, 236), 52: Offset(265, 208),
};

const Size _lienzoOficial = Size(700, 640);

class FloorPlanScreen extends StatefulWidget {
  const FloorPlanScreen({super.key});

  @override
  State<FloorPlanScreen> createState() => _FloorPlanScreenState();
}

class _FloorPlanScreenState extends State<FloorPlanScreen> {
  bool _loading = true;
  String? _error;
  List<StandDetalle> _stands = const [];
  List<PaqueteDetalle> _paquetes = const [];
  String _estadoFilter = 'todos';
  final Set<String> _selectedIds = {};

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
          api.listarStands(token),
          api.listarPaquetes(token),
        ]),
      );
      final stands = results[0] as List<StandDetalle>;
      final paquetes = results[1] as List<PaqueteDetalle>;
      // Copia local para consultarlo sin conexión (docs/04).
      await DatabaseService.instance.guardarStandsDetalle(stands);
      if (!mounted) return;
      setState(() {
        _stands = stands;
        _paquetes = paquetes;
        _selectedIds.removeWhere(
          (id) => !_stands.any((s) => s.id == id && s.isDisponible),
        );
      });
    } on ApiException catch (e) {
      // Sin conexión: se muestra la última copia guardada, en solo lectura (RNF-06).
      final locales = await DatabaseService.instance.getStandsDetalle();
      if (!mounted) return;
      setState(() {
        if (locales.isNotEmpty) {
          _stands = locales;
          _paquetes = const [];
          _selectedIds.clear();
          _error = null;
        } else {
          _error = e.mensaje;
        }
      });
    } catch (_) {
      final locales = await DatabaseService.instance.getStandsDetalle();
      if (!mounted) return;
      setState(() {
        if (locales.isNotEmpty) {
          _stands = locales;
          _paquetes = const [];
          _error = null;
        } else {
          _error = 'No se pudo cargar el plano.';
        }
      });
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _iniciarVentaConSeleccion() async {
    if (SyncService.instance.sinConexion) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Sin conexión: no se inician ventas sin internet (RNF-06).'),
        ),
      );
      return;
    }
    final selected = _stands.where((s) => _selectedIds.contains(s.id)).toList();
    if (selected.isEmpty) return;
    final creada = await showIniciarNegociacionSheet(
      context,
      selectedStands: selected,
      paquetes: _paquetes,
    );
    if (creada != null && mounted) {
      setState(() => _selectedIds.clear());
      await _load();
      await SyncService.instance.syncNow();
      // Flujo completo: la ficha permite registrar el pago con comprobante,
      // generar y compartir el contrato, extender o cancelar (docs/05 §2).
      if (mounted) await OperacionDetalleScreen.abrir(context, creada);
    }
  }

  void _toggleStand(StandDetalle stand) {
    // RNF-06: sin internet no se afirma disponibilidad ni se inician ventas.
    if (!stand.isDisponible || SyncService.instance.sinConexion) return;
    setState(() {
      if (_selectedIds.contains(stand.id)) {
        _selectedIds.remove(stand.id);
      } else {
        _selectedIds.add(stand.id);
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final porNumero = <int, StandDetalle>{};
    final sinCoordenada = <StandDetalle>[];
    for (final stand in _stands) {
      final n = stand.numeroEnPlano;
      if (n != null && _coordenadasStands.containsKey(n)) {
        porNumero[n] = stand;
      } else {
        sinCoordenada.add(stand);
      }
    }

    final atenuado = _estadoFilter == 'todos'
        ? const <String>{}
        : _stands.where((s) => s.estado != _estadoFilter).map((s) => s.id).toSet();

    return Scaffold(
      body: RefreshIndicator(
        onRefresh: _load,
        child: _loading
            ? const Center(child: CircularProgressIndicator())
            : _error != null
                ? ListView(
                    padding: const EdgeInsets.all(24),
                    children: [
                      Card(
                        color: cs.errorContainer,
                        child: Padding(
                          padding: const EdgeInsets.all(16),
                          child: Column(
                            children: [
                              Text(_error!, style: TextStyle(color: cs.onErrorContainer)),
                              const SizedBox(height: 8),
                              FilledButton(onPressed: _load, child: const Text('Reintentar')),
                            ],
                          ),
                        ),
                      ),
                    ],
                  )
                : ListView(
                    padding: const EdgeInsets.fromLTRB(16, 12, 16, 96),
                    children: [
                      const AvisoSinConexion(detalle: 'el plano'),
                      _filtros(),
                      const SizedBox(height: 12),
                      _leyenda(cs),
                      const SizedBox(height: 12),
                      _ArenaPlano(
                        porNumero: porNumero,
                        selectedIds: _selectedIds,
                        atenuado: atenuado,
                        onTapStand: _toggleStand,
                      ),
                      if (sinCoordenada.isNotEmpty) ...[
                        const SizedBox(height: 14),
                        Text(
                          'Otros stands (${sinCoordenada.length})',
                          style: Theme.of(context)
                              .textTheme
                              .titleSmall
                              ?.copyWith(fontWeight: FontWeight.w700),
                        ),
                        const SizedBox(height: 8),
                        Wrap(
                          spacing: 8,
                          runSpacing: 8,
                          children: [
                            for (final stand in sinCoordenada)
                              _StandTile(
                                stand: stand,
                                selected: _selectedIds.contains(stand.id),
                                atenuado: atenuado.contains(stand.id),
                                onTap: stand.isDisponible ? () => _toggleStand(stand) : null,
                              ),
                          ],
                        ),
                      ],
                    ],
                  ),
      ),
      floatingActionButton: _selectedIds.isEmpty
          ? null
          : FloatingActionButton.extended(
              onPressed: _iniciarVentaConSeleccion,
              icon: const Icon(Icons.handshake_rounded),
              label: Text('Negociar (${_selectedIds.length})'),
            ),
    );
  }

  Widget _filtros() {
    const items = [
      ('todos', 'Todos'),
      ('disponible', 'Disponible'),
      ('bloqueado', 'Bloqueado'),
      ('en_negociacion', 'Negociación'),
      ('reservado', 'Reservado'),
      ('vendido', 'Vendido'),
    ];
    return SingleChildScrollView(
      scrollDirection: Axis.horizontal,
      child: Row(
        children: [
          for (final item in items)
            Padding(
              padding: const EdgeInsets.only(right: 8),
              child: ChoiceChip(
                label: Text(item.$2),
                selected: _estadoFilter == item.$1,
                onSelected: (_) => setState(() => _estadoFilter = item.$1),
              ),
            ),
        ],
      ),
    );
  }

  Widget _leyenda(ColorScheme cs) {
    const estados = ['disponible', 'bloqueado', 'en_negociacion', 'reservado', 'vendido'];
    return Wrap(
      spacing: 14,
      runSpacing: 6,
      children: [
        for (final estado in estados)
          Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Container(
                width: 14,
                height: 11,
                decoration: BoxDecoration(
                  color: MarcaExpoinco.estadoFill(estado),
                  border: Border.all(color: MarcaExpoinco.estadoBorde(estado), width: 1.4),
                  borderRadius: BorderRadius.circular(3),
                ),
              ),
              const SizedBox(width: 5),
              Text(
                MarcaExpoinco.etiquetaEstado(estado),
                style: TextStyle(fontSize: 12, color: cs.onSurfaceVariant),
              ),
            ],
          ),
      ],
    );
  }
}

/// La arena del plano oficial: mismas elipses, escenario, accesos y coordenadas que
/// `InteractivePlano.tsx` del sitio público.
class _ArenaPlano extends StatelessWidget {
  const _ArenaPlano({
    required this.porNumero,
    required this.selectedIds,
    required this.atenuado,
    required this.onTapStand,
  });

  final Map<int, StandDetalle> porNumero;
  final Set<String> selectedIds;
  final Set<String> atenuado;
  final void Function(StandDetalle) onTapStand;

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        color: MarcaExpoinco.arenaFondo,
        border: Border.all(color: MarcaExpoinco.arenaBorde),
        borderRadius: BorderRadius.circular(6),
      ),
      padding: const EdgeInsets.all(6),
      child: AspectRatio(
        aspectRatio: _lienzoOficial.width / _lienzoOficial.height,
        child: LayoutBuilder(
          builder: (context, constraints) {
            final escala = constraints.maxWidth / _lienzoOficial.width;
            return Stack(
              children: [
                Positioned.fill(
                  child: CustomPaint(painter: _ArenaPainter()),
                ),
                for (final entry in porNumero.entries)
                  if (_coordenadasStands[entry.key] != null)
                    Positioned(
                      left: _coordenadasStands[entry.key]!.dx * escala,
                      top: _coordenadasStands[entry.key]!.dy * escala,
                      width: 34 * escala,
                      height: 24 * escala,
                      child: _StandCaja(
                        numero: entry.key,
                        stand: entry.value,
                        selected: selectedIds.contains(entry.value.id),
                        atenuado: atenuado.contains(entry.value.id),
                        escala: escala,
                        onTap: entry.value.isDisponible ? () => onTapStand(entry.value) : null,
                      ),
                    ),
              ],
            );
          },
        ),
      ),
    );
  }
}

/// Dibuja la arena igual que el SVG del sitio público.
class _ArenaPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final sx = size.width / _lienzoOficial.width;
    final sy = size.height / _lienzoOficial.height;
    canvas.save();
    canvas.scale(sx, sy);

    final cx = _lienzoOficial.width / 2;

    void elipse(double rx, double ry, Color fill, Color borde, double grosor) {
      final rect = Rect.fromCenter(center: Offset(cx, 320), width: rx * 2, height: ry * 2);
      canvas.drawOval(rect, Paint()..color = fill);
      canvas.drawOval(
        rect,
        Paint()
          ..color = borde
          ..style = PaintingStyle.stroke
          ..strokeWidth = grosor,
      );
    }

    // Elipses concéntricas ( InteractivePlano.tsx )
    elipse(245, 230, MarcaExpoinco.arenaElipse1, MarcaExpoinco.arenaElipse1Borde, 1);
    elipse(230, 215, MarcaExpoinco.arenaElipse2, MarcaExpoinco.arenaElipse2Borde, 1);
    elipse(210, 195, MarcaExpoinco.arenaElipse3, MarcaExpoinco.arenaLinea, 2.5);

    // Elipse interior punteada
    final rectInterno = Rect.fromCenter(center: Offset(cx, 320), width: 404, height: 374);
    _dibujarElipsePunteada(canvas, rectInterno, MarcaExpoinco.arenaLinea.withValues(alpha: 0.25));

    // Escenario / zona preferencial
    final escenario = RRect.fromRectAndRadius(
      const Rect.fromLTWH(256, 200, 168, 288),
      const Radius.circular(5),
    );
    canvas.drawRRect(escenario, Paint()..color = Colors.black.withValues(alpha: 0.12));
    _dibujarRectPunteado(canvas, escenario, MarcaExpoinco.arenaLinea, 1.5);

    // Pasillo central
    final pasillo = RRect.fromRectAndRadius(
      const Rect.fromLTWH(258, 320, 164, 20),
      const Radius.circular(2),
    );
    canvas.drawRRect(pasillo, Paint()..color = Colors.black.withValues(alpha: 0.22));

    // Textos de la arena
    void texto(String s, Offset centro, double tamano, Color color, {double letra = 1.5}) {
      final tp = TextPainter(
        text: TextSpan(
          text: s,
          style: TextStyle(
            color: color,
            fontSize: tamano,
            fontFamily: 'monospace',
            fontWeight: FontWeight.w700,
            letterSpacing: letra,
          ),
        ),
        textDirection: TextDirection.ltr,
        textAlign: TextAlign.center,
      )..layout();
      tp.paint(canvas, Offset(centro.dx - tp.width / 2, centro.dy - tp.height / 2));
    }

    texto('ESCENARIO / ZONA PREFERENCIAL', Offset(cx, 114), 9, const Color(0xFFC9C4B6));
    texto('▲ ACCESO NORTE ▲', Offset(cx, 156), 9.5, Colors.white, letra: 1.5);
    texto('PASILLO', Offset(cx, 330), 8, Colors.white.withValues(alpha: 0.85), letra: 2);
    texto('▼ ACCESO PRINCIPAL SUR ▼', Offset(cx, 558), 9, MarcaExpoinco.hueso);

    canvas.restore();
  }

  void _dibujarElipsePunteada(Canvas canvas, Rect rect, Color color) {
    final paint = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1;
    const segmentos = 72;
    for (var i = 0; i < segmentos; i += 2) {
      final a0 = (i / segmentos) * 2 * math.pi;
      final a1 = ((i + 1) / segmentos) * 2 * math.pi;
      canvas.drawArc(rect, a0, a1 - a0, false, paint);
    }
  }

  void _dibujarRectPunteado(Canvas canvas, RRect rrect, Color color, double grosor) {
    final paint = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = grosor;
    final path = Path()..addRRect(rrect);
    // Puntes simple: se alterna visibilidad con dashPathEffect manual.
    for (final metric in path.computeMetrics()) {
      var distancia = 0.0;
      while (distancia < metric.length) {
        final siguiente = math.min(distancia + 6, metric.length);
        canvas.drawPath(metric.extractPath(distancia, siguiente), paint);
        distancia += 10;
      }
    }
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

/// Un stand de la arena, con el mismo aspecto que el sitio público.
class _StandCaja extends StatelessWidget {
  const _StandCaja({
    required this.numero,
    required this.stand,
    required this.selected,
    required this.atenuado,
    required this.escala,
    this.onTap,
  });

  final int numero;
  final StandDetalle stand;
  final bool selected;
  final bool atenuado;
  final double escala;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final estado = stand.habilitado ? stand.estado : 'inhabilitado';
    final borde = selected ? MarcaExpoinco.yellow : MarcaExpoinco.estadoBorde(estado);
    final fill = MarcaExpoinco.estadoFill(estado);
    final texto = MarcaExpoinco.estadoTexto(estado);
    return Opacity(
      opacity: atenuado ? 0.25 : 1,
      child: Tooltip(
        message: '${stand.codigo} · Sector ${stand.sector} · '
            '${MarcaExpoinco.etiquetaEstado(estado)} · ${stand.precioBase} USD',
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(3),
          child: Container(
            decoration: BoxDecoration(
              color: fill,
              border: Border.all(color: borde, width: selected ? 2.2 : 1.4),
              borderRadius: BorderRadius.circular(3),
              boxShadow: selected
                  ? [BoxShadow(color: MarcaExpoinco.yellow.withValues(alpha: 0.45), blurRadius: 6)]
                  : null,
            ),
            alignment: Alignment.center,
            child: Text(
              '$numero',
              style: TextStyle(
                color: texto,
                fontSize: math.max(7, 10 * escala),
                fontFamily: 'monospace',
                fontWeight: FontWeight.w700,
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// Ficha de stand para los que no están en las coordenadas oficiales (altas nuevas).
class _StandTile extends StatelessWidget {
  const _StandTile({
    required this.stand,
    required this.selected,
    required this.atenuado,
    this.onTap,
  });

  final StandDetalle stand;
  final bool selected;
  final bool atenuado;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final estado = stand.habilitado ? stand.estado : 'inhabilitado';
    return Opacity(
      opacity: atenuado ? 0.3 : 1,
      child: Tooltip(
        message: '${stand.codigo} · Sector ${stand.sector} · '
            '${MarcaExpoinco.etiquetaEstado(estado)} · ${stand.precioBase} USD',
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(6),
          child: Container(
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
            decoration: BoxDecoration(
              color: MarcaExpoinco.estadoFill(estado),
              border: Border.all(
                color: selected ? MarcaExpoinco.yellow : MarcaExpoinco.estadoBorde(estado),
                width: selected ? 2 : 1.2,
              ),
              borderRadius: BorderRadius.circular(6),
            ),
            child: Text(
              stand.codigo,
              style: TextStyle(
                color: MarcaExpoinco.estadoTexto(estado),
                fontFamily: 'monospace',
                fontWeight: FontWeight.w700,
                fontSize: 12,
              ),
            ),
          ),
        ),
      ),
    );
  }
}
