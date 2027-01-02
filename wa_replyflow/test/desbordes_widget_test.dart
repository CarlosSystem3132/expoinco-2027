import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:wa_replyflow/models/sales_models.dart';
import 'package:wa_replyflow/screens/operacion_detalle_screen.dart';
import 'package:wa_replyflow/widgets/aviso_sin_conexion.dart';

/// Pruebas de desborde de la app del ejecutivo (reclamo del propietario:
/// «existen errores de desborde, texto que no se ajustan»). Se dibujan las pantallas
/// en un teléfono angosto (320 dp) con texto grande (1.3×): si algún `Row` desborda,
/// Flutter lanza un error en la prueba y esta falla.
void main() {
  const operacion = OperacionDetalle(
    id: 'op-1',
    codigo: 'OP-000001',
    empresaId: 'emp-1',
    fase: 'en_negociacion',
    subtotal: '1764.00',
    descuentoPct: '0.00',
    total: '1764.00',
    extensiones: 0,
    formaPago: '2_cuotas',
    venceEn: '2027-01-05T10:00:00Z',
    stands: [
      OperacionLinea(standId: 's1', codigo: 'S01', precioAplicado: '882.00', activo: true),
      OperacionLinea(standId: 's2', codigo: 'S02', precioAplicado: '882.00', activo: true),
    ],
  );

  Future<void> bombearAngosto(WidgetTester tester, Widget hijo) async {
    tester.view.physicalSize = const Size(320, 640);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(
      MaterialApp(
        builder: (context, child) => MediaQuery(
          data: MediaQuery.of(context).copyWith(
            textScaler: const TextScaler.linear(1.3),
          ),
          child: child!,
        ),
        home: hijo,
      ),
    );
    await tester.pump(const Duration(milliseconds: 400));
  }

  testWidgets('la ficha de operación no desborda en 320 dp con texto grande', (tester) async {
    await bombearAngosto(tester, const OperacionDetalleScreen(operacion: operacion));
    expect(tester.takeException(), isNull);
    expect(find.textContaining('OP-000001'), findsWidgets);
    expect(find.textContaining('Registrar pago'), findsOneWidget);
    expect(find.textContaining('Cancelar negociación'), findsOneWidget);
  });

  testWidgets('el aviso de sin conexión no desborda en 320 dp con texto grande', (tester) async {
    await bombearAngosto(
      tester,
      const Scaffold(
        body: Padding(
          padding: EdgeInsets.all(8),
          child: AvisoSinConexion(
            detalle: 'las operaciones y los documentos de la cartera completa',
          ),
        ),
      ),
    );
    expect(tester.takeException(), isNull);
  });
}
