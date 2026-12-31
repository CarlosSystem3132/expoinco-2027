"""Flujos de la web probados contra la API, sin interfaz (docs/05 §1 a §3).

Criterio de aceptación de B4: «Flujos 05 §1 a §4 probados contra la API, sin interfaz».
Aquí: reserva desde el plano (§1), botón flotante (§2) y chat web (§3), por HTTP.
"""

from sqlalchemy import select

from app.models.enums import EstadoStand
from app.models.usuarios import Notificacion
from tests.conftest import cabeceras


def _formulario(stands_ids, **extra):
    base = {
        "empresa": "Constructora Web S.R.L.",
        "contacto_nombre": "Ana Quispe",
        "correo": "compras@constructoraweb.com",
        "pais": "Bolivia",
        "whatsapp": "+591 700 55 661",
        "stands": [{"stand_id": str(i)} for i in stands_ids],
    }
    base.update(extra)
    return base


async def test_flujo_1_reserva_web_completa_por_la_api(
    cliente, db, evento, stands, ejecutivo, admin
):
    """docs/05 §1 paso a paso por HTTP: retener, confirmar, constancia, aviso y wa.me."""
    # 1. La empresa retiene los stands mientras llena el formulario (§1.2).
    libre1, libre2 = stands[0], stands[1]
    respuesta = await cliente.post(
        "/v1/public/retenciones",
        json={"stands": [str(libre1.id), str(libre2.id)], "token_sesion": "sesion-web-b4"},
    )
    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["minutos"] == 10

    # 2. Confirmar la reserva con el formulario (§1.5): duplicados, vinculación y Bloqueado.
    respuesta = await cliente.post(
        "/v1/public/reservas",
        json=_formulario(
            [libre1.id, libre2.id],
            token_sesion="sesion-web-b4",
            correo="reserva@constructoraweb.com",
        ),
    )
    assert respuesta.status_code == 201, respuesta.text
    datos = respuesta.json()
    assert datos["codigo"].startswith("OP-")
    assert datos["stands"] == [libre1.codigo, libre2.codigo]
    assert datos["estado_web"] == "reservado"
    assert datos["empresa_creada"] is True
    assert datos["ejecutivo"]["whatsapp"] == ejecutivo.whatsapp
    assert datos["confirmacion_enviada"] is True, "confirmación por correo (§1.6)"

    # 3. wa.me del ejecutivo asignado con el texto de §1.8 (RF-15).
    assert datos["whatsapp_url"].startswith("https://wa.me/59170000002?text=")
    assert f"código {datos['codigo']}" in datos["texto_whatsapp"]
    assert "Constructora Web S.R.L." in datos["texto_whatsapp"]
    assert datos["texto_boton_abrir_whatsapp"] == "Abrir WhatsApp"

    # 4. La retención se liberó y los stands quedaron Bloqueados de verdad.
    await db.refresh(libre1)
    assert libre1.estado == EstadoStand.BLOQUEADO

    # 5. El ejecutivo recibió el aviso con los datos de la empresa (§1.6).
    aviso = await db.scalar(
        select(Notificacion).where(
            Notificacion.usuario_id == ejecutivo.id, Notificacion.tipo == "reserva_web"
        )
    )
    assert aviso is not None and datos["codigo"] in aviso.detalle

    # 6. Quedó registrada la constancia como seguimiento de la empresa.
    token = await cabeceras(cliente, "ejecutivo1@pruebas.com")
    ficha = await cliente.get(f"/v1/empresas/{datos['empresa_id']}", headers=token)
    tipos = [s["tipo"] for s in ficha.json()["seguimiento"]]
    assert "constancia" in tipos


async def test_flujo_1_duplicado_vincula_y_conserva_al_ejecutivo(
    cliente, db, evento, stands, ejecutivo, admin
):
    """Reserva de una empresa existente: se vincula sin crear otra (docs/07)."""
    from app.modules.companies import schemas as empresas_schemas
    from app.modules.companies import service as empresas_service

    existente = await empresas_service.crear_empresa(
        db,
        datos=empresas_schemas.PeticionCrearEmpresa(
            razon_social="Existente S.R.L.",
            correo="existente@empresa.com",
            whatsapp="+59170088776",
            pais="Bolivia",
            ejecutivo_id=ejecutivo.id,
        ),
        evento=evento,
        actor=admin,
    )
    respuesta = await cliente.post(
        "/v1/public/reservas",
        json=_formulario(
            [stands[2].id],
            empresa="Existente S.R.L.",
            correo="existente@empresa.com",
            whatsapp="+591 700 88 776",
        ),
    )
    assert respuesta.status_code == 201, respuesta.text
    assert respuesta.json()["empresa_id"] == str(existente.id)
    assert respuesta.json()["empresa_creada"] is False


