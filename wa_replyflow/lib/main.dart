import 'package:material_ui/material_ui.dart';

import 'screens/agente_screen.dart';
import 'screens/conocimiento_oficial_screen.dart';
import 'screens/dashboard_screen.dart';
import 'screens/floor_plan_screen.dart';
import 'screens/login_screen.dart';
import 'screens/logs_screen.dart';
import 'screens/mis_conocimientos_screen.dart';
import 'screens/notificaciones_screen.dart';
import 'screens/perfil_screen.dart';
import 'screens/portfolio_screen.dart';
import 'screens/reports_screen.dart';
import 'screens/rules_screen.dart';
import 'screens/sales_screen.dart';
import 'screens/settings_screen.dart';
import 'screens/simulator_screen.dart';
import 'services/agente_service.dart';
import 'services/chatbot_service.dart';
import 'services/database_service.dart';
import 'services/sync_service.dart';
import 'widgets/aviso_sin_conexion.dart';
import 'theme/marca_expoinco.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  // Escritorio Windows/Linux: SQLite vía FFI antes de abrir la base (A5, RF-24).
  await DatabaseService.inicializarFabrica();
  await SyncService.instance.init();
  await ChatbotService.instance.init();
  await AgenteService.instance.init();
  runApp(const ExpoincoApp());
}

class ExpoincoApp extends StatelessWidget {
  const ExpoincoApp({super.key});

  @override
  Widget build(BuildContext context) {
    // Identidad EXPOINCO: los mismos colores de la página oficial (ink #0e1015 y
    // amarillo #fab800, arena oscura del plano). Por defecto oscura, como la web.
    return MaterialApp(
      title: 'EXPOINCO Ejecutivo',
      debugShowCheckedModeBanner: false,
      themeMode: ThemeMode.dark,
      theme: MarcaExpoinco.temaClaro(),
      darkTheme: MarcaExpoinco.temaOscuro(),
      home: ListenableBuilder(
        listenable: SyncService.instance,
        builder: (context, _) {
          final sync = SyncService.instance;
          if (!sync.initialized) {
            return const Scaffold(
              body: Center(child: CircularProgressIndicator()),
            );
          }
          if (!sync.isAuthenticated) {
            return const LoginScreen();
          }
          if (sync.mustChangePassword) {
            return const ChangePasswordScreen();
          }
          return const HomeShell();
        },
      ),
    );
  }
}

class HomeShell extends StatefulWidget {
  const HomeShell({super.key});

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int _index = 0;

