"""Regresiones de las fases de interfaces W2 a W4.

Cada prueba fija un error real detectado por los humos de aceptación del panel y del
sitio público (docs/15, entradas 15 a 17). Sin estas pruebas, un cambio futuro podría
reintroducirlos en silencio. Cubren RF-04, RF-45 a RF-48, RF-02, RF-12, RF-14 y RF-51.
"""
from decimal import Decimal

import pytest
from httpx import AsyncClient

from app.core.errors import APIError
from app.models.enums import Origen
from app.modules.reservations import (
    excepciones_service,
    pagos_schemas,
    pagos_service,
    schemas,
    service,
)
from tests.conftest import cabeceras, crear_empresa

# ------------------------------------------------------------------------- utilidades


async def _venta(db, evento, ejecutivo, empresa, stands, lineas_extra=None):
    """Inicia una venta directa del ejecutivo sobre los stands dados."""
    lineas = [
        schemas.LineaStand(stand_id=stand.id, paquete_id=paquete_id) for stand, paquete_id in stands
    ]
    if lineas_extra:
        lineas.extend(lineas_extra)
    return await service.iniciar_negociacion(
        db,
        datos=schemas.PeticionIniciarNegociacion(
            empresa_id=empresa.id, stands=lineas, origen=Origen.LOCAL, forma_pago="contado"
        ),
        evento=evento,
        usuario=ejecutivo,
    )


async def _pago(db, evento, ejecutivo, operacion, monto, numero):
    return await pagos_service.registrar_pago(
        db,
        operacion_id=operacion.id,
        datos=pagos_schemas.PeticionRegistrarPago(monto=Decimal(monto), numero_transaccion=numero),
        actor=ejecutivo,
        evento=evento,
    )


# ------------------------------------------------- RF-48: cambio de stand y respuesta


async def test_cambiar_stand_devuelve_la_linea_nueva_con_su_codigo(
    cliente: AsyncClient, db, evento, admin, ejecutivo, stands
):
    """Tras cambiar el stand, la respuesta incluye la línea nueva y los códigos (W2.3, W2.4)."""
    empresa = await crear_empresa(db, evento, 1)
    operacion = await _venta(db, evento, ejecutivo, empresa, [(stands[0], None)])
    cab = await cabeceras(cliente, "admin@pruebas.com")

    respuesta = await cliente.post(
        f"/v1/operaciones/{operacion.id}/cambiar-stand",
        json={
            "stand_actual_id": str(stands[0].id),
            "stand_nuevo_id": str(stands[1].id),
            "motivo": "prefiere pasillo",
        },
        headers=cab,
    )
    assert respuesta.status_code == 200, respuesta.text
    lineas = respuesta.json()["stands"]
    activas = [linea for linea in lineas if linea["activo"]]
    inactivas = [linea for linea in lineas if not linea["activo"]]
    assert [linea["codigo"] for linea in activas] == ["S02"], "la línea nueva llega con código"
    assert [linea["codigo"] for linea in inactivas] == ["S01"], "la retirada queda inactiva"


async def test_extender_negociacion_funciona_con_fechas_de_sqlite(db, evento, ejecutivo, stands):
    """Sin normalizar a UTC, extender comparaba fechas ingenuas con conscientes (W2.2)."""
    empresa = await crear_empresa(db, evento, 2)
    operacion = await _venta(db, evento, ejecutivo, empresa, [(stands[2], None)])
    extendida = await service.extender_negociacion(
        db, operacion_id=operacion.id, usuario=ejecutivo, motivo="pidió plazo"
    )
    assert extendida.extensiones == 1
    assert extendida.vence_en is not None and extendida.vence_en.tzinfo is not None


# ------------------------------------------- RF-05 y RF-48: precio de paquete familiar