async def test_flujo_1_por_paquete_exige_la_cantidad_exacta(
    cliente, db, evento, stands, paquetes, ejecutivo
):
    """Por paquete, la cantidad de stands es exacta (docs/07)."""
    diamante = paquetes["Diamante"]
    respuesta = await cliente.post(
        "/v1/public/reservas",
        json=_formulario(
            [stands[3].id],
            stands=[{"stand_id": str(stands[3].id), "paquete_id": str(diamante.id)}],
        ),
    )
    assert respuesta.status_code == 422, respuesta.text
    assert respuesta.json()["codigo"] == "cantidad_de_stands_invalida"


async def test_flujo_1_idempotency_key_repite_sin_duplicar(cliente, db, evento, stands, ejecutivo):
    """RNF-02: reintentos sin duplicados con Idempotency-Key."""
    cabecera = {"Idempotency-Key": "intento-unico-b4-1"}
    primera = await cliente.post(
        "/v1/public/reservas",
        json=_formulario([stands[4].id], correo="idem@web.com", whatsapp="+59170099887"),
        headers=cabecera,
    )
    segunda = await cliente.post(
        "/v1/public/reservas",
        json=_formulario([stands[4].id], correo="idem@web.com", whatsapp="+59170099887"),
        headers=cabecera,
    )
    assert primera.status_code == 201
    assert segunda.status_code == 201
    assert primera.json()["codigo"] == segunda.json()["codigo"], "el reintento no duplica nada"


async def test_flujo_2_boton_flotante_devuelve_wa_me_del_asignado(cliente, db, evento, ejecutivo):
    """docs/05 §2 y RF-15: formulario con consulta → wa.me del ejecutivo, con referencia."""
    respuesta = await cliente.post(
        "/v1/public/contactos",
        json={
            "empresa": "Consulta Flotante S.R.L.",
            "contacto_nombre": "Luis",
            "correo": "luis@flotante.com",
            "pais": "Bolivia",
            "whatsapp": "+591 711 22 334",
            "consulta": "Quiero información de precios",
            "origen": "whatsapp_web",
        },
    )
    assert respuesta.status_code == 201, respuesta.text
    datos = respuesta.json()
    assert datos["empresa_creada"] is True
    assert datos["origen"] == "whatsapp_web"
    assert datos["referencia"].startswith("REF-")
    assert datos["whatsapp_url"].startswith("https://wa.me/59170000002?text=")
    assert "Quiero información de precios" in datos["texto_whatsapp"]
    assert datos["texto_boton_abrir_whatsapp"] == "Abrir WhatsApp"

    aviso = await db.scalar(select(Notificacion).where(Notificacion.tipo == "contacto_web"))
    assert aviso is not None

    # Repetir el mismo formulario vincula la empresa existente, no crea otra.
    repetida = await cliente.post(
        "/v1/public/contactos",
        json={
            "empresa": "Consulta Flotante S.R.L.",
            "correo": "luis@flotante.com",
            "pais": "Bolivia",
            "whatsapp": "+591 711 22 334",
            "consulta": "Segunda consulta",
            "origen": "whatsapp_web",
        },
    )
    assert repetida.json()["empresa_creada"] is False
    assert repetida.json()["empresa_id"] == datos["empresa_id"]


