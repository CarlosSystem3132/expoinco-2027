import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:wa_replyflow/theme/marca_expoinco.dart';

/// La app del ejecutivo debe vestir LOS MISMOS colores de la página oficial
/// (`frontend/src/styles/global.css`). Esta prueba fija la paleta para que no se
/// desalinee en el futuro (petición del propietario, 2027-01-01).
void main() {
  test('paleta idéntica a la web (global.css)', () {
    expect(MarcaExpoinco.ink, const Color(0xFF0E1015)); // --ink
    expect(MarcaExpoinco.yellow, const Color(0xFFFAB800)); // --yellow
    expect(MarcaExpoinco.paper, const Color(0xFFFFFFFF)); // --paper
    expect(MarcaExpoinco.doradoMarca, const Color(0xFFF5B301)); // dorado del panel
  });

  test('arena y stands idénticos al plano del sitio público', () {
    expect(MarcaExpoinco.arenaFondo, const Color(0xFF0A0908));
    expect(MarcaExpoinco.arenaElipse1, const Color(0xFF14120F));
    expect(MarcaExpoinco.arenaElipse2, const Color(0xFF1E1B16));
    expect(MarcaExpoinco.arenaElipse3, const Color(0xFF181511));
    expect(MarcaExpoinco.arenaLinea, const Color(0xFFFBF8F2));
    expect(MarcaExpoinco.standFill, const Color(0xFF161922)); // .stand-box fill
    expect(MarcaExpoinco.standReservadoFill, const Color(0xFF222631));
    expect(MarcaExpoinco.standReservadoBorde, const Color(0xFF475063));
    expect(MarcaExpoinco.standVendidoFill, const Color(0xFF241F18));
    expect(MarcaExpoinco.standVendidoBorde, const Color(0xFF6B5A33));
  });

  test('el tema oscuro usa la tinta y el amarillo de la página', () {
    final tema = MarcaExpoinco.temaOscuro();
    expect(tema.scaffoldBackgroundColor, MarcaExpoinco.ink);
    expect(tema.colorScheme.primary, MarcaExpoinco.yellow);
    expect(tema.colorScheme.surface, MarcaExpoinco.ink);
    expect(tema.useMaterial3, isTrue);
  });

  test('los cinco estados del plano tienen etiqueta y colores de la marca', () {
    for (final estado in ['disponible', 'bloqueado', 'en_negociacion', 'reservado', 'vendido']) {
      expect(MarcaExpoinco.etiquetaEstado(estado), isNotEmpty);
      expect(MarcaExpoinco.estadoBorde(estado), isA<Color>());
      expect(MarcaExpoinco.estadoFill(estado), isA<Color>());
      expect(MarcaExpoinco.estadoTexto(estado), isA<Color>());
    }
    expect(MarcaExpoinco.etiquetaEstado('en_negociacion'), 'En negociación');
    expect(MarcaExpoinco.estadoBorde('disponible'), MarcaExpoinco.yellow);
  });
}
