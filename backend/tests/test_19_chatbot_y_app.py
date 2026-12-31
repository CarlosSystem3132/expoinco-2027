"""Flujo §4 (cliente directo), servicios del ChatBot, sync, agente y notificaciones.

docs/05 §1.9 y §4, RF-27, RF-33, RF-52 a RF-55, RF-58, RF-60 — todo contra la API.
"""

from datetime import timedelta

from sqlalchemy import select

from app.core.security import ahora
from app.models.catalogo import CuentaPago
from app.models.enums import EstadoStand, Origen
from app.models.usuarios import Notificacion
from tests.conftest import cabeceras, crear_empresa


async def _reserva_bloqueada(db, evento, stands, admin, ejecutivo, n=1, whatsapp=None):
    """Operación en Bloqueo con constancia, como la deja una reserva web."""
    from app.modules.companies import schemas as empresas_schemas
    from app.modules.companies import service as empresas_service
    from app.modules.reservations import schemas, service
    from app.modules.reservations.states import Actor

    empresa = await empresas_service.crear_empresa(
        db,
        datos=empresas_schemas.PeticionCrearEmpresa(
            razon_social=f"Constructora ChatBot {n}",
            correo=f"chatbot{n}@empresa.com",
            whatsapp=whatsapp or f"+591{73000000 + n}",
            pais="Bolivia",
            ejecutivo_id=ejecutivo.id,
        ),
        evento=evento,
        actor=admin,
    )
    operacion = await service.confirmar_reserva(
        db,
        datos=schemas.PeticionConfirmarReserva(
            empresa_id=empresa.id,
            stands=[schemas.LineaStand(stand_id=stands[n - 1].id)],
            origen=Origen.WEB,
            ejecutivo_id=ejecutivo.id,
        ),
        evento=evento,
        actor=Actor.EMPRESA,
    )
    return empresa, operacion


async def test_flujo_1_9_chatbot_lee_el_codigo_y_ofrece_opciones(
    cliente, db, evento, stands, ejecutivo, admin
):
    """docs/05 §1.9: con código válido desde el número registrado, responde con opciones."""
    _, operacion = await _reserva_bloqueada(db, evento, stands, admin, ejecutivo, 1)
    token = await cabeceras(cliente, "ejecutivo1@pruebas.com")

    respuesta = await cliente.post(
        "/v1/chatbot/consulta",
        json={"telefono": "+59173000001", "texto": f"Hola, mi código es {operacion.codigo}"},
        headers=token,
    )
    assert respuesta.status_code == 200, respuesta.text
    datos = respuesta.json()
    assert datos["accion"] == "ofrecer_opciones"
    assert datos["codigo"] == operacion.codigo
    assert len(datos["opciones"]) == 4
    assert datos["estado"] == "bloqueo"


async def test_flujo_1_9_numero_distinto_solo_avisa_al_ejecutivo(
    cliente, db, evento, stands, ejecutivo, admin
):
    """Si el número no coincide, no se comparten datos: solo se avisa (docs/05 §1.9)."""
    _, operacion = await _reserva_bloqueada(db, evento, stands, admin, ejecutivo, 2)
    token = await cabeceras(cliente, "ejecutivo1@pruebas.com")

    respuesta = await cliente.post(
        "/v1/chatbot/consulta",
        json={"telefono": "+59179999999", "texto": operacion.codigo},
        headers=token,
    )
    datos = respuesta.json()
    assert datos["accion"] == "avisar_ejecutivo"
    assert "Constructora ChatBot" not in datos["respuesta"], "no se filtran datos"

    aviso = await db.scalar(
        select(Notificacion).where(
            Notificacion.usuario_id == ejecutivo.id,
            Notificacion.titulo == "Código de reserva desde otro número",
        )
    )
    assert aviso is not None


async def test_chatbot_no_lee_archivos_y_avisa_al_ejecutivo(
    cliente, db, evento, stands, ejecutivo, admin
):
    """RF-54 y RF-55: pide el código; si llega archivo, avisa sin leerlo."""
    await _reserva_bloqueada(db, evento, stands, admin, ejecutivo, 3)
    token = await cabeceras(cliente, "ejecutivo1@pruebas.com")

    sin_codigo = await cliente.post(
        "/v1/chatbot/consulta", json={"telefono": "+59173000003", "texto": "Hola"}, headers=token
    )
    assert sin_codigo.json()["accion"] == "pedir_codigo"

    con_archivo = await cliente.post(
        "/v1/chatbot/consulta",
        json={"telefono": "+59173000003", "tipo": "archivo"},
        headers=token,
    )
    datos = con_archivo.json()
    assert datos["accion"] == "pedir_codigo"
    assert datos["aviso_enviado"] is True
    aviso = await db.scalar(
        select(Notificacion).where(Notificacion.titulo == "Llegó una foto o archivo")
    )
    assert aviso is not None and "no lo lee" in aviso.detalle


