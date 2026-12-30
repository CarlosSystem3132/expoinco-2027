"""Ciclo de vida completo de un stand por la API, con permisos de rol (docs/07)."""
import uuid

import pytest

from app.core.errors import APIError
from app.models.empresas import Empresa
from app.models.enums import EstadoStand, FaseOperacion, Origen
from app.modules.reservations import schemas, service
from app.modules.reservations.states import Actor, Disparador


async def _empresa(db, evento, n=1):
    empresa = Empresa(
        evento_id=evento.id, razon_social=f"Constructora {n} S.R.L.",
        correo=f"compras{n}@constructora.com", correo_normalizado=f"compras{n}@constructora.com",
        whatsapp=f"+5917100000{n}", whatsapp_normalizado=f"+5917100000{n}",
        pais="Bolivia", origen=Origen.LOCAL,
    )
    db.add(empresa)
    await db.commit()
    return empresa


async def test_venta_desde_el_plano_y_cierre_en_dos_pasos(db, evento, stands, ejecutivo, paquetes):
    empresa = _empresa(db, evento)
    operacion = await service.iniciar_negociacion(
        db,
        datos=schemas.PeticionIniciarNegociacion(
            empresa_id=empresa.id,
            stands=[schemas.LineaStand(stand_id=stands[0].id, paquete_id=paquetes["Básico"].id)],
            origen=Origen.LOCAL,
            forma_pago="2_cuotas",
        ),
        evento=evento,
        usuario=ejecutivo,
    )
    assert operacion.fase == FaseOperacion.NEGOCIACION
    assert operacion.vence_en is not None, "la negociación sí tiene plazo"
    assert operacion.precio_congelado_en is not None, "el precio se congela al negociar"
    assert operacion.total == operacion.subtotal

    # Primera cuota -> Reservado
    operacion = await service.aplicar_transicion(
        db, operacion_id=operacion.id, disparador=Disparador.PRIMERA_CUOTA, usuario=ejecutivo
    )
    assert operacion.fase == FaseOperacion.RESERVA
    await db.refresh(stands[0])
    assert stands[0].estado == EstadoStand.RESERVADO

    # Pago del saldo -> Vendido
    operacion = await service.aplicar_transicion(
        db, operacion_id=operacion.id, disparador=Disparador.PAGO_SALDO, usuario=ejecutivo
    )
    assert operacion.fase == FaseOperacion.VENTA
    await db.refresh(stands[0])
    assert stands[0].estado == EstadoStand.VENDIDO


async def test_negociacion_vencida_vuelve_a_bloqueado(db, evento, stands, ejecutivo, paquetes):
    from datetime import timedelta

    from app.core.security import ahora

    empresa = _empresa(db, evento, 2)
    operacion = await service.iniciar_negociacion(
        db,
        datos=schemas.PeticionIniciarNegociacion(
            empresa_id=empresa.id,
            stands=[schemas.LineaStand(stand_id=stands[1].id)],
            origen=Origen.LOCAL,
        ),
        evento=evento,
        usuario=ejecutivo,
    )
    operacion.vence_en = ahora() - timedelta(hours=1)
    await db.commit()

    cuantas = await service.vencer_negociaciones(db)
    assert cuantas == 1
    await db.refresh(stands[1])
    await db.refresh(operacion)
    assert stands[1].estado == EstadoStand.BLOQUEADO, "vuelve a Bloqueado, no a Disponible"
    assert operacion.fase == FaseOperacion.EXPIRADA

    # La tarea es repetible sin duplicar.
    assert await service.vencer_negociaciones(db) == 0


async def test_el_bloqueo_no_vence_nunca(db, evento, stands, paquetes):
    """RF-42: el bloqueo permanece hasta que el ejecutivo o el Admin cambien el estado."""
    from datetime import timedelta

    from app.core.security import ahora

    empresa = _empresa(db, evento, 3)
    operacion = await service.confirmar_reserva(
        db,
        datos=schemas.PeticionConfirmarReserva(
            empresa_id=empresa.id,
            stands=[schemas.LineaStand(stand_id=stands[2].id)],
            origen=Origen.WEB,
        ),
        evento=evento,
        actor=Actor.EMPRESA,
    )
    operacion.creado_en = ahora() - timedelta(days=400)
    await db.commit()

    assert await service.vencer_negociaciones(db) == 0
    await db.refresh(stands[2])
    assert stands[2].estado == EstadoStand.BLOQUEADO


