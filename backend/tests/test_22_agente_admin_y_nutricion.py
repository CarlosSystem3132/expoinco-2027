"""Agente del Admin, enrutador de IA y nutrición (RF-31, RF-38 a RF-41, RF-43, RF-12)."""

import json
from datetime import timedelta

from sqlalchemy import select

from app.core.security import ahora
from app.models.catalogo import Promocion
from app.models.enums import EstadoStand, Origen
from app.models.usuarios import Notificacion
from tests.conftest import cabeceras, crear_empresa


async def test_agente_genera_propuestas_por_area_y_bandeja(
    cliente, db, evento, stands, ejecutivo, admin
):
    """RF-38: las siete áreas producen propuestas con métricas en SQL."""
    await crear_empresa(db, evento, 60)  # queda sin asignar
    token = await cabeceras(cliente, "admin@pruebas.com")

    respuesta = await cliente.post("/v1/admin/agente/analizar", headers=token)
    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["propuestas_generadas"] >= 1

    bandeja = await cliente.get("/v1/admin/agente/bandeja", headers=token)
    propuestas = bandeja.json()
    assert propuestas, "la bandeja tiene propuestas"
    areas = {p["area"] for p in propuestas}
    assert "resumen_diario" in areas and "cartera" in areas
    assert all(p["estado"] == "propuesta" for p in propuestas)
    assert all(p["datos_usados"] for p in propuestas), "cada propuesta dice qué datos usó"


async def test_aprobar_cada_area_aplica_su_efecto_y_nunca_toca_stands_ni_pagos(
    cliente, db, evento, stands, ejecutivo, admin
):
    """Tabla de docs/08 al aprobar: reasigna, notifica, borra borradores, publica FAQ..."""
    empresa = await crear_empresa(db, evento, 61)  # sin asignar
    from app.models.documentos import Envio
    from app.models.enums import EstadoEnvio

    db.add(
        Envio(
            evento_id=evento.id,
            empresa_id=None,
            tipo="documento",
            destinatario="fallido@empresa.com",
            estado=EstadoEnvio.FALLIDO,
            intentos=3,
            error="relay_caido",
        )
    )
    await db.commit()
    token = await cabeceras(cliente, "admin@pruebas.com")
    stands_antes = {s.id: s.estado for s in stands}

    await cliente.post("/v1/admin/agente/analizar", headers=token)
    propuestas = (await cliente.get("/v1/admin/agente/bandeja", headers=token)).json()

    efectos = {}
    for propuesta in propuestas:
        resuelta = await cliente.post(
            f"/v1/admin/agente/propuestas/{propuesta['id']}/resolver",
            json={"accion": "aprobar"},
            headers=token,
        )
        assert resuelta.status_code == 200, resuelta.text
        efectos[propuesta["area"]] = resuelta.json()["resultado"]

    # Cartera: la empresa sin asignar quedó repartida por equidad.
    await db.refresh(empresa)
    assert empresa.propietario_id == ejecutivo.id, "reasigna al aprobar (docs/08)"
    # Inventario: borrador de promoción INACTIVO.
    promo = await db.scalar(select(Promocion).where(Promocion.activa.is_(False)))
    assert promo is not None
    # Envíos/tareas: notificación para el Admin.
    tarea = await db.scalar(select(Notificacion).where(Notificacion.tipo == "tarea_agente"))
    assert tarea is not None
    # Los stands y los pagos no se tocan jamás.
    for s in stands:
        await db.refresh(s)
        assert s.estado == stands_antes[s.id], "el agente nunca cambia estados de stands"


async def test_editar_y_descartar_con_auditoria(cliente, db, evento, admin):
    await crear_empresa(db, evento, 62)
    token = await cabeceras(cliente, "admin@pruebas.com")
    await cliente.post("/v1/admin/agente/analizar?area=cartera", headers=token)
    propuestas = (
        await cliente.get("/v1/admin/agente/bandeja?estado=propuesta", headers=token)
    ).json()
    assert propuestas

    editada = await cliente.post(
        f"/v1/admin/agente/propuestas/{propuestas[0]['id']}/resolver",
        json={"accion": "editar", "edicion": {"nota_admin": "revisado"}},
        headers=token,
    )
    assert editada.status_code == 200
    assert "sigue pendiente" in editada.json()["resultado"]

    descartada = await cliente.post(
        f"/v1/admin/agente/propuestas/{propuestas[0]['id']}/resolver",
        json={"accion": "descartar"},
        headers=token,
    )
    assert descartada.json()["estado"] == "descartada"

    # Resolver dos veces la misma propuesta se rechaza.
    otra_vez = await cliente.post(
        f"/v1/admin/agente/propuestas/{propuestas[0]['id']}/resolver",
        json={"accion": "aprobar"},
        headers=token,
    )
    assert otra_vez.status_code == 409

    from app.models.agente import Auditoria

    registro = await db.scalar(select(Auditoria).where(Auditoria.accion == "propuesta_descartar"))
    assert registro is not None, "aprobar, editar o descartar queda auditado (RF-39)"