async def test_paquete_familiar_se_paga_una_sola_vez(db, evento, ejecutivo, stands, paquetes):
    """Platino con 2 stands cuesta 2.850 una vez (docs/07; error detectado por el humo W4)."""
    empresa = await crear_empresa(db, evento, 3)
    platino = paquetes["Platino"]
    operacion = await _venta(
        db, evento, ejecutivo, empresa,
        [(stands[0], platino.id), (stands[1], platino.id)],
    )
    assert operacion.total == Decimal("2850.00"), "el paquete incluye sus stands: no se suma"
    grupos = {linea.grupo_paquete for linea in operacion.stands}
    assert len(grupos) == 1 and None not in grupos, "las líneas del grupo comparten grupo_paquete"
    assert sum(linea.precio_aplicado for linea in operacion.stands) == Decimal("2850.00")


async def test_cambiar_stand_de_linea_familiar_conserva_el_precio(
    db, evento, ejecutivo, stands, paquetes
):
    """Cambiar un stand del grupo Platino no duplica ni altera el precio del paquete."""
    empresa = await crear_empresa(db, evento, 4)
    platino = paquetes["Platino"]
    operacion = await _venta(
        db, evento, ejecutivo, empresa,
        [(stands[0], platino.id), (stands[1], platino.id)],
    )
    resultado = await excepciones_service.cambiar_stand(
        db,
        operacion_id=operacion.id,
        stand_actual_id=stands[1].id,
        stand_nuevo_id=stands[2].id,
        motivo="ubicación",
        actor=ejecutivo,
        evento=evento,
    )
    assert resultado.total == Decimal("2850.00"), "el grupo conserva su precio"


async def test_cancelacion_parcial_reparte_el_paquete_destino(
    db, evento, ejecutivo, stands, paquetes
):
    """Diamante sin un stand: los dos restantes pasan a Platino, 2.850 repartido (docs/07)."""
    empresa = await crear_empresa(db, evento, 5)
    diamante = paquetes["Diamante"]
    operacion = await _venta(
        db, evento, ejecutivo, empresa,
        [(stands[0], diamante.id), (stands[1], diamante.id), (stands[2], diamante.id)],
    )
    assert operacion.total == Decimal("3800.00")
    resultado = await excepciones_service.cancelacion_parcial(
        db,
        operacion_id=operacion.id,
        stands_retirar=[stands[2].id],
        paquete_destino_id=None,
        motivo="reduce espacio",
        actor=ejecutivo,
        evento=evento,
    )
    assert resultado.subtotal == Decimal("2850.00")
    activas = [linea for linea in resultado.stands if linea.activo]
    assert {linea.precio_aplicado for linea in activas} == {Decimal("1425.00")}
    assert len({linea.grupo_paquete for linea in activas}) == 1, "grupo compartido en el destino"


# -------------------------------------------------- RF-04 y RF-45: contratos del panel


async def test_listar_operaciones_incluye_cerradas_y_filtra_por_fase(
    cliente: AsyncClient, db, evento, admin, ejecutivo, stands
):
    """El panel ve ventas y canceladas; el defecto sigue siendo solo vigentes (W2.8)."""
    empresa = await crear_empresa(db, evento, 6)
    operacion = await _venta(db, evento, ejecutivo, empresa, [(stands[0], None)])
    await _pago(db, evento, ejecutivo, operacion, "882.00", "TX-W23-1")
    cab = await cabeceras(cliente, "admin@pruebas.com")

    vigentes = (await cliente.get("/v1/operaciones", headers=cab)).json()
    assert all(o["fase"] in ("bloqueo", "negociacion", "reserva") for o in vigentes)
    assert all(o["id"] != str(operacion.id) for o in vigentes), "la venta no es vigente"

    todas = (await cliente.get("/v1/operaciones?incluir_cerradas=true", headers=cab)).json()
    assert any(o["id"] == str(operacion.id) and o["fase"] == "venta" for o in todas)

    solo_venta = (await cliente.get("/v1/operaciones?fase=venta", headers=cab)).json()
    assert [o["id"] for o in solo_venta] == [str(operacion.id)]


