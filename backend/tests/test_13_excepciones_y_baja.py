"""Excepciones de venta y baja de ejecutivo (docs/07, RF-47, RF-48)."""

from decimal import Decimal

import pytest

from app.core.errors import APIError
from app.models.agente import AccionAgente
from app.models.catalogo import Stand
from app.models.enums import EstadoStand, EstadoUsuario, Origen
from app.models.operaciones import Operacion
from app.modules.companies import schemas as empresas_schemas
from app.modules.companies import service as empresas_service
from app.modules.reservations import (
    excepciones_service,
    pagos_schemas,
    pagos_service,
    schemas,
    service,
)
from app.modules.users import service as usuarios_service


async def _empresa(db, evento, admin, n):
    return await empresas_service.crear_empresa(
        db,
        datos=empresas_schemas.PeticionCrearEmpresa(
            razon_social=f"Constructora Excepción {n}",
            correo=f"excepcion{n}@empresa.com",
            whatsapp=f"+59178000{n:03d}",
            pais="Bolivia",
            sin_asignar=True,
        ),
        evento=evento,
        actor=admin,
    )


async def _stand_nuevo(db, evento, n):
    stand = Stand(
        evento_id=evento.id,
        codigo=f"EX{n:02d}",
        numero=200 + n,
        sector="Sector excepciones",
        area=Decimal("9.00"),
        precio_m2=Decimal("98.00"),
        estado=EstadoStand.DISPONIBLE,
        habilitado=True,
    )
    db.add(stand)
    await db.commit()
    return stand


async def test_cambio_de_stand_en_negociacion_por_el_ejecutivo(
    db, evento, stands, admin, ejecutivo
):
    empresa = await _empresa(db, evento, admin, 1)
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
    nuevo = await _stand_nuevo(db, evento, 1)

    resultado = await excepciones_service.cambiar_stand(
        db,
        operacion_id=operacion.id,
        stand_actual_id=stands[0].id,
        stand_nuevo_id=nuevo.id,
        motivo="El cliente prefiere otra ubicación",
        actor=ejecutivo,
        evento=evento,
    )
    assert resultado.total == Decimal("882.00"), "el stand nuevo toma su precio vigente"
    await db.refresh(stands[0])
    await db.refresh(nuevo)
    assert stands[0].estado == EstadoStand.DISPONIBLE
    assert nuevo.estado == EstadoStand.NEGOCIACION


async def test_cambio_de_stand_con_pagos_solo_el_admin(db, evento, stands, admin, ejecutivo):
    empresa = await _empresa(db, evento, admin, 2)
    operacion = await service.iniciar_negociacion(
        db,
        datos=schemas.PeticionIniciarNegociacion(
            empresa_id=empresa.id,
            stands=[schemas.LineaStand(stand_id=stands[1].id)],
            origen=Origen.LOCAL,
            forma_pago="contado",
        ),
        evento=evento,
        usuario=ejecutivo,
    )
    await pagos_service.registrar_pago(
        db,
        operacion_id=operacion.id,
        datos=pagos_schemas.PeticionRegistrarPago(
            monto=Decimal("882.00"), numero_transaccion="TX-EX1"
        ),
        actor=ejecutivo,
        evento=evento,
    )
    nuevo = await _stand_nuevo(db, evento, 2)

    with pytest.raises(APIError) as e:
        await excepciones_service.cambiar_stand(
            db,
            operacion_id=operacion.id,
            stand_actual_id=stands[1].id,
            stand_nuevo_id=nuevo.id,
            motivo="Quiere cambiar",
            actor=ejecutivo,
            evento=evento,
        )
    assert e.value.status_code == 403

    await excepciones_service.cambiar_stand(
        db,
        operacion_id=operacion.id,
        stand_actual_id=stands[1].id,
        stand_nuevo_id=nuevo.id,
        motivo="Cambio autorizado",
        actor=admin,
        evento=evento,
    )
    await db.refresh(nuevo)
    assert nuevo.estado == EstadoStand.VENDIDO, "conserva el estado de la operación"
    await db.refresh(stands[1])
    assert stands[1].estado == EstadoStand.DISPONIBLE


