import 'package:material_ui/material_ui.dart';

import '../models/sync_models.dart';
import '../services/api_client.dart';
import '../services/database_service.dart';
import '../services/sync_service.dart';

/// Mi perfil del ejecutivo (docs/03 §3 «Mi perfil»; RF-23): edita nombre,
/// apellido, experiencia, metas personales, dirección y contraseña. Correo, rol
/// y WhatsApp son de solo lectura. Disponible en móvil y escritorio (A5).
class PerfilScreen extends StatefulWidget {
  const PerfilScreen({super.key});

  @override
  State<PerfilScreen> createState() => _PerfilScreenState();
}

class _PerfilScreenState extends State<PerfilScreen> {
  bool _cargando = true;
  bool _guardando = false;
  String? _error;
  String? _mensaje;
  PerfilEjecutivo? _perfil;

  final _nombre = TextEditingController();
  final _apellido = TextEditingController();
  final _experiencia = TextEditingController();
  final _direccion = TextEditingController();
  final _metaMonto = TextEditingController();
  final _metaVentas = TextEditingController();

  @override
  void initState() {
    super.initState();
    _cargar();
  }

  @override
  void dispose() {
    _nombre.dispose();
    _apellido.dispose();
    _experiencia.dispose();
    _direccion.dispose();
    _metaMonto.dispose();
    _metaVentas.dispose();
    super.dispose();
  }