async def test_listar_pagos_incluye_anulados_y_permite_excluirlos(
    cliente: AsyncClient, db, evento, admin, ejecutivo, stands
):
    """La historia de pagos llega completa con su bandera de anulado (W2.7, RF-45)."""
    empresa = await crear_empresa(db, evento, 7)
    operacion = await _venta(db, evento, ejecutivo, empresa, [(stands[1], None)])
    pago = await _pago(db, evento, ejecutivo, operacion, "882.00", "TX-W23-2")
    await pagos_service.anular_pago(
        db, pago_id=pago.id, motivo="rechazada", actor=admin, evento=evento
    )
    cab = await cabeceras(cliente, "admin@pruebas.com")

    todos = (await cliente.get(f"/v1/operaciones/{operacion.id}/pagos", headers=cab)).json()
    assert len(todos) == 1 and todos[0]["anulado"] is True
    assert todos[0]["motivo_anulacion"] == "rechazada"

    validos = (
        await cliente.get(
            f"/v1/operaciones/{operacion.id}/pagos?incluir_anulados=false", headers=cab
        )
    ).json()
    assert validos == []


async def test_cancelar_operacion_solo_exige_motivo(
    cliente: AsyncClient, db, evento, admin, ejecutivo, stands
):
    """El cuerpo de cancelar es solo el motivo: el disparador lo deriva el servicio (W2.6)."""
    empresa = await crear_empresa(db, evento, 8)
    operacion = await _venta(db, evento, ejecutivo, empresa, [(stands[2], None)])
    cab = await cabeceras(cliente, "admin@pruebas.com")
    respuesta = await cliente.post(
        f"/v1/operaciones/{operacion.id}/cancelar",
        json={"motivo": "la empresa desistió"},
        headers=cab,
    )
    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["fase"] == "cancelada"


# --------------------------------------------- RF-12: auditoría con filtros completos


async def test_auditoria_filtra_por_accion_y_fecha(
    cliente: AsyncClient, db, evento, admin, stands
):
    """Filtros de docs/03: acción y fechas en el listado, como en la exportación (W3.2)."""
    await crear_empresa(db, evento, 9)
    cab = await cabeceras(cliente, "admin@pruebas.com")
    # Provocar un registro de auditoría real: inhabilitar un stand.
    respuesta = await cliente.patch(
        f"/v1/admin/stands/{stands[0].id}/habilitacion",
        json={"habilitado": False, "motivo": "prueba de auditoría"},
        headers=cab,
    )
    assert respuesta.status_code == 200, respuesta.text

    por_accion = (
        await cliente.get("/v1/admin/auditoria?accion=inhabilitar_stand", headers=cab)
    ).json()
    assert por_accion and all(r["accion"] == "inhabilitar_stand" for r in por_accion)

    desde = (await cliente.get("/v1/admin/auditoria?desde=2026-01-01T00:00:00", headers=cab)).json()
    assert len(desde) >= 1
    vacio = (
        await cliente.get("/v1/admin/auditoria?hasta=2020-01-01T00:00:00", headers=cab)
    ).json()
    assert vacio == []


# --------------------------------- RF-21: documentos con operación (carga de líneas)


async def test_documento_con_operacion_se_genera_con_sus_stands(
    db, evento, admin, ejecutivo, stands, paquetes
):
    """Generar un documento con la operación cargaba sus líneas sin selectinload (W2.9)."""
    from app.modules.documents import schemas as documentos_schemas
    from app.modules.documents import service as documentos_service
    from app.modules.templates import service as plantillas_service

    empresa = await crear_empresa(db, evento, 10)
    operacion = await _venta(db, evento, ejecutivo, empresa, [(stands[3], None)])
    # Crear y publicar una plantilla de propuesta, como hace el Admin (docs/09).
    from app.modules.templates import schemas as plantillas_schemas

    propuesta = await plantillas_service.crear_plantilla(
        db,
        datos=plantillas_schemas.PeticionCrearPlantilla(
            nombre="Propuesta de regresión",
            tipo="propuesta",
            bloques=[{"tipo": "texto", "contenido": "Propuesta para {{empresa.razon_social}}",
                       "bloqueado": False}],
        ),
        actor=admin,
        evento_id=evento.id,
    )
    version = next(v for v in propuesta.versiones if v.estado.value == "borrador")
    await plantillas_service.publicar_version(db, version_id=version.id, actor=admin)

    documento, pdf = await documentos_service.generar_documento(
        db,
        datos=documentos_schemas.PeticionGenerarDocumento(
            plantilla_version_id=version.id, empresa_id=empresa.id, operacion_id=operacion.id
        ),
        actor=admin,
        evento=evento,
    )
    assert documento.operacion_id == operacion.id
    assert pdf[:5] == b"%PDF-", "el PDF sale con los stands de la operación"


