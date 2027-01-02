import 'native_bridge.dart';

/// Almacén de secretos del ejecutivo (RNF-04, docs/04 «SQLite en la app»).
///
/// En Android las claves de IA se cifran con una clave AES/GCM custodiada por
/// Android Keystore (`AlmacenSeguro.kt`). Fuera de Android (pruebas unitarias,
/// escritorio sin complemento) no hay almacén seguro disponible y las claves solo
/// viven en memoria durante la sesión: nunca se escriben en SQLite ni viajan a la API.
class AlmacenSeguroService {
  AlmacenSeguroService._();
  static final AlmacenSeguroService instance = AlmacenSeguroService._();

  final Map<String, String> _memoria = {};
  bool? _soporteNativo;

  /// True si el cifrado del sistema está operativo en este dispositivo.
  Future<bool> get disponible async {
    if (_soporteNativo != null) return _soporteNativo!;
    // Se prueba con una escritura/lectura real para no asumir soporte.
    const sonda = '__sonda_almacen__';
    final ok = await NativeBridge.instance.guardarSecreto(sonda, 'ok');
    if (!ok) {
      _soporteNativo = false;
      return false;
    }
    final leido = await NativeBridge.instance.leerSecreto(sonda);
    await NativeBridge.instance.borrarSecreto(sonda);
    _soporteNativo = leido == 'ok';
    return _soporteNativo!;
  }

  Future<bool> guardar(String nombre, String valor) async {
    final limpio = valor.trim();
    if (limpio.isEmpty) return false;
    _memoria[nombre] = limpio;
    final nativo = await NativeBridge.instance.guardarSecreto(nombre, limpio);
    if (nativo) _soporteNativo = true;
    return nativo;
  }

  Future<String?> leer(String nombre) async {
    final nativo = await NativeBridge.instance.leerSecreto(nombre);
    if (nativo != null && nativo.isNotEmpty) return nativo;
    return _memoria[nombre];
  }

  Future<bool> existe(String nombre) async {
    final valor = await leer(nombre);
    return valor != null && valor.isNotEmpty;
  }

  Future<void> borrar(String nombre) async {
    _memoria.remove(nombre);
    await NativeBridge.instance.borrarSecreto(nombre);
  }

  static String nombreClaveProveedor(String proveedor) => 'ia_clave_$proveedor';
}