async def test_cambio_a_un_stand_ocupado_se_rechaza(db, evento, stands, admin, ejecutivo):
    empresa = await _empresa(db, evento, admin, 3)
    operacion = await service.iniciar_negociacion(
        db,
        datos=schemas.PeticionIniciarNegociacion(
            empresa_id=empresa.id,
            stands=[schemas.LineaStand(stand_id=stands[2].id)],
            origen=Origen.LOCAL,
        ),
        evento=evento,
        usuario=ejecutivo,
    )
    # El stand destino ya está bloqueado por otra operación.
    otra = await _empresa(db, evento, admin, 4)
    await service.confirmar_reserva(
        db,
        datos=schemas.PeticionConfirmarReserva(
            empresa_id=otra.id,
            stands=[schemas.LineaStand(stand_id=stands[3].id)],
            origen=Origen.WEB,
        ),
        evento=evento,
        actor=__import__("app.modules.reservations.states", fromlist=["Actor"]).Actor.EMPRESA,
    )
    with pytest.raises(APIError) as e:
        await excepciones_service.cambiar_stand(
            db,
            operacion_id=operacion.id,
            stand_actual_id=stands[2].id,
            stand_nuevo_id=stands[3].id,
            motivo="Intento",
            actor=ejecutivo,
            evento=evento,
        )
    assert e.value.codigo == "stand_reservado"


async def test_cancelacion_parcial_deja_los_restantes_en_platino(
    db, evento, stands, admin, ejecutivo, paquetes
):
    """Diamante con 3 stands: al retirar 1, los 2 restantes pasan a Platino y se recalcula."""
    empresa = await _empresa(db, evento, admin, 5)
    operacion = await service.iniciar_negociacion(
        db,
        datos=schemas.PeticionIniciarNegociacion(
            empresa_id=empresa.id,
            stands=[
                schemas.LineaStand(stand_id=stands[0].id, paquete_id=paquetes["Diamante"].id),
                schemas.LineaStand(stand_id=stands[1].id, paquete_id=paquetes["Diamante"].id),
                schemas.LineaStand(stand_id=stands[2].id, paquete_id=paquetes["Diamante"].id),
            ],
            origen=Origen.LOCAL,
        ),
        evento=evento,
        usuario=ejecutivo,
    )
    # El paquete familiar se paga una sola vez: Diamante 3.800 incluye sus 3 stands
    # (docs/07 «el precio del paquete reemplaza el de sus stands, no se suma»).
    assert operacion.total == Decimal("3800.00")

    resultado = await excepciones_service.cancelacion_parcial(
        db,
        operacion_id=operacion.id,
        stands_retirar=[stands[2].id],
        paquete_destino_id=None,
        motivo="La empresa reduce espacio",
        actor=ejecutivo,
        evento=evento,
    )
    # Los dos restantes pasan a Platino: 2.850 una sola vez, repartido entre ambos.
    assert resultado.subtotal == Decimal("2850.00")
    await db.refresh(stands[2])
    assert stands[2].estado == EstadoStand.DISPONIBLE, "el stand retirado queda libre"
    await db.refresh(stands[0])
    assert stands[0].estado == EstadoStand.NEGOCIACION


async def test_cancelacion_parcial_con_un_stand_exige_basico_u_oro(
    db, evento, stands, admin, ejecutivo, paquetes
):
    empresa = await _empresa(db, evento, admin, 6)
    operacion = await service.iniciar_negociacion(
        db,
        datos=schemas.PeticionIniciarNegociacion(
            empresa_id=empresa.id,
            stands=[
                schemas.LineaStand(stand_id=stands[3].id, paquete_id=paquetes["Platino"].id),
                schemas.LineaStand(stand_id=stands[4].id, paquete_id=paquetes["Platino"].id),
            ],
            origen=Origen.LOCAL,
        ),
        evento=evento,
        usuario=ejecutivo,
    )
    with pytest.raises(APIError) as e:
        await excepciones_service.cancelacion_parcial(
            db,
            operacion_id=operacion.id,
            stands_retirar=[stands[4].id],
            paquete_destino_id=None,
            motivo="Reduce a un stand",
            actor=ejecutivo,
            evento=evento,
        )
    assert e.value.codigo == "paquete_destino_requerido"

    resultado = await excepciones_service.cancelacion_parcial(
        db,
        operacion_id=operacion.id,
        stands_retirar=[stands[4].id],
        paquete_destino_id=paquetes["Oro"].id,
        motivo="Reduce a un stand",
        actor=ejecutivo,
        evento=evento,
    )
    assert resultado.subtotal == Decimal("1800.00"), "el restante queda en Oro"
    paquetes_en_linea = {linea.paquete_id for linea in resultado.stands if linea.activo}
    assert paquetes_en_linea == {paquetes["Oro"].id}


