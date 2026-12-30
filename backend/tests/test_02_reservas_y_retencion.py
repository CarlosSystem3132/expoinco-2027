"""Retención del formulario, bloqueos y que ningún stand se comprometa dos veces.

Criterio de aceptación de B1: «Reservas simultáneas: gana una».
"""
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.errors import APIError
from app.models.enums import EstadoStand, FaseOperacion, Origen
from app.models.operaciones import OperacionStand, Retencion
from app.modules.reservations import repository, schemas, service
from app.modules.reservations.states import Actor, Disparador


async def _lineas(stands, paquete_id=None):
    return [schemas.LineaStand(stand_id=s.id, paquete_id=paquete_id) for s in stands]


async def _empresa(db, evento, n):
    """Empresa real: la clave foránea de la operación lo exige."""
    from app.models.empresas import Empresa

    empresa = Empresa(
        evento_id=evento.id, razon_social=f"Empresa {n}", correo=f"e{n}@pruebas.local",
        correo_normalizado=f"e{n}@pruebas.local", whatsapp=f"+59172000{n:03d}",
        whatsapp_normalizado=f"+59172000{n:03d}", pais="Bolivia", origen=Origen.WEB,
    )
    db.add(empresa)
    await db.commit()
    return empresa


async def test_retener_stands_los_aparta_durante_el_plazo(db, evento, stands):
    stand = stands[0]
    ids, vence, minutos = await service.crear_retencion(
        db, stand_ids=[stand.id], token_sesion="sesion-web-1", evento=evento
    )
    assert ids == [stand.id]
    assert minutos == 10
    assert vence > __import__("app.core.security", fromlist=["ahora"]).ahora()


async def test_la_retencion_no_es_un_estado_del_stand(db, evento, stands):
    """docs/07: «no es un estado del stand»."""
    stand = stands[0]
    await service.crear_retencion(db, stand_ids=[stand.id], token_sesion="sesion-web-1", evento=evento)
    await db.refresh(stand)
    assert stand.estado == EstadoStand.DISPONIBLE


async def test_si_un_stand_no_esta_libre_no_se_retiene_ninguno(db, evento, stands):
    """docs/05 §1.2: «Si uno no está libre, no retiene ninguno»."""
    libre, ocupado = stands[0], stands[1]
    await service.crear_retencion(db, stand_ids=[ocupado.id], token_sesion="sesion-ajena", evento=evento)

    with pytest.raises(APIError) as e:
        await service.crear_retencion(
            db, stand_ids=[libre.id, ocupado.id], token_sesion="sesion-nueva", evento=evento
        )
    assert e.value.status_code == 409
    assert "Stand reservado" in e.value.mensaje
    assert libre.codigo in str(e.value.detalles) or ocupado.codigo in str(e.value.detalles)

    # El que estaba libre sigue libre: no se retuvo ninguno.
    retenidos = await service.stands_retenidos(db, evento_id=evento.id)
    assert libre.id not in retenidos


async def test_cancelar_libera_de_inmediato(db, evento, stands):
    stand = stands[0]
    await service.crear_retencion(db, stand_ids=[stand.id], token_sesion="sesion-web-1", evento=evento)
    liberadas = await service.liberar_retencion(db, token_sesion="sesion-web-1")
    assert liberadas == 1
    assert stand.id not in await service.stands_retenidos(db, evento_id=evento.id)


async def test_la_retencion_vencida_deja_de_bloquear(db, evento, stands):
    from datetime import timedelta

    from app.core.security import ahora

    stand = stands[0]
    await service.crear_retencion(db, stand_ids=[stand.id], token_sesion="sesion-vieja", evento=evento)
    retencion = await db.scalar(select(Retencion).where(Retencion.stand_id == stand.id))
    retencion.vence_en = ahora() - timedelta(minutes=1)
    await db.commit()

    assert stand.id not in await service.stands_retenidos(db, evento_id=evento.id)
    # Otra empresa ya puede retenerlo.
    ids, _, _ = await service.crear_retencion(
        db, stand_ids=[stand.id], token_sesion="sesion-nueva", evento=evento
    )
    assert ids == [stand.id]


