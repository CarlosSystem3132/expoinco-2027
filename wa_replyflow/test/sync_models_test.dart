import 'package:flutter_test/flutter_test.dart';
import 'package:wa_replyflow/models/sync_models.dart';

void main() {
  group('Sync models', () {
    test('UserProfile builds nombreCompleto cleanly', () {
      const user = UserProfile(
        id: 'u1',
        correo: 'ana@expoinco.bo',
        rol: 'ejecutivo',
        nombre: 'Ana',
        apellido: 'Quispe',
        whatsapp: '+59170000001',
      );
      expect(user.nombreCompleto, 'Ana Quispe');

      const sinNombre = UserProfile(
        id: 'u2',
        correo: 'carlos@expoinco.bo',
        rol: 'ejecutivo',
        whatsapp: '+59170000002',
      );
      expect(sinNombre.nombreCompleto, 'carlos@expoinco.bo');
    });

    test('AuthSession round-trips via SQLite Map', () {
      const session = AuthSession(
        accessToken: 'acc-123',
        refreshToken: 'ref-456',
        user: UserProfile(
          id: 'u-1',
          correo: 'ej@expoinco.bo',
          rol: 'ejecutivo',
          nombre: 'Luis',
          apellido: 'Mamani',
          whatsapp: '+59170000003',
          debeCambiarPassword: true,
        ),
        lastSyncAt: '2026-12-31T10:00:00+00:00',
      );

      final restored = AuthSession.fromMap(session.toMap());
      expect(restored.accessToken, 'acc-123');
      expect(restored.refreshToken, 'ref-456');
      expect(restored.user.correo, 'ej@expoinco.bo');
      expect(restored.user.debeCambiarPassword, isTrue);
      expect(restored.lastSyncAt, '2026-12-31T10:00:00+00:00');
    });

    test('SyncPayload parses real /v1/sync JSON structure', () {
      final payload = SyncPayload.fromJson({
        'servidor': '2026-12-31T12:00:00+00:00',
        'desde': null,
        'empresas': [
          {
            'id': 'e1',
            'razon_social': 'Constructora Norte',
            'correo': 'contacto@norte.bo',
            'whatsapp': '+59171111111',
            'estado': 'activa',
            'actualizado_en': '2026-12-31T11:55:00+00:00',
          },
        ],
        'operaciones': [
          {
            'id': 'o1',
            'codigo': 'OP-000001',
            'empresa_id': 'e1',
            'fase': 'bloqueado',
            'total': '1800.00',
            'stands': ['s1'],
          },
        ],
        'notificaciones': [],
        'plano': [
          {'id': 's1', 'codigo': 'S01', 'sector': 'A', 'estado_web': 'reservado'},
        ],
        'paquetes': [
          {'id': 'p1', 'nombre': 'Oro', 'precio': '1800.00', 'activo': true},
        ],
        'cuentas_activas': [
          {
            'id': 'c1',
            'banco': 'Banco Unión',
            'titular': 'EMC',
            'numero': '1000-001',
            'tipo': 'corriente',
            'moneda': 'USD',
          },
        ],
        'conocimiento': [
          {
            'id': 'k1',
            'titulo': 'Fechas',
            'texto': '21, 22 y 23 de abril de 2027',
            'obligatorio': true,
          },
        ],
      });

      expect(payload.empresas.length, 1);
      expect(payload.empresas.first.razonSocial, 'Constructora Norte');
      expect(payload.operaciones.first.stands, ['s1']);
      expect(payload.plano.first.estadoWeb, 'reservado');
      expect(payload.paquetes.first.precio, '1800.00');
      expect(payload.cuentasActivas.first.moneda, 'USD');
      expect(payload.conocimiento.first.obligatorio, isTrue);

      final opMap = payload.operaciones.first.toMap();
      final opRestored = OperacionSync.fromMap(opMap);
      expect(opRestored.codigo, 'OP-000001');
      expect(opRestored.stands, ['s1']);
    });
  });
}