async def test_chatbot_elegir_pago_pasa_a_negociacion_con_cuentas_y_enlaces(
    cliente, db, evento, stands, ejecutivo, admin
):
    """RF-52: contado o 2 cuotas; cuenta o QR; enlace al modelo de contrato."""
    from app.modules.settings import cuentas_schemas, cuentas_service

    await cuentas_service.crear(
        db,
        datos=cuentas_schemas.PeticionCuentaPago(
            banco="Banco Unión",
            titular="EMC",
            numero="1000-2000",
            tipo_cuenta="Corriente",
            moneda="USD",
        ),
        actor=admin,
        evento_id=evento.id,
    )
    _empresa, operacion = await _reserva_bloqueada(db, evento, stands, admin, ejecutivo, 4)
    token = await cabeceras(cliente, "ejecutivo1@pruebas.com")

    respuesta = await cliente.post(
        "/v1/chatbot/pago",
        json={"codigo": operacion.codigo, "telefono": "+59173000004", "forma_pago": "2_cuotas"},
        headers=token,
    )
    assert respuesta.status_code == 200, respuesta.text
    datos = respuesta.json()
    assert datos["estado"] == "en_negociacion"
    assert datos["precio_congelado"] is True
    assert datos["cuentas"][0]["banco"] == "Banco Unión"
    assert "no valida comprobantes" in datos["nota"]

    await db.refresh(stands[3])
    assert stands[3].estado == EstadoStand.NEGOCIACION
    from app.modules.reservations import repository

    recargada = await repository.buscar_operacion(db, operacion.id)
    assert recargada.precio_congelado_en is not None, "el precio se congela al negociar"


async def test_chatbot_propuesta_exige_plantilla_oficial_publicada(
    cliente, db, evento, ejecutivo, admin
):
    """RF-53: solo con plantilla oficial publicada y precios vigentes."""
    empresa = await crear_empresa(db, evento, 30)
    token = await cabeceras(cliente, "ejecutivo1@pruebas.com")

    sin_plantilla = await cliente.post(
        "/v1/chatbot/propuesta", json={"empresa_id": str(empresa.id)}, headers=token
    )
    assert sin_plantilla.status_code == 409
    assert sin_plantilla.json()["codigo"] == "sin_plantilla_propuesta"

    from app.bootstrap import cargar_paquetes

    await cargar_paquetes(db, evento)
    await db.commit()

    # El Admin publica la plantilla de propuesta y entonces sí hay enlace con precios vigentes.
    from app.modules.templates import schemas as plantillas_schemas
    from app.modules.templates import service as plantillas_service

    plantilla = await plantillas_service.crear_plantilla(
        db,
        datos=plantillas_schemas.PeticionCrearPlantilla(
            nombre="Propuesta oficial",
            tipo="propuesta",
            layout="membrete",
            bloques=[plantillas_schemas.BloquePlantilla(tipo="texto", contenido="Propuesta")],
        ),
        actor=admin,
        evento_id=evento.id,
    )
    await plantillas_service.publicar_version(db, version_id=plantilla.versiones[0].id, actor=admin)
    con_plantilla = await cliente.post(
        "/v1/chatbot/propuesta", json={"empresa_id": str(empresa.id)}, headers=token
    )
    assert con_plantilla.status_code == 200
    datos = con_plantilla.json()
    assert datos["enlace_propuesta"].startswith("/v1/public/enlaces/")
    assert any(
        p["paquete"] == "Oro" and p["precio"] == "1800.00" for p in datos["precios_vigentes"]
    )


