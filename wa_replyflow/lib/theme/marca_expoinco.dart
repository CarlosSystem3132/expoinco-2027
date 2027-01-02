import 'package:material_ui/material_ui.dart';

/// Identidad visual EXPOINCO — **los mismos colores de la página oficial**.
///
/// Los valores salen tal cual de `frontend/src/styles/global.css` (sitio público) y
/// `docs/README.md`: tinta `--ink: #0e1015`, amarillo `--yellow: #fab800`, papel
/// `--paper: #fff` y la arena oscura del plano (`#0a0908`, `#14120f`, `#1e1b16`,
/// `#28241c`). El panel usa el dorado de documentos `#f5b301`, también incluido.
///
/// La app del ejecutivo viste esta marca en todas sus pantallas y su plano de stands
/// replica la arena del sitio público (mismas coordenadas, mismos colores por estado).
class MarcaExpoinco {
  MarcaExpoinco._();

  // ---- Paleta del sitio público (global.css) ----
  static const Color ink = Color(0xFF0E1015); // --ink: fondo principal
  static const Color yellow = Color(0xFFFAB800); // --yellow: acento y stands
  static const Color paper = Color(0xFFFFFFFF); // --paper
  static const Color hueso = Color(0xFFE8E4D8); // texto sobre la arena
  static const Color doradoMarca = Color(0xFFF5B301); // marca de documentos (panel)

  // ---- Arena del plano (InteractivePlano.tsx) ----
  static const Color arenaFondo = Color(0xFF0A0908);
  static const Color arenaBorde = Color(0xFF2E2B23);
  static const Color arenaElipse1 = Color(0xFF14120F);
  static const Color arenaElipse1Borde = Color(0xFF484133);
  static const Color arenaElipse2 = Color(0xFF1E1B16);
  static const Color arenaElipse2Borde = Color(0xFF544C3C);
  static const Color arenaElipse3 = Color(0xFF181511);
  static const Color arenaLinea = Color(0xFFFBF8F2);

  // ---- Stands (global.css / w4.css) ----
  static const Color standFill = Color(0xFF161922);
  static const Color standReservadoFill = Color(0xFF222631);
  static const Color standReservadoBorde = Color(0xFF475063);
  static const Color standVendidoFill = Color(0xFF241F18);
  static const Color standVendidoBorde = Color(0xFF6B5A33);
  static const Color standVendidoTexto = Color(0xFF8A7A55);

  // ---- Superficies de la app (coherentes con la web) ----
  static const Color superficie = Color(0xFF14120F);
  static const Color superficieAlta = Color(0xFF1E1B16);
  static const Color tarjeta = Color(0xFF161922);
  static const Color borde = Color(0xFF2E2B23);
  static const Color gris = Color(0xFF3A3A3A);
  static const Color textoTenue = Color(0xFF9A948A);
  static const Color error = Color(0xFFB3261E);
  static const Color exito = Color(0xFF1E7D32);
  static const Color aviso = Color(0xFF8A6D00);

  /// Colores por estado del stand, con la estética de la web (docs/03 §3: la app
  /// muestra los cinco estados; la web agrupa los tres intermedios en «Reservado»).
  static Color estadoBorde(String estado) => switch (estado) {
        'disponible' => yellow,
        'bloqueado' => aviso,
        'en_negociacion' => const Color(0xFFB26A00),
        'reservado' || 'reserva' => standReservadoBorde,
        'vendido' => standVendidoBorde,
        _ => gris,
      };

  static Color estadoFill(String estado) => switch (estado) {
        'disponible' => standFill,
        'bloqueado' || 'en_negociacion' || 'reservado' || 'reserva' => standReservadoFill,
        'vendido' => standVendidoFill,
        _ => const Color(0xFF101318),
      };

  static Color estadoTexto(String estado) => switch (estado) {
        'disponible' => yellow,
        'vendido' => standVendidoTexto,
        'bloqueado' => const Color(0xFFD8A93A),
        'en_negociacion' => const Color(0xFFDE8F3C),
        'reservado' || 'reserva' => const Color(0xFF9FB0C8),
        _ => textoTenue,
      };

