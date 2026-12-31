import 'package:material_ui/material_ui.dart';

import 'screens/dashboard_screen.dart';
import 'screens/floor_plan_screen.dart';
import 'screens/login_screen.dart';
import 'screens/logs_screen.dart';
import 'screens/portfolio_screen.dart';
import 'screens/reports_screen.dart';
import 'screens/rules_screen.dart';
import 'screens/sales_screen.dart';
import 'screens/settings_screen.dart';
import 'screens/simulator_screen.dart';
import 'services/sync_service.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await SyncService.instance.init();
  runApp(const ExpoincoApp());
}

class ExpoincoApp extends StatelessWidget {
  const ExpoincoApp({super.key});

  @override
  Widget build(BuildContext context) {
    // Marca EXPOINCO: dorado #F5B301 y oscuro #3A3A3A.
    const seed = Color(0xFFF5B301);
    return MaterialApp(
      title: 'EXPOINCO Ejecutivo',
      debugShowCheckedModeBanner: false,
      themeMode: ThemeMode.system,
      theme: ThemeData(
        useMaterial3: true,
        colorScheme: ColorScheme.fromSeed(seedColor: seed, brightness: Brightness.light),
      ),
      darkTheme: ThemeData(
        useMaterial3: true,
        colorScheme: ColorScheme.fromSeed(seedColor: seed, brightness: Brightness.dark),
      ),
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

  static const List<String> _titles = [
    'Mi cartera',
    'Plano',
    'Reservas y ventas',
    'Mis reportes',
    'ChatBot',
  ];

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

  @override
  Widget build(BuildContext context) {
    final screens = <Widget>[
      const PortfolioScreen(),
      const FloorPlanScreen(),
      const SalesScreen(),
      const ReportsScreen(),
      Column(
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
              ],
            ),
          ),
          Expanded(
            child: DashboardScreen(
              onOpenRules: () => _pushScreen('Reglas y FAQs', const RulesScreen()),
              onOpenSimulator: () => _pushScreen('Simulador en vivo', const SimulatorScreen()),
            ),
          ),
        ],
      ),
    ];

    return Scaffold(
      appBar: AppBar(
        title: Text(
          _titles[_index],
          style: const TextStyle(fontWeight: FontWeight.w700),
        ),
        centerTitle: false,
        actions: [
          if (_index == 0)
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
      ),
      body: screens[_index],
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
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
  }
}