async def test_cancelacion_parcial_con_pagos_solo_el_admin(
    db, evento, stands, admin, ejecutivo, paquetes
):
    empresa = await _empresa(db, evento, admin, 7)
    operacion = await service.iniciar_negociacion(
        db,
        datos=schemas.PeticionIniciarNegociacion(
            empresa_id=empresa.id,
            stands=[
                schemas.LineaStand(stand_id=stands[0].id, paquete_id=paquetes["Diamante"].id),
                schemas.LineaStand(stand_id=stands[1].id, paquete_id=paquetes["Diamante"].id),
                schemas.LineaStand(stand_id=stands[2].id, paquete_id=paquetes["Diamante"].id),
            ],
            origen=Origen.LOCAL,
            forma_pago="2_cuotas",
        ),
        evento=evento,
        usuario=ejecutivo,
    )
    await pagos_service.registrar_pago(
        db,
        operacion_id=operacion.id,
        datos=pagos_schemas.PeticionRegistrarPago(
            monto=Decimal("1900.00"), numero_transaccion="TX-CP1"
        ),
        actor=ejecutivo,
        evento=evento,
    )
    with pytest.raises(APIError) as e:
        await excepciones_service.cancelacion_parcial(
            db,
            operacion_id=operacion.id,
            stands_retirar=[stands[2].id],
            paquete_destino_id=None,
            motivo="Reduce",
            actor=ejecutivo,
            evento=evento,
        )
    assert e.value.status_code == 403

    resultado = await excepciones_service.cancelacion_parcial(
        db,
        operacion_id=operacion.id,
        stands_retirar=[stands[2].id],
        paquete_destino_id=None,
        motivo="Reduce con devolución acordada",
        actor=admin,
        evento=evento,
    )
    assert resultado.subtotal == Decimal("2850.00")  # Platino una vez, repartido (docs/07)
    # Los pagos válidos se conservan: la diferencia queda como saldo o devolución.
    saldo = await pagos_service.saldo_de_operacion(db, operacion=resultado, evento=evento)
    assert saldo["pagado"] == Decimal("1900.00")


async def test_baja_de_ejecutivo_reasigna_todo_en_una_operacion(
    db, evento, stands, admin, ejecutivo, otro_ejecutivo
):
    """RF-47: cartera, bloqueos, negociaciones y tareas; acciones del agente descartadas."""
    empresa = await empresas_service.crear_empresa(
        db,
        datos=empresas_schemas.PeticionCrearEmpresa(
            razon_social="Cartera del saliente",
            correo="saliente@empresa.com",
            whatsapp="+59179000001",
            pais="Bolivia",
        ),
        evento=evento,
        actor=ejecutivo,
    )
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
    accion = AccionAgente(
        ejecutivo_id=ejecutivo.id,
        tipo="invitacion",
        contenido="{}",
        estado="propuesta",
        clave_idempotencia="baja-prueba-1",
    )
    db.add(accion)
    await db.commit()

    resumen = await usuarios_service.dar_de_baja(
        db,
        ejecutivo_id=ejecutivo.id,
        ejecutivo_destino_id=otro_ejecutivo.id,
        motivo="Deja la empresa",
        actor=admin,
        evento_id=evento.id,
    )
    assert resumen["empresas_reasignadas"] == 1
    assert resumen["operaciones_reasignadas"] == 1
    assert resumen["acciones_descartadas"] == 1

    await db.refresh(empresa)
    assert empresa.propietario_id == otro_ejecutivo.id
    operacion_recargada = await db.get(Operacion, operacion.id)
    await db.refresh(operacion_recargada)
    assert operacion_recargada.ejecutivo_id == otro_ejecutivo.id
    usuario = await db.get(type(ejecutivo), ejecutivo.id)
    await db.refresh(usuario)
    assert usuario.estado == EstadoUsuario.DESACTIVADO
    accion_recargada = await db.get(AccionAgente, accion.id)
    await db.refresh(accion_recargada)
    assert accion_recargada.estado == "descartada"


async def test_baja_exige_destino_valido(db, evento, admin, ejecutivo):
    with pytest.raises(APIError) as e:
        await usuarios_service.dar_de_baja(
            db,
            ejecutivo_id=ejecutivo.id,
            ejecutivo_destino_id=ejecutivo.id,
            motivo="A sí mismo",
            actor=admin,
            evento_id=evento.id,
        )
    assert e.value.codigo == "destino_invalido"