  static String etiquetaEstado(String estado) => switch (estado) {
        'disponible' => 'Disponible',
        'bloqueado' => 'Bloqueado',
        'en_negociacion' => 'En negociación',
        'reservado' || 'reserva' => 'Reservado',
        'vendido' => 'Vendido',
        _ => estado,
      };

  // ---- Tema ----

  /// Tema oscuro EXPOINCO (el mismo estilo de la página oficial, que es oscura).
  static ThemeData temaOscuro() {
    const scheme = ColorScheme(
      brightness: Brightness.dark,
      primary: yellow,
      onPrimary: ink,
      primaryContainer: Color(0xFF3B2F00),
      onPrimaryContainer: yellow,
      secondary: yellow,
      onSecondary: ink,
      secondaryContainer: Color(0xFF2A2413),
      onSecondaryContainer: hueso,
      tertiary: doradoMarca,
      onTertiary: ink,
      error: Color(0xFFE5484D),
      onError: paper,
      errorContainer: Color(0xFF3A1512),
      onErrorContainer: Color(0xFFF2B8B5),
      surface: ink,
      onSurface: hueso,
      onSurfaceVariant: textoTenue,
      surfaceContainerLowest: Color(0xFF0A0C10),
      surfaceContainerLow: Color(0xFF12141B),
      surfaceContainer: Color(0xFF161922),
      surfaceContainerHigh: Color(0xFF1E212B),
      surfaceContainerHighest: Color(0xFF262A36),
      outline: Color(0xFF475063),
      outlineVariant: borde,
      shadow: Colors.black,
      scrim: Colors.black,
      inverseSurface: hueso,
      onInverseSurface: ink,
      inversePrimary: Color(0xFF8A6D00),
    );
    return _base(scheme);
  }

  /// Tema claro con la misma marca (para quien lo prefiera en ajustes del sistema).
  static ThemeData temaClaro() {
    const scheme = ColorScheme(
      brightness: Brightness.light,
      primary: Color(0xFF8A6D00),
      onPrimary: paper,
      primaryContainer: Color(0xFFFFEFC2),
      onPrimaryContainer: Color(0xFF2A2000),
      secondary: Color(0xFF3A3A3A),
      onSecondary: paper,
      secondaryContainer: Color(0xFFEFEAE0),
      onSecondaryContainer: Color(0xFF1C1C1C),
      tertiary: Color(0xFF8A6D00),
      onTertiary: paper,
      error: error,
      onError: paper,
      errorContainer: Color(0xFFF9DEDC),
      onErrorContainer: Color(0xFF410E0B),
      surface: Color(0xFFF6F5F2),
      onSurface: Color(0xFF1C1C1C),
      onSurfaceVariant: Color(0xFF6B6B6B),
      surfaceContainerLowest: paper,
      surfaceContainerLow: Color(0xFFF1EFEA),
      surfaceContainer: Color(0xFFECE8E1),
      surfaceContainerHigh: Color(0xFFE6E1D8),
      surfaceContainerHighest: Color(0xFFE0DAD0),
      outline: Color(0xFFB9B3A8),
      outlineVariant: Color(0xFFE4E4E4),
      shadow: Colors.black26,
      scrim: Colors.black45,
      inverseSurface: Color(0xFF3A3A3A),
      onInverseSurface: Color(0xFFF6F5F2),
      inversePrimary: yellow,
    );
    return _base(scheme);
  }

