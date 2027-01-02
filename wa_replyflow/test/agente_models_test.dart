import 'package:flutter_test/flutter_test.dart';
import 'package:wa_replyflow/models/agente_models.dart';
import 'package:wa_replyflow/services/ia_router.dart';

void main() {
  group('AccionAgenteItem (/v1/agente/acciones)', () {
    test('parsea una acción del backend y valida el catálogo cerrado', () {
      final accion = AccionAgenteItem.fromJson({
        'id': 'acc-1',
        'tipo': 'preparar_mensaje',
        'codigo_referencia': 'emp-1',
        'estado': 'propuesta',
        'contenido': {'canal': 'correo', 'plantilla': 'invitacion', 'motivo': 'empresa nueva sin seguimiento'},
        'creado_en': '2027-01-01T10:00:00Z',
      });
      expect(accion.enCatalogoCerrado, isTrue);
      expect(accion.canal, 'correo');
      expect(accion.plantilla, 'invitacion');
      expect(accion.esInformativa, isFalse);
      expect(accion.motivo, contains('empresa nueva'));
    });

    test('una acción fuera del catálogo cerrado se detecta (docs/08)', () {
      final accion = AccionAgenteItem.fromJson({
        'id': 'acc-2',
        'tipo': 'registrar_pago',
        'estado': 'propuesta',
        'contenido': {},
      });
      expect(accion.enCatalogoCerrado, isFalse);
    });

    test('nivel Sugerir marca la acción como solo informativa', () {
      final accion = AccionAgenteItem.fromJson({
        'id': 'acc-3',
        'tipo': 'crear_tarea',
        'estado': 'propuesta',
        'contenido': {'solo_informativa': true, 'tarea': 'Llamar'},
      });
      expect(accion.esInformativa, isTrue);
    });

    test('ida y vuelta por la caché local conserva el contenido', () {
      final accion = AccionAgenteItem.fromJson({
        'id': 'acc-4',
        'tipo': 'programar_seguimiento',
        'codigo_referencia': 'emp-9',
        'estado': 'aprobada',
        'contenido': {'en_dias': 2, 'motivo': 'primer contacto'},
      });
      final restaurada = AccionAgenteItem.fromMap(accion.toMap());
      expect(restaurada.tipo, 'programar_seguimiento');
      expect(restaurada.contenido['en_dias'], 2);
      expect(restaurada.estado, 'aprobada');
    });

    test('el catálogo cerrado es exactamente el de docs/08', () {
      expect(catalogoCerradoAcciones.toSet(), {
        'crear_tarea',
        'preparar_mensaje',
        'generar_documento',
        'enviar_correo',
        'programar_seguimiento',
        'avisar_ejecutivo',
        'sugerir_liberacion',
        'proponer_estrategia',
      });
      expect(accionesAutomaticas, {'crear_tarea', 'avisar_ejecutivo'});
    });
  });

  group('EstrategiaPersonal (perfil_ia estrategia, RF-33)', () {
    test('valores por defecto: nivel Preparar (docs/08)', () {
      const e = EstrategiaPersonal();
      expect(e.nivelAutonomia, 'preparar');
      expect(e.canales, ['correo', 'whatsapp']);
    });

    test('contenido de perfil_ia va y vuelve sin pérdidas', () {
      const e = EstrategiaPersonal(
        nivelAutonomia: 'automatico',
        objetivos: 'Colocar 12 stands',
        publico: 'Constructoras',
        rubrosPrioritarios: ['construcción', 'banca'],
        tono: 'directo',
        oferta: 'paquetes Oro',
        canales: ['whatsapp'],
      );
      final restaurada = EstrategiaPersonal.fromContenido(e.toContenido());
      expect(restaurada.nivelAutonomia, 'automatico');
      expect(restaurada.rubrosPrioritarios, ['construcción', 'banca']);
      expect(restaurada.canales, ['whatsapp']);
    });

    test('un nivel inválido del servidor cae a preparar', () {
      final e = EstrategiaPersonal.fromContenido({'nivel_autonomia': 'diablo'});
      expect(e.nivelAutonomia, 'preparar');
    });
  });

  group('ProveedorIAConfig y cupo (RF-26, RF-41)', () {
    test('modelos por defecto de los tres proveedores iniciales', () {
      expect(ProveedorIAConfig.modeloPorDefecto('gemini'), 'gemini-2.0-flash');
      expect(ProveedorIAConfig.modeloPorDefecto('groq'), 'llama-3.3-70b-versatile');
      expect(
        ProveedorIAConfig.modeloPorDefecto('openrouter'),
        'meta-llama/llama-3.3-70b-instruct',
      );
    });

    test('el cupo diario se reinicia al cambiar de día y respeta el tope', () {
      final ahora = DateTime(2027, 1, 1, 9);
      final cupo = CupoDiarioIA.fromSettings({
        'ia_cupo_diario': '20',
        'ia_llamadas_fecha': '2027-01-01',
        'ia_llamadas_hoy': '7',
      }, ahora);
      expect(cupo.restantes, 13);
      expect(cupo.agotado, isFalse);

      final otroDia = CupoDiarioIA.fromSettings({
        'ia_cupo_diario': '20',
        'ia_llamadas_fecha': '2026-12-31',
        'ia_llamadas_hoy': '19',
      }, ahora);
      expect(otroDia.usadasHoy, 0, reason: 'el contador es por día');

      final agotado = CupoDiarioIA.fromSettings({
        'ia_cupo_diario': '5',
        'ia_llamadas_fecha': '2027-01-01',
        'ia_llamadas_hoy': '5',
      }, ahora);
      expect(agotado.agotado, isTrue);
    });
  });

  group('AnonimizadorIA (RNF-05: no filtra datos personales)', () {
    test('detecta correos, teléfonos, NIT y razones sociales', () {
      expect(AnonimizadorIA.contieneDatosPersonales('escríbele a juan@perez.com'), isTrue);
      expect(AnonimizadorIA.contieneDatosPersonales('llama al +591 70012345'), isTrue);
      expect(AnonimizadorIA.contieneDatosPersonales('NIT 123456789'), isTrue);
      expect(AnonimizadorIA.contieneDatosPersonales('Constructora Andina S.R.L.'), isTrue);
    });

    test('un prompt con códigos de empresa está limpio', () {
      final limpio = 'Empresa E01: negociación (S03). Empresa E02: sin operaciones. Total 1800 USD.';
      expect(AnonimizadorIA.contieneDatosPersonales(limpio), isFalse);
    });

    test('sanitizar reemplaza los datos personales por marcadores', () {
      final sucio = 'Contacto: juan@andina.com, +59170012345, NIT 123456, Andina S.R.L.';
      final limpio = AnonimizadorIA.sanitizar(sucio);
      expect(limpio, isNot(contains('juan@andina.com')));
      expect(limpio, isNot(contains('70012345')));
      expect(limpio, contains('[CORREO]'));
      expect(limpio, contains('[TELEFONO]'));
      expect(limpio, contains('[NIT]'));
    });

    test('los códigos de empresa son estables y neutros', () {
      expect(AnonimizadorIA.codigoEmpresa(1), 'E01');
      expect(AnonimizadorIA.codigoEmpresa(12), 'E12');
    });
  });

  group('Resultados del agente y notificaciones', () {
    test('revisión de cartera parsea el resumen del backend (RF-43, RF-60)', () {
      final r = RevisionCarteraResultado.fromJson({
        'empresas_revisadas': 4,
        'fecha': '2027-01-01',
        'acciones_preparadas': [
          {'id': 'a1', 'tipo': 'sugerir_liberacion', 'estado': 'propuesta', 'contenido': {'motivo': 'bloqueo 9 días'}},
        ],
      });
      expect(r.empresasRevisadas, 4);
      expect(r.accionesPreparadas.single.tipo, 'sugerir_liberacion');
    });

    test('estrategia por empresa nueva (RF-58)', () {
      final r = EstrategiaEmpresaResultado.fromJson({
        'empresa_id': 'emp-1',
        'acciones_preparadas': [
          {'id': 'a1', 'tipo': 'preparar_mensaje', 'estado': 'propuesta', 'contenido': {}},
          {'id': 'a2', 'tipo': 'crear_tarea', 'estado': 'propuesta', 'contenido': {}},
          {'id': 'a3', 'tipo': 'programar_seguimiento', 'estado': 'propuesta', 'contenido': {}},
        ],
      });
      expect(r.acciones, hasLength(3));
      expect(r.acciones.every((a) => a.enCatalogoCerrado), isTrue);
    });

    test('recordatorio de WhatsApp trae texto y enlace wa.me (RF-31)', () {
      final r = RecordatorioWhatsapp.fromJson({
        'texto': 'Hola, le escribimos de EXPOINCO 2027…',
        'whatsapp_url': 'https://wa.me/59170012345?text=Hola',
        'numero': 2,
        'nota': 'Envíelo usted con el botón.',
      });
      expect(r.whatsappUrl, startsWith('https://wa.me/'));
      expect(r.numero, 2);
    });

    test('notificación y su marcado de leída (RF-27)', () {
      final n = NotificacionDetalle.fromJson({
        'id': 'n-1',
        'tipo': 'chatbot',
        'titulo': 'Cliente eligió pagar',
        'detalle': 'Constructora Andina eligió pago 2 cuotas',
        'leida': false,
        'recurso': 'operacion:abc',
        'creado_en': '2027-01-01T10:00:00Z',
      });
      expect(n.leida, isFalse);
      expect(n.conLeida().leida, isTrue);
    });

    test('plan o tarea va y vuelve entre JSON de perfil_ia y mapa local (RF-33)', () {
      const item = PlanOTarea(
        id: 'pl-1',
        tipo: 'tarea',
        titulo: 'Llamar a E01',
        texto: 'Presentación inicial',
        estado: 'pendiente',
        fecha: '2027-01-02',
      );
      final desdeJson = PlanOTarea.fromJson(item.toJson());
      expect(desdeJson.titulo, item.titulo);
      final desdeMapa = PlanOTarea.fromMap(item.toMap());
      expect(desdeMapa.tipo, 'tarea');
      expect(desdeMapa.copyWith(estado: 'hecha').estado, 'hecha');
    });
  });
}