async def test_flujo_4_cliente_directo_duplicados_y_cartera(
    cliente, db, evento, ejecutivo, otro_ejecutivo, admin
):
    """docs/05 §4: nueva queda con ese ejecutivo; de otro, se invita al plano web."""
    token = await cabeceras(cliente, "ejecutivo1@pruebas.com")
    token_otro = await cabeceras(cliente, "ejecutivo2@pruebas.com")

    # 1. Empresa nueva: queda con el ejecutivo que la atiende (origen whatsapp).
    nueva = await cliente.post(
        "/v1/chatbot/empresa",
        json={
            "razon_social": "Directa Nueva S.R.L.",
            "whatsapp": "+591 740 00 001",
            "pais": "Bolivia",
            "contacto_nombre": "Rosa",
        },
        headers=token,
    )
    assert nueva.status_code == 200, nueva.text
    assert nueva.json()["accion"] == "empresa_nueva"
    assert nueva.json()["propietario_id"] == str(ejecutivo.id)

    # 2. La misma empresa vista por otro ejecutivo: invitación al plano, sin datos ajenos.
    ajena = await cliente.post(
        "/v1/chatbot/empresa",
        json={
            "razon_social": "Directa Nueva S.R.L.",
            "whatsapp": "+591 740 00 001",
            "pais": "Bolivia",
        },
        headers=token_otro,
    )
    datos = ajena.json()
    assert datos["accion"] == "invitar_plano_web"
    assert "#plano" in datos["url_plano"]
    assert "otro ejecutivo" in datos["mensaje"]

    # 3. El propietario original continúa la atención.
    propia = await cliente.post(
        "/v1/chatbot/empresa",
        json={
            "razon_social": "Directa Nueva S.R.L.",
            "whatsapp": "+591 740 00 001",
            "pais": "Bolivia",
        },
        headers=token,
    )
    assert propia.json()["accion"] == "continuar"


async def test_chatbot_contexto_reglas_y_guiones(cliente, db, evento, ejecutivo):
    """docs/08 «Orden de respuesta»: reglas obligatorias, conocimiento y datos en vivo."""
    from app.bootstrap import cargar_paquetes, cargar_reglas_chatbot

    await cargar_paquetes(db, evento)
    await cargar_reglas_chatbot(db, evento)
    await db.commit()
    token = await cabeceras(cliente, "ejecutivo1@pruebas.com")

    respuesta = await cliente.get("/v1/chatbot/contexto", headers=token)
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["reglas_obligatorias"], "las reglas de EMC van primero"
    assert len(datos["guiones"]["paquetes"]) == 4
    assert datos["guiones"]["evento"]["fecha_inicio"] == "2027-04-21"


async def test_derivacion_avisa_y_pausa_configurable(cliente, db, evento, ejecutivo, admin):
    """docs/08 «Derivación»: aviso al ejecutivo y pausa de 2 horas configurable."""
    token = await cabeceras(cliente, "ejecutivo1@pruebas.com")
    await crear_empresa(db, evento, 31)

    respuesta = await cliente.post(
        "/v1/chatbot/derivar",
        json={"motivo": "pide hablar con una persona", "ejecutivo_id": str(ejecutivo.id)},
        headers=token,
    )
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["derivado"] is True
    assert datos["pausa_horas"] == 2

    # El Admin cambia la pausa a 3 horas.
    token_admin = await cabeceras(cliente, "admin@pruebas.com")
    await cliente.put(
        "/v1/admin/chatbot/config", json={"pausa_derivacion_horas": 3}, headers=token_admin
    )
    respuesta = await cliente.post(
        "/v1/chatbot/derivar",
        json={"motivo": "otro caso", "ejecutivo_id": str(ejecutivo.id)},
        headers=token,
    )
    assert respuesta.json()["pausa_horas"] == 3


async def test_sync_devuelve_cambios_del_ejecutivo_y_plano_sin_clientes(
    cliente, db, evento, stands, ejecutivo, admin
):
    """RF-33 y docs/07: cartera propia, perfil IA y plano ocupado/libre sin datos del cliente."""
    from app.bootstrap import cargar_paquetes

    await cargar_paquetes(db, evento)
    empresa = await crear_empresa(db, evento, 32)
    empresa.propietario_id = ejecutivo.id
    await db.commit()

    # Estrategia propia del ejecutivo (RF-33).
    token = await cabeceras(cliente, "ejecutivo1@pruebas.com")
    await cliente.put(
        "/v1/perfil-ia/estrategia",
        json={"contenido": {"nivel_autonomia": "preparar", "tono": "cercano"}},
        headers=token,
    )

    respuesta = await cliente.get("/v1/sync", headers=token)
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert any(e["id"] == str(empresa.id) for e in datos["empresas"])
    assert datos["perfil_ia"][0]["contenido"]["tono"] == "cercano"
    assert len(datos["plano"]) >= 6
    assert set(datos["plano"][0]) == {"id", "codigo", "sector", "estado_web"}, (
        "sin datos del cliente"
    )
    assert any(p["nombre"] == "Oro" for p in datos["paquetes"])

    # Con «desde» futuro no hay cambios de cartera.
    futuro = (ahora() + timedelta(days=1)).isoformat()
    vacio = await cliente.get("/v1/sync", params={"desde": futuro}, headers=token)
    assert vacio.json()["empresas"] == []