  static ThemeData _base(ColorScheme scheme) {
    final oscuro = scheme.brightness == Brightness.dark;
    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      scaffoldBackgroundColor: oscuro ? ink : const Color(0xFFF6F5F2),
      appBarTheme: AppBarTheme(
        backgroundColor: oscuro ? ink : paper,
        foregroundColor: oscuro ? hueso : const Color(0xFF1C1C1C),
        elevation: 0,
        centerTitle: false,
        titleTextStyle: TextStyle(
          color: oscuro ? paper : const Color(0xFF1C1C1C),
          fontWeight: FontWeight.w800,
          fontSize: 19,
          letterSpacing: 0.2,
        ),
        iconTheme: IconThemeData(color: oscuro ? yellow : const Color(0xFF3A3A3A)),
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: oscuro ? const Color(0xFF0A0C10) : paper,
        indicatorColor: oscuro ? const Color(0xFF3B2F00) : const Color(0xFFFFEFC2),
        labelTextStyle: WidgetStatePropertyAll(
          TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: oscuro ? hueso : const Color(0xFF1C1C1C)),
        ),
        iconTheme: WidgetStateProperty.resolveWith(
          (states) => IconThemeData(
            color: states.contains(WidgetState.selected)
                ? (oscuro ? yellow : const Color(0xFF8A6D00))
                : (oscuro ? textoTenue : const Color(0xFF6B6B6B)),
          ),
        ),
      ),
      navigationRailTheme: NavigationRailThemeData(
        backgroundColor: oscuro ? const Color(0xFF0A0C10) : paper,
        indicatorColor: oscuro ? const Color(0xFF3B2F00) : const Color(0xFFFFEFC2),
        selectedIconTheme: IconThemeData(color: oscuro ? yellow : const Color(0xFF8A6D00)),
        unselectedIconTheme: IconThemeData(color: oscuro ? textoTenue : const Color(0xFF6B6B6B)),
        selectedLabelTextStyle: TextStyle(color: oscuro ? yellow : const Color(0xFF8A6D00), fontWeight: FontWeight.w700, fontSize: 12),
        unselectedLabelTextStyle: TextStyle(color: oscuro ? textoTenue : const Color(0xFF6B6B6B), fontSize: 12),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: oscuro ? yellow : const Color(0xFF8A6D00),
          foregroundColor: oscuro ? ink : paper,
          textStyle: const TextStyle(fontWeight: FontWeight.w700),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
        ),
      ),
      floatingActionButtonTheme: FloatingActionButtonThemeData(
        backgroundColor: oscuro ? yellow : const Color(0xFF8A6D00),
        foregroundColor: oscuro ? ink : paper,
      ),
      chipTheme: ChipThemeData(
        side: BorderSide(color: oscuro ? borde : const Color(0xFFE4E4E4)),
        selectedColor: oscuro ? const Color(0xFF3B2F00) : const Color(0xFFFFEFC2),
        labelStyle: TextStyle(fontSize: 12.5, color: oscuro ? hueso : const Color(0xFF1C1C1C)),
      ),
      cardTheme: CardThemeData(
        color: oscuro ? tarjeta : paper,
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(14),
          side: BorderSide(color: oscuro ? borde : const Color(0xFFE4E4E4)),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: BorderSide(color: oscuro ? yellow : const Color(0xFF8A6D00), width: 1.6),
        ),
      ),
      dividerTheme: DividerThemeData(color: oscuro ? borde : const Color(0xFFE4E4E4)),
      progressIndicatorTheme: ProgressIndicatorThemeData(color: oscuro ? yellow : const Color(0xFF8A6D00)),
      snackBarTheme: SnackBarThemeData(
        backgroundColor: oscuro ? const Color(0xFF1E212B) : const Color(0xFF3A3A3A),
        contentTextStyle: const TextStyle(color: Color(0xFFF6F5F2)),
        behavior: SnackBarBehavior.floating,
      ),
      tabBarTheme: TabBarThemeData(
        labelColor: oscuro ? yellow : const Color(0xFF8A6D00),
        unselectedLabelColor: oscuro ? textoTenue : const Color(0xFF6B6B6B),
        indicatorColor: oscuro ? yellow : const Color(0xFF8A6D00),
      ),
      badgeTheme: BadgeThemeData(
        backgroundColor: yellow,
        textColor: ink,
      ),
    );
  }
}