  Future<void> _cargar() async {
    setState(() {
      _cargando = true;
      _error = null;
    });
    try {
      final perfil = await SyncService.instance.runWithAuth(
        (api, token) => api.verMiPerfil(token),
      );
      if (!mounted) return;
      setState(() {
        _perfil = perfil;
        _nombre.text = perfil.nombre ?? '';
        _apellido.text = perfil.apellido ?? '';
        _experiencia.text = perfil.experiencia ?? '';
        _direccion.text = perfil.direccion ?? '';
        _metaMonto.text = perfil.metaMonto ?? '';
        _metaVentas.text = perfil.metaVentas?.toString() ?? '';
      });
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.mensaje);
    } finally {
      if (mounted) setState(() => _cargando = false);
    }
  }

  Future<void> _guardar() async {
    setState(() {
      _guardando = true;
      _mensaje = null;
    });
    try {
      final perfil = await SyncService.instance.runWithAuth(
        (api, token) => api.editarMiPerfil(
          accessToken: token,
          nombre: _nombre.text.trim(),
          apellido: _apellido.text.trim(),
          experiencia: _experiencia.text.trim(),
          direccion: _direccion.text.trim(),
          metaMonto: _metaMonto.text.trim().isEmpty ? null : _metaMonto.text.trim(),
          metaVentas: int.tryParse(_metaVentas.text.trim()),
        ),
      );
      if (!mounted) return;
      setState(() {
        _perfil = perfil;
        _mensaje = 'Perfil actualizado.';
      });
    } on ApiException catch (e) {
      if (mounted) setState(() => _mensaje = e.mensaje);
    } finally {
      if (mounted) setState(() => _guardando = false);
    }
  }

  Future<void> _cambiarPassword() async {
    final actual = TextEditingController();
    final nueva = TextEditingController();
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Cambiar contraseña'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(
              controller: actual,
              obscureText: true,
              decoration: const InputDecoration(labelText: 'Contraseña actual', border: OutlineInputBorder()),
            ),
            const SizedBox(height: 8),
            TextField(
              controller: nueva,
              obscureText: true,
              decoration: const InputDecoration(
                labelText: 'Nueva contraseña (mínimo 10)',
                border: OutlineInputBorder(),
              ),
            ),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancelar')),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Cambiar')),
        ],
      ),
    );
    if (ok == true) {
      try {
        await SyncService.instance.cambiarPassword(
          passwordActual: actual.text,
          passwordNueva: nueva.text,
        );
        if (mounted) setState(() => _mensaje = 'Contraseña actualizada.');
      } on ApiException catch (e) {
        if (mounted) setState(() => _mensaje = e.mensaje);
      }
    }
    actual.dispose();
    nueva.dispose();
  }

  Future<void> _respaldarCartera() async {
    try {
      final json = await DatabaseService.instance.exportBackupJson();
      if (!mounted) return;
      showDialog<void>(
        context: context,
        builder: (ctx) => AlertDialog(
          title: const Text('Respaldo local generado'),
          content: SingleChildScrollView(
            child: Text(
              'Tu respaldo local pesa ${json.length} caracteres. Puedes exportarlo como archivo '
              'desde Configuración → Respaldo local.',
            ),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Entendido')),
          ],
        ),
      );
    } catch (e) {
      if (mounted) setState(() => _mensaje = 'No se pudo generar el respaldo: $e');
    }
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    if (_cargando) return const Center(child: CircularProgressIndicator());
    if (_error != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(_error!, textAlign: TextAlign.center),
              const SizedBox(height: 8),
              FilledButton.tonal(onPressed: _cargar, child: const Text('Reintentar')),
            ],
          ),
        ),
      );
    }
    final perfil = _perfil;
    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 12, 16, 40),
      children: [
        Card(
          elevation: 0,
          color: cs.surfaceContainerLow,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(16),
            side: BorderSide(color: cs.outlineVariant),
          ),
          child: ListTile(
            leading: CircleAvatar(child: Text((perfil?.nombreCompleto ?? '?').substring(0, 1).toUpperCase())),
            title: Text(perfil?.nombreCompleto ?? ''),
            subtitle: Text('${perfil?.correo ?? ''} · ${perfil?.rol ?? ''}'),
            trailing: const Chip(
              visualDensity: VisualDensity.compact,
              label: Text('Solo lectura', style: TextStyle(fontSize: 10)),
            ),
          ),
        ),
        const SizedBox(height: 12),
        Text('WhatsApp registrado: ${perfil?.whatsapp ?? ''} (solo lectura)',
            style: TextStyle(fontSize: 12, color: cs.onSurfaceVariant)),
        if (perfil?.ultimaConexion != null)
          Text('Última conexión: ${perfil!.ultimaConexion}',
              style: TextStyle(fontSize: 12, color: cs.onSurfaceVariant)),
        const SizedBox(height: 12),
        TextField(controller: _nombre, decoration: const InputDecoration(labelText: 'Nombre', border: OutlineInputBorder())),
        const SizedBox(height: 10),
        TextField(controller: _apellido, decoration: const InputDecoration(labelText: 'Apellido', border: OutlineInputBorder())),
        const SizedBox(height: 10),
        TextField(
          controller: _experiencia,
          maxLines: 3,
          decoration: const InputDecoration(
            labelText: 'Experiencia y detalles',
            hintText: 'Tu trayectoria comercial, zonas que cubres…',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 10),
        TextField(controller: _direccion, decoration: const InputDecoration(labelText: 'Dirección', border: OutlineInputBorder())),
        const SizedBox(height: 10),
        Row(
          children: [
            Expanded(
              child: TextField(
                controller: _metaMonto,
                keyboardType: const TextInputType.numberWithOptions(decimal: true),
                decoration: const InputDecoration(labelText: 'Meta personal (USD)', border: OutlineInputBorder()),
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: TextField(
                controller: _metaVentas,
                keyboardType: TextInputType.number,
                decoration: const InputDecoration(labelText: 'Meta de ventas', border: OutlineInputBorder()),
              ),
            ),
          ],
        ),
        const SizedBox(height: 14),
        FilledButton.icon(
          onPressed: _guardando ? null : _guardar,
          icon: const Icon(Icons.save_rounded),
          label: const Text('Guardar perfil'),
        ),
        if (_mensaje != null)
          Padding(
            padding: const EdgeInsets.only(top: 10),
            child: Text(_mensaje!, style: const TextStyle(fontSize: 13)),
          ),
        const Divider(height: 30),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            OutlinedButton.icon(
              onPressed: _cambiarPassword,
              icon: const Icon(Icons.password_rounded, size: 18),
              label: const Text('Cambiar contraseña'),
            ),
            OutlinedButton.icon(
              onPressed: _respaldarCartera,
              icon: const Icon(Icons.backup_outlined, size: 18),
              label: const Text('Respaldo de mi cartera'),
            ),
            OutlinedButton.icon(
              onPressed: () async {
                await SyncService.instance.logout();
                if (context.mounted) Navigator.of(context).popUntil((r) => r.isFirst);
              },
              icon: Icon(Icons.logout_rounded, size: 18, color: cs.error),
              label: Text('Cerrar sesión', style: TextStyle(color: cs.error)),
            ),
          ],
        ),
      ],
    );
  }
}