# ---------------------------------------- RF-39: la bandeja usa el estado «propuesta»


async def test_la_bandeja_filtra_por_el_estado_propuesta(
    cliente: AsyncClient, db, evento, admin, stands
):
    """Las propuestas nacen en estado «propuesta», no «pendiente» (W3.1, criterio de W3)."""
    cab = await cabeceras(cliente, "admin@pruebas.com")
    respuesta = await cliente.post("/v1/admin/agente/analizar", json={}, headers=cab)
    assert respuesta.status_code == 200, respuesta.text
    generadas = respuesta.json()["propuestas_generadas"]
    assert generadas >= 1

    pendientes = (
        await cliente.get("/v1/admin/agente/bandeja?estado=propuesta", headers=cab)
    ).json()
    assert len(pendientes) >= 1
    assert all(p["estado"] == "propuesta" for p in pendientes), "nada se aplicó sin aprobación"

    equivocado = (
        await cliente.get("/v1/admin/agente/bandeja?estado=pendiente", headers=cab)
    ).json()
    assert equivocado == [], "el estado «pendiente» no existe en la API"


# ------------------------------------------------- RF-51: la retención vence y libera


async def test_la_retencion_vencida_libera_el_stand_para_otro_visitante(db, evento, stands):
    """Criterio de W4: al vencer, el stand vuelve a estar disponible (RF-51, RF-14)."""
    from datetime import UTC, datetime, timedelta

    from sqlalchemy import select

    from app.models.operaciones import Retencion

    await service.crear_retencion(
        db, stand_ids=[stands[4].id], token_sesion="visitante-uno-w23", evento=evento
    )
    retencion = await db.scalar(
        select(Retencion).where(Retencion.stand_id == stands[4].id, Retencion.activa.is_(True))
    )
    retencion.vence_en = datetime.now(UTC) - timedelta(minutes=1)
    await db.commit()

    retenidos = await service.stands_retenidos(db, evento_id=evento.id)
    assert stands[4].id not in retenidos, "la retención vencida ya no cuenta"
    # Otro visitante puede retener el mismo stand sin conflicto.
    stands_ids, _vence, minutos = await service.crear_retencion(
        db, stand_ids=[stands[4].id], token_sesion="visitante-dos-w23", evento=evento
    )
    assert stands_ids == [stands[4].id] and minutos >= 1


# --------------------------------------------------------- RF-46: transacción única


async def test_numero_de_transaccion_repetido_se_rechaza(db, evento, ejecutivo, stands):
    """El número de transacción o recibo no se repite (RF-46, criterio de W2)."""
    empresa = await crear_empresa(db, evento, 11)
    operacion = await service.iniciar_negociacion(
        db,
        datos=schemas.PeticionIniciarNegociacion(
            empresa_id=empresa.id,
            stands=[schemas.LineaStand(stand_id=stands[5].id, paquete_id=None)],
            origen=Origen.LOCAL,
            forma_pago="2_cuotas",
        ),
        evento=evento,
        usuario=ejecutivo,
    )
    await _pago(db, evento, ejecutivo, operacion, "441.00", "TX-UNICA")
    with pytest.raises(APIError) as e:
        await _pago(db, evento, ejecutivo, operacion, "441.00", "TX-UNICA")
    assert e.value.codigo == "transaccion_repetida"