async def test_liberar_un_bloqueo_lo_devuelve_a_disponible(db, evento, stands, ejecutivo, paquetes):
    empresa = _empresa(db, evento, 4)
    operacion = await service.confirmar_reserva(
        db,
        datos=schemas.PeticionConfirmarReserva(
            empresa_id=empresa.id,
            stands=[schemas.LineaStand(stand_id=stands[3].id)],
            origen=Origen.CHAT,
        ),
        evento=evento,
        actor=Actor.CHATBOT,
    )
    await service.aplicar_transicion(
        db, operacion_id=operacion.id, disparador=Disparador.LIBERACION, usuario=ejecutivo
    )
    await db.refresh(stands[3])
    assert stands[3].estado == EstadoStand.DISPONIBLE


async def test_el_ejecutivo_solo_extiende_una_vez(db, evento, stands, ejecutivo, paquetes):
    empresa = _empresa(db, evento, 5)
    operacion = await service.iniciar_negociacion(
        db,
        datos=schemas.PeticionIniciarNegociacion(
            empresa_id=empresa.id,
            stands=[schemas.LineaStand(stand_id=stands[4].id)],
            origen=Origen.LOCAL,
        ),
        evento=evento,
        usuario=ejecutivo,
    )
    operacion = await service.extender_negociacion(db, operacion_id=operacion.id, usuario=ejecutivo)
    assert operacion.extensiones == 1
    with pytest.raises(APIError) as e:
        await service.extender_negociacion(db, operacion_id=operacion.id, usuario=ejecutivo)
    assert e.value.status_code == 403


async def test_el_admin_extiende_las_que_requiera_con_motivo(db, evento, stands, admin, paquetes):
    empresa = _empresa(db, evento, 6)
    operacion = await service.iniciar_negociacion(
        db,
        datos=schemas.PeticionIniciarNegociacion(
            empresa_id=empresa.id,
            stands=[schemas.LineaStand(stand_id=stands[5].id)],
            origen=Origen.LOCAL,
        ),
        evento=evento,
        usuario=admin,
    )
    with pytest.raises(APIError) as e:
        await service.extender_negociacion(db, operacion_id=operacion.id, usuario=admin)
    assert e.value.status_code == 422
    for _ in range(3):
        operacion = await service.extender_negociacion(
            db, operacion_id=operacion.id, usuario=admin, motivo="Acuerdo con la empresa"
        )
    assert operacion.extensiones == 3


async def test_el_ejecutivo_no_opera_cartera_ajena(db, evento, stands, ejecutivo, otro_ejecutivo, paquetes):
    empresa = _empresa(db, evento, 7)
    operacion = await service.iniciar_negociacion(
        db,
        datos=schemas.PeticionIniciarNegociacion(
            empresa_id=empresa.id,
            stands=[schemas.LineaStand(stand_id=stands[0].id)],
            origen=Origen.LOCAL,
        ),
        evento=evento,
        usuario=ejecutivo,
    )
    with pytest.raises(APIError) as e:
        await service.aplicar_transicion(
            db, operacion_id=operacion.id, disparador=Disparador.LIBERACION, usuario=otro_ejecutivo
        )
    assert e.value.status_code == 403


async def test_solo_el_admin_cancela_una_venta_con_pagos(db, evento, stands, ejecutivo, admin, paquetes):
    empresa = _empresa(db, evento, 8)
    operacion = await service.iniciar_negociacion(
        db,
        datos=schemas.PeticionIniciarNegociacion(
            empresa_id=empresa.id,
            stands=[schemas.LineaStand(stand_id=stands[1].id)],
            origen=Origen.LOCAL,
        ),
        evento=evento,
        usuario=admin,
    )
    await service.aplicar_transicion(
        db, operacion_id=operacion.id, disparador=Disparador.PAGO_COMPLETO, usuario=admin
    )
    with pytest.raises(APIError) as e:
        await service.aplicar_transicion(
            db, operacion_id=operacion.id,
            disparador=Disparador.CANCELACION_CON_DEVOLUCION,
            usuario=ejecutivo, motivo="quiero cancelar",
        )
    assert e.value.status_code == 403

    operacion = await service.aplicar_transicion(
        db, operacion_id=operacion.id,
        disparador=Disparador.CANCELACION_CON_DEVOLUCION,
        usuario=admin, motivo="Devolución total acordada",
    )
    await db.refresh(stands[1])
    assert stands[1].estado == EstadoStand.DISPONIBLE
    assert operacion.motivo_cierre == "Devolución total acordada"