async def test_dos_retenciones_del_mismo_stand_las_impide_la_base(db, evento, stands):
    """El índice único parcial es la garantía final, no el código (RNF-01)."""
    from datetime import timedelta

    from app.core.security import ahora

    stand = stands[0]
    db.add(Retencion(evento_id=evento.id, stand_id=stand.id, token_sesion="a",
                     vence_en=ahora() + timedelta(minutes=5), activa=True))
    await db.commit()
    db.add(Retencion(evento_id=evento.id, stand_id=stand.id, token_sesion="b",
                     vence_en=ahora() + timedelta(minutes=5), activa=True))
    with pytest.raises(IntegrityError):
        await db.commit()
    await db.rollback()


async def test_confirmar_reserva_pasa_a_bloqueado_y_no_vence(db, evento, stands, paquetes):
    empresa = _empresa(db, evento, 90)
    operacion = await service.confirmar_reserva(
        db,
        datos=schemas.PeticionConfirmarReserva(
            empresa_id=empresa.id,
            stands=_lineas([stands[0]], paquetes["Básico"].id),
            origen=Origen.WEB,
            token_sesion=None,
        ),
        evento=evento,
        actor=Actor.EMPRESA,
    )
    assert operacion.fase == FaseOperacion.BLOQUEO
    assert operacion.vence_en is None, "el bloqueo no vence (docs/07)"
    await db.refresh(stands[0])
    assert stands[0].estado == EstadoStand.BLOQUEADO


async def test_dos_reservas_del_mismo_stand_solo_gana_una(db, evento, stands, paquetes):
    """Criterio de aceptación de B1: «Reservas simultáneas: gana una»."""
    empresas = [_empresa(db, evento, 91), _empresa(db, evento, 92)]

    resultados, conflictos = [], []
    for empresa in empresas:
        try:
            resultados.append(
                await service.confirmar_reserva(
                    db,
                    datos=schemas.PeticionConfirmarReserva(
                        empresa_id=empresa.id, stands=_lineas([stands[0]]), origen=Origen.WEB
                    ),
                    evento=evento,
                    actor=Actor.EMPRESA,
                )
            )
        except APIError as error:
            conflictos.append(error)

    assert len(resultados) == 1, "solo una reserva puede ganar"
    assert len(conflictos) == 1
    assert conflictos[0].status_code == 409
    assert conflictos[0].codigo == "stand_reservado"


async def test_un_stand_no_puede_estar_en_dos_operaciones_activas(db, evento, stands, admin, paquetes):
    """Índice único parcial sobre operacion_stand (docs/04)."""
    from app.models.operaciones import Operacion

    empresa = _empresa(db, evento, 93)

    operaciones = []
    for n in range(2):
        op = Operacion(
            evento_id=evento.id, codigo=f"OP-{n}", empresa_id=empresa.id,
            ejecutivo_id=admin.id, fase=FaseOperacion.BLOQUEO, origen=Origen.LOCAL,
        )
        db.add(op)
        await db.flush()
        operaciones.append(op)
    db.add(OperacionStand(operacion_id=operaciones[0].id, stand_id=stands[0].id,
                          precio_aplicado=Decimal("882.00"), activo=True))
    await db.commit()
    db.add(OperacionStand(operacion_id=operaciones[1].id, stand_id=stands[0].id,
                          precio_aplicado=Decimal("882.00"), activo=True))
    with pytest.raises(IntegrityError):
        await db.commit()
    await db.rollback()


async def test_el_precio_del_paquete_reemplaza_el_del_stand(db, evento, stands, paquetes):
    """docs/07: «El precio de un paquete superior reemplaza el de sus stands»."""
    from app.modules.reservations.service import precio_de_linea

    assert precio_de_linea(stands[0], None) == Decimal("882.00")
    assert precio_de_linea(stands[0], paquetes["Oro"]) == Decimal("1800.00")