  void _pushScreen(String title, Widget body) {
    Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => Scaffold(
          appBar: AppBar(title: Text(title)),
          body: body,
        ),
      ),
    );
  }

  Widget _chatBotTab() {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 0),
          child: Wrap(
            spacing: 8,
            runSpacing: 6,
            children: [
              ActionChip(
                avatar: const Icon(Icons.rule_rounded, size: 16),
                label: const Text('Reglas'),
                onPressed: () => _pushScreen('Reglas y FAQs', const RulesScreen()),
              ),
              ActionChip(
                avatar: const Icon(Icons.science_rounded, size: 16),
                label: const Text('Simulador'),
                onPressed: () => _pushScreen('Simulador en vivo', const SimulatorScreen()),
              ),
              ActionChip(
                avatar: const Icon(Icons.history_rounded, size: 16),
                label: const Text('Logs'),
                onPressed: () => _pushScreen('Actividad', const LogsScreen()),
              ),
              ActionChip(
                avatar: const Icon(Icons.verified_rounded, size: 16),
                label: const Text('Conocimiento oficial'),
                onPressed: () =>
                    _pushScreen('Conocimiento oficial', const ConocimientoOficialScreen()),
              ),
              ActionChip(
                avatar: const Icon(Icons.lightbulb_rounded, size: 16),
                label: const Text('Mis conocimientos'),
                onPressed: () =>
                    _pushScreen('Mis conocimientos', const MisConocimientosScreen()),
              ),
            ],
          ),
        ),
        Expanded(
          child: DashboardScreen(
            onOpenRules: () => _pushScreen('Reglas y FAQs', const RulesScreen()),
            onOpenSimulator: () => _pushScreen('Simulador en vivo', const SimulatorScreen()),
            onOpenConocimiento: () =>
                _pushScreen('Conocimiento oficial', const ConocimientoOficialScreen()),
            onOpenMisConocimientos: () =>
                _pushScreen('Mis conocimientos', const MisConocimientosScreen()),
            onOpenLogsIgnorados: () => _pushScreen(
              'Mensajes sin respuesta',
              const LogsScreen(filtroInicial: 'ignored'),
            ),
          ),
        ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    // Menús completos (docs/03 §3). En pantallas anchas (escritorio Windows, A5)
    // se muestra un panel lateral con todos los menús; en móvil, barra inferior.
    final destinos = <({IconData icono, IconData iconoActivo, String etiqueta, Widget pantalla})>[
      (
        icono: Icons.business_outlined,
        iconoActivo: Icons.business_rounded,
        etiqueta: 'Empresas',
        pantalla: const PortfolioScreen(),
      ),
      (
        icono: Icons.grid_view_outlined,
        iconoActivo: Icons.grid_view_rounded,
        etiqueta: 'Plano',
        pantalla: const FloorPlanScreen(),
      ),
      (
        icono: Icons.point_of_sale_outlined,
        iconoActivo: Icons.point_of_sale_rounded,
        etiqueta: 'Ventas',
        pantalla: const SalesScreen(),
      ),
      (
        icono: Icons.bar_chart_outlined,
        iconoActivo: Icons.bar_chart_rounded,
        etiqueta: 'Reportes',
        pantalla: const ReportsScreen(),
      ),
      (
        icono: Icons.auto_awesome_outlined,
        iconoActivo: Icons.auto_awesome_rounded,
        etiqueta: 'Agentes IA',
        pantalla: const AgenteScreen(),
      ),
      (
        icono: Icons.smart_toy_outlined,
        iconoActivo: Icons.smart_toy_rounded,
        etiqueta: 'ChatBot',
        pantalla: _chatBotTab(),
      ),
      (
        icono: Icons.notifications_outlined,
        iconoActivo: Icons.notifications_rounded,
        etiqueta: 'Alertas',
        pantalla: const NotificacionesScreen(),
      ),
      (
        icono: Icons.person_outline_rounded,
        iconoActivo: Icons.person_rounded,
        etiqueta: 'Mi perfil',
        pantalla: const PerfilScreen(),
      ),
    ];

    return LayoutBuilder(
      builder: (context, constraints) {
        final esEscritorio = constraints.maxWidth >= 900;
        final indice = _index.clamp(0, destinos.length - 1);
        final destino = destinos[indice];

        final appBar = AppBar(
          title: Text(
            destino.etiqueta,
            style: const TextStyle(fontWeight: FontWeight.w700),
          ),
          centerTitle: false,
          actions: [
            if (!esEscritorio)
              ListenableBuilder(
                listenable: AgenteService.instance,
                builder: (context, _) {
                  final noLeidas = AgenteService.instance.notificacionesNoLeidas;
                  return IconButton(
                    tooltip: 'Alertas y notificaciones (RF-27)',
                    icon: Badge(
                      isLabelVisible: noLeidas > 0,
                      label: Text('$noLeidas'),
                      child: const Icon(Icons.notifications_outlined),
                    ),
                    onPressed: () =>
                        _pushScreen('Alertas y notificaciones', const NotificacionesScreen()),
                  );
                },
              ),
            if (!esEscritorio)
              IconButton(
                tooltip: 'Agentes IA',
                icon: const Icon(Icons.auto_awesome_outlined),
                onPressed: () => _pushScreen('Agentes IA', const AgenteScreen()),
              ),
            if (indice == 0)
              IconButton(
                tooltip: 'Sincronizar',
                icon: const Icon(Icons.sync_rounded),
                onPressed: SyncService.instance.syncNow,
              ),
            IconButton(
              tooltip: 'Configuración',
              icon: const Icon(Icons.tune_rounded),
              onPressed: () => _pushScreen('Configuración', const SettingsScreen()),
            ),
          ],
        );

        if (esEscritorio) {
          // Escritorio Windows (A5): menú lateral completo y contenido amplio.
          return Scaffold(
            appBar: appBar,
            body: Row(
              children: [
                NavigationRail(
                  selectedIndex: indice,
                  onDestinationSelected: (i) => setState(() => _index = i),
                  labelType: NavigationRailLabelType.all,
                  leading: const Padding(
                    padding: EdgeInsets.symmetric(vertical: 8),
                    child: Icon(Icons.domain_rounded, size: 30),
                  ),
                  destinations: [
                    for (final d in destinos)
                      NavigationRailDestination(
                        icon: Icon(d.icono),
                        selectedIcon: Icon(d.iconoActivo),
                        label: Text(d.etiqueta),
                      ),
                  ],
                ),
                const VerticalDivider(width: 1),
                Expanded(
                  child: Center(
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 1200),
                      child: Column(
                        children: [
                          const Padding(
                            padding: EdgeInsets.fromLTRB(16, 8, 16, 0),
                            child: AvisoSinConexion(),
                          ),
                          Expanded(child: destino.pantalla),
                        ],
                      ),
                    ),
                  ),
                ),
              ],
            ),
          );
        }

        // Móvil Android: barra inferior con los cinco menús principales.
        final indiceMovil = indice > 3 ? (indice == 5 ? 4 : 0) : indice;
        return Scaffold(
          appBar: appBar,
          body: Column(
            children: [
              const Padding(
                padding: EdgeInsets.fromLTRB(16, 8, 16, 0),
                child: AvisoSinConexion(),
              ),
              Expanded(child: destino.pantalla),
            ],
          ),
          bottomNavigationBar: NavigationBar(
            selectedIndex: indiceMovil,
            onDestinationSelected: (i) => setState(() => _index = i),
            destinations: const [
              NavigationDestination(
                icon: Icon(Icons.business_outlined),
                selectedIcon: Icon(Icons.business_rounded),
                label: 'Empresas',
              ),
              NavigationDestination(
                icon: Icon(Icons.grid_view_outlined),
                selectedIcon: Icon(Icons.grid_view_rounded),
                label: 'Plano',
              ),
              NavigationDestination(
                icon: Icon(Icons.point_of_sale_outlined),
                selectedIcon: Icon(Icons.point_of_sale_rounded),
                label: 'Ventas',
              ),
              NavigationDestination(
                icon: Icon(Icons.bar_chart_outlined),
                selectedIcon: Icon(Icons.bar_chart_rounded),
                label: 'Reportes',
              ),
              NavigationDestination(
                icon: Icon(Icons.smart_toy_outlined),
                selectedIcon: Icon(Icons.smart_toy_rounded),
                label: 'ChatBot',
              ),
            ],
          ),
        );
      },
    );
  }
}