async def test_flujo_3_chat_web_responde_desde_faq_y_sin_coincidencia_deriva(
    cliente, db, evento, ejecutivo
):
    """docs/05 §3 y RF-16: responde de las FAQ; sin coincidencia, mensaje fijo y formulario."""
    # El sistema real carga las FAQ iniciales en el arranque (docs/11 §11.5).
    from app.bootstrap import cargar_faq

    await cargar_faq(db, evento)
    await db.commit()

    # Con coincidencia (la FAQ inicial responde el precio).
    respuesta = await cliente.post("/v1/public/chat", json={"mensaje": "¿Cuánto cuesta un stand?"})
    assert respuesta.status_code == 200, respuesta.text
    datos = respuesta.json()
    assert datos["coincide"] is True
    assert "98 USD" in datos["respuesta"]
    assert datos["derivada"] is False

    # Sin coincidencia: mensaje fijo + ofrecimiento de formulario.
    respuesta = await cliente.post(
        "/v1/public/chat",
        json={"mensaje": "¿Tienen estacionamiento para bicicletas eléctricas de carga?"},
    )
    datos = respuesta.json()
    assert datos["coincide"] is False
    assert datos["derivada"] is True
    assert "ejecutivo te contactará" in datos["respuesta"]
    assert datos["ofrecer_formulario"] is True

    # La conversación quedó guardada con intención y derivación (RF-09).
    from app.models.documentos import ChatWeb

    chats = (await db.scalars(select(ChatWeb))).all()
    assert len(chats) >= 2
    assert any(c.derivada for c in chats)

    # El formulario corto del chat (origen chat) devuelve el wa.me del asignado.
    respuesta = await cliente.post(
        "/v1/public/contactos",
        json={
            "empresa": "Desde el Chat S.R.L.",
            "pais": "Bolivia",
            "whatsapp": "+591 722 33 445",
            "consulta": "Vi el chat y quiero que me contacten",
            "origen": "chat",
        },
    )
    assert respuesta.status_code == 201
    assert respuesta.json()["origen"] == "chat"
    assert respuesta.json()["whatsapp_url"].startswith("https://wa.me/59170000002")


async def test_chat_web_configurable_e_historial_para_el_admin(cliente, db, evento, admin):
    """RF-09: configuración del chat e historial consultable."""
    token = await cabeceras(cliente, "admin@pruebas.com")
    respuesta = await cliente.put(
        "/v1/admin/chat/config",
        json={"mensaje_sin_coincidencia": "Escríbanos y le respondemos pronto."},
        headers=token,
    )
    assert respuesta.status_code == 200

    sin_coincidencia = await cliente.post(
        "/v1/public/chat", json={"mensaje": "xyzabc123 sin relacion conocida"}
    )
    assert sin_coincidencia.json()["respuesta"] == "Escríbanos y le respondemos pronto."

    historial = await cliente.get("/v1/admin/chats", headers=token)
    assert historial.status_code == 200
    assert len(historial.json()) >= 1
    primero = historial.json()[0]
    assert set(primero) >= {"id", "fecha", "intencion", "derivada", "mensajes"}


async def test_faq_crud_probar_y_publica(cliente, db, evento, admin):
    """RF-09 y RF-16: gestión del Admin, «probar» y consulta pública."""
    token = await cabeceras(cliente, "admin@pruebas.com")
    creada = await cliente.post(
        "/v1/admin/faq",
        json={
            "pregunta": "¿Habrá patio de comidas?",
            "respuesta": "Sí, con oferta gastronómica local durante los tres días.",
            "palabras_clave": "comida,comer,patio,gastronomia",
        },
        headers=token,
    )
    assert creada.status_code == 201, creada.text
    faq_id = creada.json()["id"]

    probada = await cliente.post(
        "/v1/admin/faq/probar", json={"pregunta": "¿Dónde puedo comer?"}, headers=token
    )
    assert probada.status_code == 200
    assert probada.json()["coincide"] is True
    assert probada.json()["faq_id"] == faq_id

    publica = await cliente.get("/v1/public/faq")
    assert publica.status_code == 200
    assert any(f["pregunta"] == "¿Habrá patio de comidas?" for f in publica.json())

    # Desactivarla la retira del chat público.
    await cliente.post(f"/v1/admin/faq/{faq_id}/activacion?activa=false", headers=token)
    publica = await cliente.get("/v1/public/faq")
    assert all(f["id"] != faq_id for f in publica.json())


async def test_retencion_publica_se_libera_por_token(cliente, db, evento, stands):
    """docs/05 §1.4: cancelar el formulario libera los stands de inmediato."""

    respuesta = await cliente.post(
        "/v1/public/retenciones",
        json={"stands": [str(stands[5].id)], "token_sesion": "token…b4"},
    )
    assert respuesta.status_code == 200
    respuesta = await cliente.delete("/v1/public/retenciones/token…b4")
    assert respuesta.status_code == 200
    assert respuesta.json()["liberadas"] == 1
    assert stands[5].id not in (
        await __import__(
            "app.modules.reservations.service", fromlist=["stands_retenidos"]
        ).stands_retenidos(db, evento_id=evento.id)
    )