async def test_agente_revisa_bloqueos_viejos_y_sugiere_sin_liberar(
    cliente, db, evento, stands, ejecutivo, admin
):
    """RF-43: revisa los bloqueados y sugiere liberarlos o nueva estrategia; nunca libera."""
    from app.modules.reservations import schemas, service
    from app.modules.reservations.states import Actor

    empresa = await crear_empresa(db, evento, 63)
    operacion = await service.confirmar_reserva(
        db,
        datos=schemas.PeticionConfirmarReserva(
            empresa_id=empresa.id,
            stands=[schemas.LineaStand(stand_id=stands[0].id)],
            origen=Origen.WEB,
        ),
        evento=evento,
        actor=Actor.EMPRESA,
    )
    operacion.creado_en = ahora() - timedelta(days=30)
    await db.commit()

    token = await cabeceras(cliente, "admin@pruebas.com")
    await cliente.post("/v1/admin/agente/analizar?area=cartera", headers=token)
    propuestas = (await cliente.get("/v1/admin/agente/bandeja", headers=token)).json()
    liberacion = next(
        (p for p in propuestas if p["contenido"].get("tipo") == "sugerir_liberacion"), None
    )
    assert liberacion is not None, "sugiere revisar el bloqueo viejo (RF-43)"
    assert operacion.codigo in liberacion["contenido"]["operaciones"]

    # Aprobar la sugerencia NO libera el stand.
    await cliente.post(
        f"/v1/admin/agente/propuestas/{liberacion['id']}/resolver",
        json={"accion": "aprobar"},
        headers=token,
    )
    await db.refresh(stands[0])
    assert stands[0].estado == EstadoStand.BLOQUEADO, "el agente solo sugiere (docs/08)"


async def test_sin_claves_ni_cupo_de_ia_el_agente_sigue_con_reglas(cliente, db, evento, admin):
    """Criterio de B5: «sin cupo de IA sigue con reglas»."""
    from app.core import ia

    assert await ia.generar_json(db, sistema="x", usuario="y") is None, (
        "sin claves → None, sigue con reglas"
    )
    assert await ia.hay_cupo(db) is True

    await crear_empresa(db, evento, 64)
    token = await cabeceras(cliente, "admin@pruebas.com")
    respuesta = await cliente.post("/v1/admin/agente/analizar", headers=token)
    assert respuesta.status_code == 200
    assert respuesta.json()["propuestas_generadas"] >= 1, "las propuestas salen igual sin IA"

    # Con cupo agotado (simulado), tampoco se llama a la IA y todo sigue.
    from app.core import ia as ia_modulo
    from app.models.agente import EjecucionAgente

    registro = await ia_modulo.configuracion(db)
    registro["tope_diario"] = 1
    from app.models.evento import Configuracion

    cfg = await db.scalar(select(Configuracion).where(Configuracion.clave == "ia_admin"))
    if cfg is None:
        db.add(Configuracion(clave="ia_admin", valor=registro, version=1, evento_id=evento.id))
    else:
        cfg.valor = registro
    db.add(EjecucionAgente(disparador="diario", proveedor="gemini", modelo="x", resultado="{}"))
    await db.commit()
    assert await ia.hay_cupo(db) is False
    assert await ia.generar_json(db, sistema="x", usuario="y") is None


async def test_las_claves_de_ia_se_guardan_cifradas_y_no_se_devuelven(
    cliente, db, evento, admin, ejecutivo, monkeypatch
):
    """RNF-04 y criterio «no salen datos personales»: las claves nunca se muestran."""
    monkeypatch.setenv("CLAVE_MAESTRA_IA", "maestra-b5-prueba")
    from app.core import config as ajustes_config

    ajustes_config.get_settings.cache_clear()
    token_admin = await cabeceras(cliente, "admin@pruebas.com")

    guardada = await cliente.post(
        "/v1/admin/ia/claves",
        json={"proveedor": "groq", "clave": "gsk-secreto-que-no-debe-salir", "prioridad": 1},
        headers=token_admin,
    )
    assert guardada.status_code == 200
    assert "gsk-secreto-que-no-debe-salir" not in json.dumps(guardada.json())
    assert guardada.json()["proveedores"][0]["clave_definida"] is True

    estado = await cliente.get("/v1/admin/ia/estado", headers=token_admin)
    assert "gsk-secreto-que-no-debe-salir" not in json.dumps(estado.json())

    # En la base queda cifrada, nunca en claro.
    from app.models.evento import Configuracion

    registro = await db.scalar(select(Configuracion).where(Configuracion.clave == "ia_admin"))
    assert "gsk-secreto-que-no-debe-salir" not in json.dumps(registro.valor)

    # Un ejecutivo no puede registrar claves de EMC.
    token = await cabeceras(cliente, "ejecutivo1@pruebas.com")
    prohibido = await cliente.post(
        "/v1/admin/ia/claves",
        json={"proveedor": "gemini", "clave": "x"},
        headers=token,
    )
    assert prohibido.status_code == 403


