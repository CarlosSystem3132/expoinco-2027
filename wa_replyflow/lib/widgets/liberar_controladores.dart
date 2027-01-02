import 'package:flutter/widgets.dart';

/// Libera controladores de texto de forma segura tras cerrar un diálogo u hoja.
///
/// El error `'_dependents.isEmpty': is not true` (framework.dart) aparece cuando un
/// controlador se destruye inmediatamente después de `await showDialog(...)` o
/// `await showModalBottomSheet(...)`: la ruta aún está animando su salida y sus
/// `TextField` siguen escuchando el controlador ya destruido. Esperar a que la
/// animación termine (medio segundo) elimina el fallo de raíz.
///
/// Uso: `liberarControladores(montoCtrl, txCtrl);` en lugar de `ctrl.dispose();`.
void liberarControladores(List<ChangeNotifier> controladores) {
  Future<void>.delayed(const Duration(milliseconds: 600), () {
    for (final c in controladores) {
      try {
        c.dispose();
      } catch (_) {
        // ya liberado
      }
    }
  });
}
