import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:wa_replyflow/models/chatbot_models.dart';

void main() {
  group('ContextoChatbot (GET /v1/chatbot/contexto)', () {
    const respuestaApi = '''
    {
      "reglas_obligatorias": [
        {"titulo": "No prometer descuentos", "texto": "Los descuentos solo los aplica el ejecutivo."}
      ],
      "conocimiento_oficial": [
        {"titulo": "Estados del stand", "texto": "Disponible, Bloqueado, En negociación, Reservado y Vendido."}
      ],
      "guiones": {
        "evento": {
          "nombre": "EXPOINCO El Alto 2027",
          "fecha_inicio": "2027-04-21T00:00:00",
          "fecha_fin": "2027-04-23T00:00:00",
          "lugar": "El Alto, Bolivia"
        },
        "stands": [
          {"codigo": "S01", "sector": "A", "area_m2": "9.00"}
        ],
        "paquetes": [
          {"nombre": "Oro", "precio": "1800.00", "stands_incluidos": 1, "beneficios": ["Marca en volantes"]},
          {"nombre": "Diamante", "precio": "3800.00", "stands_incluidos": 3, "beneficios": ["Campaña masiva"]}
        ],
        "promociones": [
          {"nombre": "Lanzamiento", "tipo": "porcentaje", "valor": "10.00"}
        ]
      }
    }
    ''';

    test('parsea la forma exacta del backend', () {
      final contexto = ContextoChatbot.fromJson(
        Map<String, dynamic>.from(jsonDecode(respuestaApi) as Map),
      );
      expect(contexto.reglasObligatorias, hasLength(1));
      expect(contexto.conocimientoOficial.first.titulo, 'Estados del stand');
      expect(contexto.evento?.nombre, 'EXPOINCO El Alto 2027');
      expect(contexto.stands.first.codigo, 'S01');
      expect(contexto.paquetes, hasLength(2));
      expect(contexto.paquetes[1].standsIncluidos, 3);
      expect(contexto.paquetes[1].beneficios, ['Campaña masiva']);
      expect(contexto.promociones.first.tipo, 'porcentaje');
      expect(contexto.estaVacio, isFalse);
    });

    test('sobrevive al viaje de ida y vuelta a JSON crudo', () {
      final original = ContextoChatbot.fromJson(
        Map<String, dynamic>.from(jsonDecode(respuestaApi) as Map),
      );
      final restaurado = ContextoChatbot.fromJson(
        Map<String, dynamic>.from(jsonDecode(original.toRawJson()) as Map),
      );
      expect(restaurado.evento?.fechaInicio, original.evento?.fechaInicio);
      expect(restaurado.paquetes.first.precio, '1800.00');
      expect(restaurado.reglasObligatorias.first.titulo, 'No prometer descuentos');
    });

    test('contexto vacío se reconoce como tal', () {
      const vacio = ContextoChatbot();
      expect(vacio.estaVacio, isTrue);
    });
  });

  group('ConsultaChatbotRespuesta (RF-54)', () {
    test('parsea ofrecer_opciones con opciones y stands', () {
      final r = ConsultaChatbotRespuesta.fromJson({
        'accion': 'ofrecer_opciones',
        'respuesta': 'Encontré su reserva OP-000123…',
        'codigo': 'OP-000123',
        'empresa': 'Constructora Andina',
        'stands': ['S01', 'S02'],
        'estado': 'bloqueo',
        'total': '1800.00',
        'opciones': [
          {'id': 1, 'texto': 'Realizar pago'},
          {'id': 2, 'texto': 'Coordinar con el ejecutivo'},
        ],
      });
      expect(r.accion, 'ofrecer_opciones');
      expect(r.codigo, 'OP-000123');
      expect(r.stands, ['S01', 'S02']);
      expect(r.opciones.first.id, 1);
      expect(r.avisoEnviado, isFalse);
    });

    test('parsea avisar_ejecutivo con aviso enviado', () {
      final r = ConsultaChatbotRespuesta.fromJson({
        'accion': 'avisar_ejecutivo',
        'respuesta': 'Por seguridad…',
        'aviso_enviado': true,
      });
      expect(r.avisoEnviado, isTrue);
      expect(r.opciones, isEmpty);
    });
  });

  group('PagoChatbotRespuesta (RF-52)', () {
    test('parsea cuentas y enlaces temporales', () {
      final r = PagoChatbotRespuesta.fromJson({
        'codigo': 'OP-000123',
        'estado': 'en_negociacion',
        'forma_pago': '2_cuotas',
        'total': '1800.00',
        'precio_congelado': true,
        'cuentas': [
          {
            'banco': 'Banco Unión',
            'titular': 'EMC SRL',
            'numero': '1000-2000',
            'tipo': 'corriente',
            'moneda': 'USD',
            'instrucciones': 'Referenciar el código',
          },
        ],
        'enlace_qr': '/v1/public/enlaces/abc',
        'enlace_modelo_contrato': '/v1/public/enlaces/def',
        'nota': 'El ChatBot no valida comprobantes ni registra pagos.',
      });
      expect(r.precioCongelado, isTrue);
      expect(r.cuentas.first.banco, 'Banco Unión');
      expect(r.enlaceQr, '/v1/public/enlaces/abc');
      expect(r.enlaceModeloContrato, '/v1/public/enlaces/def');
    });
  });

  group('EmpresaDirectaRespuesta y DerivarRespuesta', () {
    test('empresa nueva devuelve id y acción', () {
      final r = EmpresaDirectaRespuesta.fromJson({
        'accion': 'empresa_nueva',
        'mensaje': 'Empresa nueva registrada en su cartera.',
        'empresa_id': 'emp-1',
      });
      expect(r.accion, 'empresa_nueva');
      expect(r.empresaId, 'emp-1');
    });

    test('invitar al plano web trae la URL', () {
      final r = EmpresaDirectaRespuesta.fromJson({
        'accion': 'invitar_plano_web',
        'mensaje': 'Esa empresa ya la atiende otro ejecutivo.',
        'url_plano': 'https://expoinco.test/#plano',
      });
      expect(r.urlPlano, contains('#plano'));
    });

    test('derivar devuelve horas de pausa configuradas', () {
      final r = DerivarRespuesta.fromJson({
        'derivado': true,
        'pausa_horas': 3,
        'pausa_hasta': '2027-01-01T12:00:00Z',
        'aviso': 'Se avisó al ejecutivo',
      });
      expect(r.derivado, isTrue);
      expect(r.pausaHoras, 3);
    });
  });

  group('ConversacionPendiente', () {
    test('mapa local y JSON de la API conservan la forma del backend', () {
      const item = ConversacionPendiente(
        id: 7,
        empresaId: 'emp-1',
        direccion: 'saliente',
        texto: 'Hola, ¿en qué puedo ayudarle?',
        fecha: '2027-01-01T10:00:00Z',
        respondidoPor: 'regla',
        createdAt: 123,
      );
      expect(item.toApiJson(), {
        'empresa_id': 'emp-1',
        'direccion': 'saliente',
        'texto': 'Hola, ¿en qué puedo ayudarle?',
        'fecha': '2027-01-01T10:00:00Z',
        'respondido_por': 'regla',
      });
      final restaurado = ConversacionPendiente.fromMap(item.toMap());
      expect(restaurado.id, 7);
      expect(restaurado.respondidoPor, 'regla');
    });
  });

  group('ConocimientoPropio (RF-25)', () {
    test('ida y vuelta entre mapa local y JSON de perfil_ia', () {
      const item = ConocimientoPropio(
        id: 'con-1',
        titulo: 'Beneficios Diamante',
        texto: 'Campaña masiva y megatienda.',
        activo: true,
        updatedAt: 99,
      );
      final desdeJson = ConocimientoPropio.fromJson(item.toJson());
      expect(desdeJson.titulo, item.titulo);
      expect(desdeJson.activo, isTrue);
      final desdeMapa = ConocimientoPropio.fromMap(item.toMap());
      expect(desdeMapa.texto, item.texto);
    });
  });
}