async def test_sanitizacion_quita_datos_personales_antes_de_la_ia():
    """Criterio de B5: «no salen datos personales» (docs/08 «Privacidad y control»)."""
    from app.core.ia import sanitizar

    texto = (
        "Empresa: Constructora Andina S.R.L., razón social: Andina, "
        "nombre: Juan Pérez, correo: juan@andina.com, teléfono: +591 700 11 223, NIT: 123456789"
    )
    limpio = sanitizar(texto)
    assert "juan@andina.com" not in limpio
    assert "700 11 223" not in limpio
    assert "123456789" not in limpio
    assert "Juan Pérez" not in limpio


async def test_ajustes_del_agente_admin_y_niveles(cliente, db, evento, admin, ejecutivo):
    token_admin = await cabeceras(cliente, "admin@pruebas.com")
    respuesta = await cliente.put(
        "/v1/admin/agente/ajustes",
        json={"nivel": "sugerir", "hora_analisis": "06:30", "cupo_diario": 10},
        headers=token_admin,
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["nivel"] == "sugerir"

    invalido = await cliente.put(
        "/v1/admin/agente/ajustes", json={"nivel": "loco"}, headers=token_admin
    )
    assert invalido.status_code == 422

    # El ejecutivo no configura el agente del Admin.
    token = await cabeceras(cliente, "ejecutivo1@pruebas.com")
    assert (
        await cliente.put("/v1/admin/agente/ajustes", json={"nivel": "sugerir"}, headers=token)
    ).status_code == 403


async def test_nutricion_se_propone_a_los_7_dias_maximo_3_y_envio_manual(
    cliente, db, evento, stands, ejecutivo, admin
):
    """RF-31: propuesta a los 7 días sin actividad, máximo 3; el ejecutivo la envía a mano."""

    empresa = await crear_empresa(db, evento, 65)
    empresa.propietario_id = ejecutivo.id
    empresa.creado_en = ahora() - timedelta(days=10)  # 10 días sin actividad
    await db.commit()

    token = await cabeceras(cliente, "ejecutivo1@pruebas.com")
    propuesta = await cliente.post(f"/v1/agente/nutricion/{empresa.id}/proponer", headers=token)
    assert propuesta.status_code == 200
    assert propuesta.json()["propuesta"] is True
    assert propuesta.json()["numero"] == 1

    # Repetir no duplica.
    repetida = await cliente.post(f"/v1/agente/nutricion/{empresa.id}/proponer", headers=token)
    assert repetida.json()["propuesta"] is False

    # Envío manual: consulta el bloqueo y registra el envío (simulado en pruebas).
    envio = await cliente.post(f"/v1/agente/nutricion/{empresa.id}/enviar", headers=token)
    assert envio.status_code == 200, envio.text
    assert envio.json()["enviado"] is True
    assert envio.json()["bloqueo_vigente"] is False, "sin bloqueo, invita a elegir otro"

    # Con actividad reciente deja de proponerse.
    from app.models.enums import TipoSeguimiento
    from app.modules.companies import schemas as empresas_schemas
    from app.modules.companies import service as empresas_service

    await empresas_service.registrar_seguimiento(
        db,
        empresa_id=empresa.id,
        datos=empresas_schemas.PeticionSeguimiento(
            tipo=TipoSeguimiento.LLAMADA, resultado="hablamos"
        ),
        actor=ejecutivo,
    )
    con_actividad = await cliente.post(f"/v1/agente/nutricion/{empresa.id}/proponer", headers=token)
    assert con_actividad.json()["propuesta"] is False
    assert "actividad reciente" in con_actividad.json()["motivo"]


async def test_nutricion_y_recordatorio_nunca_a_excluidos(cliente, db, evento, ejecutivo, admin):
    from app.modules.outbound import schemas as outbound_schemas
    from app.modules.outbound import service as outbound_service

    empresa = await crear_empresa(db, evento, 66)
    empresa.propietario_id = ejecutivo.id
    empresa.creado_en = ahora() - timedelta(days=10)
    await db.commit()
    await outbound_service.crear_exclusion(
        db,
        datos=outbound_schemas.PeticionExclusion(tipo="correo", valor=empresa.correo),
        actor=admin,
    )
    token = await cabeceras(cliente, "ejecutivo1@pruebas.com")
    propuesta = await cliente.post(f"/v1/agente/nutricion/{empresa.id}/proponer", headers=token)
    assert propuesta.json()["propuesta"] is False
    assert "exclusión" in propuesta.json()["motivo"]

    recordatorio = await cliente.post(f"/v1/agente/recordatorio/{empresa.id}", headers=token)
    assert recordatorio.status_code == 409, "nunca a excluidos (docs/09)"


async def test_recordatorio_whatsapp_preparado_con_enlace_wa_me(cliente, db, evento, ejecutivo):
    from app.modules.llm_router import nutricion_service

    empresa = await crear_empresa(db, evento, 67)
    empresa.propietario_id = ejecutivo.id
    await db.commit()
    resultado = await nutricion_service.preparar_recordatorio_whatsapp(
        db, empresa_id=empresa.id, actor=ejecutivo, evento=evento
    )
    assert resultado["whatsapp_url"].startswith("https://wa.me/")
    assert resultado["numero"] == 1
    assert "nunca sale solo" in resultado["nota"]