async def test_agente_estrategia_base_y_revision_de_cartera(
    cliente, db, evento, stands, ejecutivo, admin
):
    """RF-58 y RF-60: lista base sin IA por empresa nueva y revisión con acción preparada."""
    empresa = await crear_empresa(db, evento, 33)
    empresa.propietario_id = ejecutivo.id
    await db.commit()
    token = await cabeceras(cliente, "ejecutivo1@pruebas.com")

    # Empresa nueva: tres acciones base, sin IA, idempotentes.
    respuesta = await cliente.post(f"/v1/agente/acciones/estrategia/{empresa.id}", headers=token)
    assert respuesta.status_code == 201, respuesta.text
    acciones = respuesta.json()["acciones_preparadas"]
    assert {a["tipo"] for a in acciones} == {
        "preparar_mensaje",
        "crear_tarea",
        "programar_seguimiento",
    }

    repetida = await cliente.post(f"/v1/agente/acciones/estrategia/{empresa.id}", headers=token)
    assert repetida.json()["acciones_preparadas"] == [], "la lista base no se duplica"

    # Revisión de cartera: la empresa sin seguimiento recibe invitación preparada (RF-60).
    revision = await cliente.post("/v1/agente/acciones/revision-cartera", headers=token)
    assert revision.status_code == 200
    datos = revision.json()
    assert datos["empresas_revisadas"] == 1
    assert any(a["tipo"] == "preparar_mensaje" for a in datos["acciones_preparadas"])

    # Bandeja, aprobar y ejecutar: una acción no se ejecuta dos veces (RNF-11).
    bandeja = await cliente.get("/v1/agente/acciones", headers=token)
    accion_id = next(a["id"] for a in bandeja.json() if a["estado"] == "propuesta")
    aprobada = await cliente.post(f"/v1/agente/acciones/{accion_id}/aprobar", headers=token)
    assert aprobada.json()["estado"] == "aprobada"
    ejecutada = await cliente.post(
        f"/v1/agente/acciones/{accion_id}/ejecutada",
        json={"resultado": "Invitación enviada por el ejecutivo"},
        headers=token,
    )
    assert ejecutada.json()["estado"] == "ejecutada"
    otra_vez = await cliente.post(
        f"/v1/agente/acciones/{accion_id}/ejecutada", json={}, headers=token
    )
    assert otra_vez.status_code == 409
    assert otra_vez.json()["codigo"] == "transicion_invalida"


async def test_agente_nivel_automatico_solo_aprueba_tareas_y_avisos(
    cliente, db, evento, ejecutivo, admin
):
    """docs/08 «Niveles»: en Automático solo tareas y avisos quedan aprobados."""
    empresa = await crear_empresa(db, evento, 34)
    empresa.propietario_id = ejecutivo.id
    await db.commit()
    token = await cabeceras(cliente, "ejecutivo1@pruebas.com")
    await cliente.put(
        "/v1/perfil-ia/estrategia",
        json={"contenido": {"nivel_autonomia": "automatico"}},
        headers=token,
    )
    respuesta = await cliente.post(f"/v1/agente/acciones/estrategia/{empresa.id}", headers=token)
    acciones = {a["tipo"]: a["estado"] for a in respuesta.json()["acciones_preparadas"]}
    assert acciones["crear_tarea"] == "aprobada", "las tareas sí"
    assert acciones["preparar_mensaje"] == "propuesta", "los mensajes no se aprueban solos"
    assert acciones["programar_seguimiento"] == "propuesta"


