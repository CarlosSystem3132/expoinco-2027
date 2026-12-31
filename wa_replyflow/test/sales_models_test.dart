import 'package:flutter_test/flutter_test.dart';
import 'package:wa_replyflow/models/sales_models.dart';

void main() {
  group('A2 Sales models', () {
    test('StandDetalle parses price and availability', () {
      final stand = StandDetalle.fromJson({
        'id': 's1',
        'codigo': 'S01',
        'sector': 'A',
        'estado': 'disponible',
        'area_m2': '9.00',
        'precio_m2': '98.00',
        'habilitado': true,
      });
      expect(stand.isDisponible, isTrue);
      expect(stand.precioBase, '882.00');

      final vendido = StandDetalle.fromJson({
        'id': 's2',
        'codigo': 'S02',
        'sector': 'A',
        'estado': 'vendido',
        'habilitado': true,
      });
      expect(vendido.isDisponible, isFalse);
    });

    test('OperacionDetalle filters active stands', () {
      final op = OperacionDetalle.fromJson({
        'id': 'o1',
        'codigo': 'OP-000010',
        'empresa_id': 'e1',
        'fase': 'en_negociacion',
        'subtotal': '1800.00',
        'descuento_pct': '0.00',
        'total': '1800.00',
        'extensiones': 0,
        'stands': [
          {'stand_id': 's1', 'codigo': 'S01', 'precio_aplicado': '1800.00', 'activo': true},
          {'stand_id': 's2', 'codigo': 'S02', 'precio_aplicado': '0.00', 'activo': false},
        ],
      });
      expect(op.standsActivos.length, 1);
      expect(op.standsActivos.first.codigo, 'S01');
      expect(etiquetaFase(op.fase), 'En negociación');
    });

    test('PlantillaItem picks published version', () {
      final p = PlantillaItem.fromJson({
        'id': 'p1',
        'nombre': 'Constancia oficial',
        'tipo': 'constancia',
        'versiones': [
          {'id': 'v1', 'numero': 1, 'estado': 'archivada'},
          {'id': 'v2', 'numero': 2, 'estado': 'publicada'},
          {'id': 'v3', 'numero': 3, 'estado': 'borrador'},
        ],
      });
      expect(p.versionPublicada?.id, 'v2');
    });

    test('MisReportes parses API payload accurately', () {
      final r = MisReportes.fromJson({
        'ocupacion_general': {
          'ocupacion_pct': 25.0,
          'disponibles': 39,
          'total_stands': 52,
        },
        'oportunidades_por_etapa': {'bloqueado': 2, 'vendido': 1},
        'ventas': {'numero': 1, 'monto_total': '1800.00'},
        'meta_ventas': 5,
        'meta_monto': '10000.00',
      });
      expect(r.ocupacionPct, 25.0);
      expect(r.disponibles, 39);
      expect(r.totalStands, 52);
      expect(r.ventasNumero, 1);
      expect(r.ventasMontoTotal, '1800.00');
      expect(r.oportunidadesPorEtapa['bloqueado'], 2);
      expect(r.metaVentas, 5);
    });
  });
}
