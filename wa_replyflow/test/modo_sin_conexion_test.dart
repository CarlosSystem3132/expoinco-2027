import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:wa_replyflow/models/sales_models.dart';
import 'package:wa_replyflow/models/sync_models.dart';
import 'package:wa_replyflow/services/api_client.dart';
import 'package:wa_replyflow/services/database_service.dart';

/// Copia local completa para trabajar sin conexión (docs/04 «SQLite en la app»):
/// el ejecutivo debe poder consultar todo lo guardado aunque no haya internet.
void main() {
  late Directory tempDir;

  setUpAll(() async {
    sqfliteFfiInit();
    databaseFactory = databaseFactoryFfi;
    tempDir = await Directory.systemTemp.createTemp('expoinco_offline_');
    await databaseFactory.setDatabasesPath(tempDir.path);
    await DatabaseService.instance.database;
  });

  tearDownAll(() async {
    try {
      await DatabaseService.instance.database.then((db) => db.close());
      await tempDir.delete(recursive: true);
    } catch (_) {}
  });

  test('el detalle del plano se guarda y se recupera para verlo sin conexión', () async {
    final db = DatabaseService.instance;
    await db.guardarStandsDetalle(const [
      StandDetalle(
        id: 'st-1',
        codigo: 'S01',
        sector: 'A',
        estado: 'disponible',
        areaM2: '9.00',
        precioBase: '882.00',
        numero: 1,
      ),
      StandDetalle(
        id: 'st-2',
        codigo: 'S02',
        sector: 'A',
        estado: 'vendido',
        areaM2: '9.00',
        precioBase: '882.00',
        numero: 2,
      ),
    ]);
    final stands = await db.getStandsDetalle();
    expect(stands, hasLength(2));
    expect(stands.first.codigo, 'S01');
    expect(stands.first.numeroEnPlano, 1);
    expect(stands.last.estado, 'vendido');
  });

  test('las plantillas publicadas quedan disponibles sin conexión', () async {
    final db = DatabaseService.instance;
    await db.guardarPlantillasPublicadas(const [
      PlantillaItem(
        id: 'pl-1',
        nombre: 'Constancia de reserva',
        tipo: 'constancia',
        versiones: [PlantillaVersion(id: 'v-1', numero: 1, estado: 'publicada')],
      ),
    ]);
    final plantillas = await db.getPlantillasPublicadas();
    expect(plantillas, hasLength(1));
    expect(plantillas.first.nombre, 'Constancia de reserva');
    expect(plantillas.first.versionPublicada?.id, 'v-1');
  });

  test('los documentos de cada empresa se guardan por separado', () async {
    final db = DatabaseService.instance;
    await db.guardarDocumentosEmpresa('emp-1', const [
      DocumentoGenerado(id: 'd-1', empresaId: 'emp-1', creadoEn: '2027-01-01T10:00:00Z'),
      DocumentoGenerado(id: 'd-2', empresaId: 'emp-1', creadoEn: '2027-01-02T10:00:00Z'),
    ]);
    await db.guardarDocumentosEmpresa('emp-2', const [
      DocumentoGenerado(id: 'd-3', empresaId: 'emp-2', creadoEn: '2027-01-03T10:00:00Z'),
    ]);
    final emp1 = await db.getDocumentosEmpresa('emp-1');
    final emp2 = await db.getDocumentosEmpresa('emp-2');
    expect(emp1, hasLength(2));
    expect(emp2, hasLength(1));
    expect(emp2.first.id, 'd-3');
  });

  test('las operaciones sincronizadas se leen de la copia local (ventas sin red)', () async {
    final db = DatabaseService.instance;
    await db.applySyncPayload(const SyncPayload(
      servidor: '2027-01-01T10:00:00Z',
      empresas: [],
      operaciones: [
        OperacionSync(
          id: 'op-1',
          codigo: 'OP-000001',
          empresaId: 'emp-1',
          fase: 'bloqueo',
          total: '1764.00',
          stands: ['S01', 'S02'],
        ),
      ],
      notificaciones: [],
      plano: [
        PlanoStandSync(id: 'st-1', codigo: 'S01', sector: 'A', estadoWeb: 'bloqueado'),
      ],
      paquetes: [],
      cuentasActivas: [],
      conocimiento: [],
    ));
    final operaciones = await db.getOperaciones();
    final plano = await db.getPlanoSync();
    expect(operaciones.single.codigo, 'OP-000001');
    expect(operaciones.single.stands, ['S01', 'S02']);
    expect(plano.single.estadoWeb, 'bloqueado');
  });

  test('ApiException distingue los fallos de red (RNF-06)', () {
    const sinRed = ApiException(statusCode: 0, codigo: 'sin_conexion', mensaje: 'x');
    const timeout = ApiException(statusCode: 0, codigo: 'timeout', mensaje: 'x');
    const prohibido = ApiException(statusCode: 403, codigo: 'prohibido', mensaje: 'x');
    expect(sinRed.esSinConexion, isTrue);
    expect(timeout.esSinConexion, isTrue);
    expect(prohibido.esSinConexion, isFalse);
  });
}