async def test_accion_fuera_de_catalogo_se_rechaza(db, evento, ejecutivo):
    """docs/08: catálogo cerrado de acciones."""
    import pytest

    from app.core.errors import APIError
    from app.modules.llm_router import service

    empresa = await crear_empresa(db, evento, 35)
    empresa.propietario_id = ejecutivo.id
    await db.commit()
    with pytest.raises(APIError) as e:
        await service._crear_accion(
            db,
            ejecutivo=ejecutivo,
            tipo="registrar_pago",
            empresa_id=empresa.id,
            contenido={},
            clave="mala-1",
            evento_id=evento.id,
        )
    assert e.value.codigo == "accion_fuera_de_catalogo"


async def test_notificaciones_comunicados_y_contador(
    cliente, db, evento, ejecutivo, otro_ejecutivo, admin
):
    """RF-27: alertas propias, marcar leídas y comunicados del Admin."""
    token_admin = await cabeceras(cliente, "admin@pruebas.com")
    respuesta = await cliente.post(
        "/v1/admin/comunicados",
        json={"titulo": "Reunión el lunes", "detalle": "A las 10:00", "destino": "todos"},
        headers=token_admin,
    )
    assert respuesta.status_code == 201
    assert respuesta.json()["destinatarios"] == 2

    token = await cabeceras(cliente, "ejecutivo1@pruebas.com")
    contador = await cliente.get("/v1/notificaciones/contador", headers=token)
    assert contador.json()["no_leidas"] >= 1

    notificaciones = await cliente.get("/v1/notificaciones?solo_no_leidas=true", headers=token)
    primera = notificaciones.json()[0]
    marcada = await cliente.post(f"/v1/notificaciones/{primera['id']}/leida", headers=token)
    assert marcada.json()["leida"] is True

    # Las notificaciones son privadas: otro ejecutivo no puede marcarlas.
    token_otro = await cabeceras(cliente, "ejecutivo2@pruebas.com")
    ajena = await cliente.post(f"/v1/notificaciones/{primera['id']}/leida", headers=token_otro)
    assert ajena.status_code == 404

    todas = await cliente.post("/v1/notificaciones/leer-todas", headers=token)
    assert todas.status_code == 200


async def test_conversaciones_solo_de_empresas_registradas_y_admin_auditado(
    cliente, db, evento, ejecutivo, otro_ejecutivo, admin
):
    """docs/08 «Privacidad y control»: chats personales no se suben; el Admin audita."""
    empresa = await crear_empresa(db, evento, 36)
    empresa.propietario_id = ejecutivo.id
    await db.commit()
    token = await cabeceras(cliente, "ejecutivo1@pruebas.com")

    respuesta = await cliente.post(
        "/v1/conversaciones",
        json={
            "conversaciones": [
                {
                    "empresa_id": str(empresa.id),
                    "direccion": "entrante",
                    "texto": "Hola, info del stand",
                    "fecha": ahora().isoformat(),
                    "respondido_por": "regla",
                },
                {
                    "empresa_id": None,
                    "direccion": "entrante",
                    "texto": "chat personal",
                    "fecha": ahora().isoformat(),
                    "respondido_por": "humano",
                },
            ]
        },
        headers=token,
    )
    assert respuesta.status_code == 201, respuesta.text
    datos = respuesta.json()
    assert datos["guardadas"] == 1
    assert len(datos["rechazadas"]) == 1
    assert "personales no se suben" in datos["rechazadas"][0]["motivo"]

    # Otro ejecutivo no puede subir conversaciones de esta empresa.
    token_otro = await cabeceras(cliente, "ejecutivo2@pruebas.com")
    ajena = await cliente.post(
        "/v1/conversaciones",
        json={
            "conversaciones": [
                {
                    "empresa_id": str(empresa.id),
                    "direccion": "saliente",
                    "texto": "intruso",
                    "fecha": ahora().isoformat(),
                    "respondido_por": "humano",
                }
            ]
        },
        headers=token_otro,
    )
    assert ajena.json()["guardadas"] == 0

    # El Admin las consulta y la consulta queda auditada.
    token_admin = await cabeceras(cliente, "admin@pruebas.com")
    listado = await cliente.get("/v1/conversaciones", headers=token_admin)
    assert listado.status_code == 200
    assert len(listado.json()) == 1
    from app.models.agente import Auditoria

    registro = await db.scalar(
        select(Auditoria).where(Auditoria.accion == "consultar_conversaciones")
    )
    assert registro is not None


async def test_conocimiento_oficial_y_proveedores(cliente, db, evento, admin, ejecutivo):
    """RF-10: el Admin publica conocimiento y define proveedores; las apps consumen."""
    token_admin = await cabeceras(cliente, "admin@pruebas.com")
    creado = await cliente.post(
        "/v1/admin/conocimiento",
        json={
            "titulo": "Estacionamiento",
            "texto": "Habrá parqueo para 400 vehículos.",
            "obligatorio": False,
        },
        headers=token_admin,
    )
    assert creado.status_code == 201

    token = await cabeceras(cliente, "ejecutivo1@pruebas.com")
    listado = await cliente.get("/v1/conocimiento", headers=token)
    assert any(c["titulo"] == "Estacionamiento" for c in listado.json())

    # Solo el Admin define proveedores permitidos.
    prohibido = await cliente.put(
        "/v1/admin/ia/proveedores", json={"permitidos": ["gemini"]}, headers=token
    )
    assert prohibido.status_code == 403

    definidos = await cliente.put(
        "/v1/admin/ia/proveedores",
        json={"permitidos": ["gemini", "groq"], "tope_llamadas_diarias_ejecutivo": 30},
        headers=token_admin,
    )
    assert definidos.status_code == 200
    assert definidos.json()["permitidos"] == ["gemini", "groq"]

    invalido = await cliente.put(
        "/v1/admin/ia/proveedores", json={"permitidos": ["chatgpt-ilegal"]}, headers=token_admin
    )
    assert invalido.status_code == 422


async def test_turnstile_y_tasa_en_rutas_publicas(cliente, db, evento, monkeypatch):
    """docs/05 §1.3 y T4: Turnstile desactivado en pruebas; la tasa por IP sí aplica."""
    from app.core import config as ajustes_config

    ajustes_config.get_settings.cache_clear()

    # Sin secreto configurado, el captcha no se exige (docs/14 T4).
    respuesta = await cliente.post(
        "/v1/public/contactos",
        json={"empresa": "Sin Captcha S.R.L.", "pais": "Bolivia", "whatsapp": "+591 750 00 001"},
    )
    assert respuesta.status_code in (201, 409), respuesta.text

    # Con Turnstile activo y secreto, un token inválido se rechaza.
    monkeypatch.setenv("TURNSTILE_SECRET", "secreto-de-prueba")
    monkeypatch.setenv("TURNSTILE_ACTIVO", "true")
    ajustes_config.get_settings.cache_clear()
    sin_token = await cliente.post(
        "/v1/public/contactos",
        json={"empresa": "Con Captcha S.R.L.", "pais": "Bolivia", "whatsapp": "+591 750 00 002"},
    )
    assert sin_token.status_code == 422
    assert sin_token.json()["codigo"] == "captcha_requerido"


async def test_contrato_modelo_y_qr_por_enlaces_temporales(
    cliente, db, evento, stands, ejecutivo, admin
):
    """RF-52 y RF-56: los enlaces que entrega el ChatBot se resuelven en la ruta pública."""
    from app.core.almacenamiento import guardar_archivo

    _empresa, operacion = await _reserva_bloqueada(db, evento, stands, admin, ejecutivo, 5)
    token = await cabeceras(cliente, "ejecutivo1@pruebas.com")

    archivo = await guardar_archivo(
        db, nombre="qr.png", mime="image/png", contenido=b"\x89PNG falso"
    )
    cuenta = CuentaPago(
        evento_id=evento.id,
        banco="Banco con QR",
        titular="EMC",
        numero="999",
        tipo_cuenta="Corriente",
        moneda="USD",
        imagen_qr=archivo.id,
        activa=True,
    )
    db.add(cuenta)
    await db.commit()

    respuesta = await cliente.post(
        "/v1/chatbot/pago",
        json={"codigo": operacion.codigo, "telefono": "+59173000005", "forma_pago": "contado"},
        headers=token,
    )
    datos = respuesta.json()
    assert datos["enlace_qr"] is not None
    assert datos["enlace_modelo_contrato"] is None, (
        "sin plantilla de contrato publicada no hay enlace"
    )

    # El enlace temporal del QR se resuelve en la ruta pública.
    resuelto = await cliente.get(datos["enlace_qr"])
    assert resuelto.status_code == 200
    assert resuelto.json()["tipo"] == "qr"
