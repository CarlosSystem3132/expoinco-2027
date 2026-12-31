"""Pagos: cuotas, moneda, conciliación, anulación con recálculo y devoluciones (docs/07)."""

from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.core.errors import APIError
from app.core.security import ahora
from app.models.enums import Conciliacion, EstadoStand, FaseOperacion, Origen
from app.models.evento import Configuracion
from app.models.operaciones import Pago
from app.modules.companies import schemas as empresas_schemas
from app.modules.companies import service as empresas_service
from app.modules.reservations import pagos_schemas, pagos_service, schemas, service


async def _operacion_en_negociacion(
    db, evento, stands, admin, ejecutivo, *, n=1, forma_pago="2_cuotas"
):
    from app.models.catalogo import Stand

    stand = Stand(
        evento_id=evento.id,
        codigo=f"PG{n:02d}",
        numero=100 + n,
        sector="Sector de pagos",
        area=Decimal("9.00"),
        precio_m2=Decimal("98.00"),
        estado=EstadoStand.DISPONIBLE,
        habilitado=True,
    )
    db.add(stand)
    await db.commit()
    empresa = await empresas_service.crear_empresa(
        db,
        datos=empresas_schemas.PeticionCrearEmpresa(
            razon_social=f"Constructora Pago {n}",
            correo=f"pago{n}@empresa.com",
            whatsapp=f"+59177000{n:03d}",
            pais="Bolivia",
            sin_asignar=True,
        ),
        evento=evento,
        actor=admin,
    )
    return await service.iniciar_negociacion(
        db,
        datos=schemas.PeticionIniciarNegociacion(
            empresa_id=empresa.id,
            stands=[schemas.LineaStand(stand_id=stand.id)],
            origen=Origen.LOCAL,
            forma_pago=forma_pago,
        ),
        evento=evento,
        usuario=ejecutivo,
    )


async def _stand_de(db, codigo):
    from app.models.catalogo import Stand

    return await db.scalar(select(Stand).where(Stand.codigo == codigo))


def _pago(monto, numero="TX-1", moneda="USD", **extra):
    return pagos_schemas.PeticionRegistrarPago(
        monto=Decimal(monto), moneda=moneda, numero_transaccion=numero, **extra
    )


async def test_primera_cuota_valida_pasa_a_reservado_y_queda_pendiente(
    db, evento, stands, admin, ejecutivo
):
    operacion = await _operacion_en_negociacion(db, evento, stands, admin, ejecutivo)
    pago = await pagos_service.registrar_pago(
        db, operacion_id=operacion.id, datos=_pago("441.00"), actor=ejecutivo, evento=evento
    )
    assert pago.conciliacion == Conciliacion.PENDIENTE
    assert pago.numero == 1
    assert (await _stand_de(db, "PG01")).estado == EstadoStand.RESERVADO
    from app.modules.reservations import repository

    recargada = await repository.buscar_operacion(db, operacion.id)
    assert recargada.fase == FaseOperacion.RESERVA


async def test_la_primera_cuota_debe_ser_al_menos_el_50_por_ciento(
    db, evento, stands, admin, ejecutivo
):
    operacion = await _operacion_en_negociacion(db, evento, stands, admin, ejecutivo, n=2)
    with pytest.raises(APIError) as e:
        await pagos_service.registrar_pago(
            db, operacion_id=operacion.id, datos=_pago("100.00"), actor=ejecutivo, evento=evento
        )
    assert e.value.codigo == "cuota_insuficiente"
    assert Decimal(e.value.detalles["minimo"]) == Decimal("441.00")


async def test_contado_debe_cubrir_el_total_y_pasa_a_vendido(db, evento, stands, admin, ejecutivo):
    operacion = await _operacion_en_negociacion(
        db, evento, stands, admin, ejecutivo, n=3, forma_pago="contado"
    )
    with pytest.raises(APIError):
        await pagos_service.registrar_pago(
            db, operacion_id=operacion.id, datos=_pago("500.00"), actor=ejecutivo, evento=evento
        )
    await pagos_service.registrar_pago(
        db,
        operacion_id=operacion.id,
        datos=_pago("882.00", numero="TX-C"),
        actor=ejecutivo,
        evento=evento,
    )
    assert (await _stand_de(db, "PG03")).estado == EstadoStand.VENDIDO


async def test_pago_en_bs_guarda_el_tipo_de_cambio_del_admin(db, evento, stands, admin, ejecutivo):
    """RF-49: cada pago guarda el tipo de cambio aplicado."""
    operacion = await _operacion_en_negociacion(db, evento, stands, admin, ejecutivo, n=4)
    # Sin tipo de cambio fijado por el Admin, no se aceptan Bs.
    with pytest.raises(APIError) as e:
        await pagos_service.registrar_pago(
            db,
            operacion_id=operacion.id,
            datos=_pago("3000.00", moneda="Bs"),
            actor=ejecutivo,
            evento=evento,
        )
    assert e.value.codigo == "tipo_cambio_no_definido"

    db.add(
        Configuracion(clave="pagos", valor={"tipo_cambio": "6.96"}, version=1, evento_id=evento.id)
    )
    await db.commit()
    operacion2 = await _operacion_en_negociacion(db, evento, stands, admin, ejecutivo, n=5)
    pago = await pagos_service.registrar_pago(
        db,
        operacion_id=operacion2.id,
        datos=_pago("3070.00", numero="TX-Bs", moneda="Bs"),
        actor=ejecutivo,
        evento=evento,
    )
    assert pago.moneda_recibida == "BOB"
    assert pago.tipo_cambio == Decimal("6.96")
    assert pago.monto_usd == Decimal("441.09")  # 3070 / 6.96


async def test_numero_de_transaccion_no_se_repite(db, evento, stands, admin, ejecutivo):
    operacion = await _operacion_en_negociacion(db, evento, stands, admin, ejecutivo, n=6)
    await pagos_service.registrar_pago(
        db,
        operacion_id=operacion.id,
        datos=_pago("441.00", numero="TX-UNICA"),
        actor=ejecutivo,
        evento=evento,
    )
    operacion2 = await _operacion_en_negociacion(db, evento, stands, admin, ejecutivo, n=7)
    with pytest.raises(APIError) as e:
        await pagos_service.registrar_pago(
            db,
            operacion_id=operacion2.id,
            datos=_pago("441.00", numero="TX-UNICA"),
            actor=ejecutivo,
            evento=evento,
        )
    assert e.value.codigo == "transaccion_repetida"


async def test_el_pago_del_saldo_completa_la_venta(db, evento, stands, admin, ejecutivo):
    operacion = await _operacion_en_negociacion(db, evento, stands, admin, ejecutivo, n=8)
    await pagos_service.registrar_pago(
        db,
        operacion_id=operacion.id,
        datos=_pago("441.00", numero="TX-S1"),
        actor=ejecutivo,
        evento=evento,
    )
    # Un pago que no completa el saldo se rechaza.
    with pytest.raises(APIError) as e:
        await pagos_service.registrar_pago(
            db,
            operacion_id=operacion.id,
            datos=_pago("100.00", numero="TX-S2"),
            actor=ejecutivo,
            evento=evento,
        )
    assert e.value.codigo == "monto_no_completa_saldo"

    await pagos_service.registrar_pago(
        db,
        operacion_id=operacion.id,
        datos=_pago("441.00", numero="TX-S3"),
        actor=ejecutivo,
        evento=evento,
    )
    assert (await _stand_de(db, "PG08")).estado == EstadoStand.VENDIDO


async def test_solo_el_admin_concilia_y_observa(db, evento, stands, admin, ejecutivo):
    operacion = await _operacion_en_negociacion(db, evento, stands, admin, ejecutivo, n=9)
    pago = await pagos_service.registrar_pago(
        db, operacion_id=operacion.id, datos=_pago("441.00"), actor=ejecutivo, evento=evento
    )
    conciliado = await pagos_service.conciliar_pago(
        db, pago_id=pago.id, accion="conciliado", motivo="Verificado", actor=admin
    )
    assert conciliado.conciliacion == Conciliacion.CONCILIADO
    assert conciliado.conciliado_por == admin.id

    observado = await pagos_service.conciliar_pago(
        db, pago_id=pago.id, accion="observado", motivo="Monto no coincide", actor=admin
    )
    assert observado.conciliacion == Conciliacion.OBSERVADO


async def test_anular_pago_recalcula_el_estado_y_solo_admin(db, evento, stands, admin, ejecutivo):
    """RF-45: solo el Admin anula, con motivo; el estado se recalcula (docs/07)."""
    # Probamos con una operación al contado para llegar a Vendido.
    # La operación quedó en 2 cuotas: ajustamos con un contado aparte para probar Vendido.
    operacion2 = await _operacion_en_negociacion(
        db, evento, stands, admin, ejecutivo, n=11, forma_pago="contado"
    )
    pago2 = await pagos_service.registrar_pago(
        db,
        operacion_id=operacion2.id,
        datos=_pago("882.00", numero="TX-ANU"),
        actor=ejecutivo,
        evento=evento,
    )
    assert (await _stand_de(db, "PG11")).estado == EstadoStand.VENDIDO

    # El ejecutivo no puede anular.
    with pytest.raises(APIError):
        await pagos_service.anular_pago(
            db, pago_id=pago2.id, motivo="Error", actor=ejecutivo, evento=evento
        )

    # El Admin anula: sin pagos válidos vuelve a En negociación con plazo nuevo de 3 días.
    antes = ahora()
    resultado = await pagos_service.anular_pago(
        db, pago_id=pago2.id, motivo="Transferencia rechazada", actor=admin, evento=evento
    )
    assert resultado.fase == FaseOperacion.NEGOCIACION
    assert resultado.vence_en is not None and resultado.vence_en > antes + timedelta(days=2)
    assert (await _stand_de(db, "PG11")).estado == EstadoStand.NEGOCIACION
    anulado = await db.get(Pago, pago2.id)
    assert anulado.anulado is True and anulado.motivo_anulacion == "Transferencia rechazada"


async def test_anular_la_cuota_conserva_reservado_si_alcanza_y_si_no_negociacion(
    db, evento, stands, admin, ejecutivo
):
    operacion = await _operacion_en_negociacion(db, evento, stands, admin, ejecutivo, n=12)
    pago1 = await pagos_service.registrar_pago(
        db,
        operacion_id=operacion.id,
        datos=_pago("441.00", numero="TX-K1"),
        actor=ejecutivo,
        evento=evento,
    )
    pago2 = await pagos_service.registrar_pago(
        db,
        operacion_id=operacion.id,
        datos=_pago("441.00", numero="TX-K2"),
        actor=ejecutivo,
        evento=evento,
    )
    assert (await _stand_de(db, "PG12")).estado == EstadoStand.VENDIDO

    # Anulo el saldo: queda la primera cuota (50 %) -> Reservado.
    resultado = await pagos_service.anular_pago(
        db, pago_id=pago2.id, motivo="Cheque sin fondos", actor=admin, evento=evento
    )
    assert resultado.fase == FaseOperacion.RESERVA
    assert (await _stand_de(db, "PG12")).estado == EstadoStand.RESERVADO

    # Anulo también la primera cuota: sin pagos -> En negociación con plazo nuevo.
    resultado = await pagos_service.anular_pago(
        db, pago_id=pago1.id, motivo="Error de registro", actor=admin, evento=evento
    )
    assert resultado.fase == FaseOperacion.NEGOCIACION
    assert resultado.vence_en is not None


async def test_devolucion_solo_admin_y_no_excede_el_pago(db, evento, stands, admin, ejecutivo):
    operacion = await _operacion_en_negociacion(
        db, evento, stands, admin, ejecutivo, n=13, forma_pago="contado"
    )
    pago = await pagos_service.registrar_pago(
        db,
        operacion_id=operacion.id,
        datos=_pago("882.00", numero="TX-DEV"),
        actor=ejecutivo,
        evento=evento,
    )
    with pytest.raises(APIError) as e:
        await pagos_service.registrar_devolucion(
            db, pago_id=pago.id, monto=Decimal("900.00"), motivo="Total", actor=admin
        )
    assert e.value.codigo == "devolucion_excede_pago"

    devuelto = await pagos_service.registrar_devolucion(
        db, pago_id=pago.id, monto=Decimal("882.00"), motivo="Cancelación acordada", actor=admin
    )
    assert devuelto.devolucion == Decimal("882.00")


async def test_saldo_calculado_y_fecha_limite(db, evento, stands, admin, ejecutivo):
    operacion = await _operacion_en_negociacion(db, evento, stands, admin, ejecutivo, n=14)
    await pagos_service.registrar_pago(
        db,
        operacion_id=operacion.id,
        datos=_pago("441.00", numero="TX-SAL"),
        actor=ejecutivo,
        evento=evento,
    )
    from app.modules.reservations import repository

    recargada = await repository.buscar_operacion(db, operacion.id)
    saldo = await pagos_service.saldo_de_operacion(db, operacion=recargada, evento=evento)
    assert saldo["pagado"] == Decimal("441.00")
    assert saldo["saldo"] == Decimal("441.00")
    assert saldo["pagos_validos"] == 1
    assert saldo["saldo_vencido"] is False


async def test_sin_forma_de_pago_el_primer_pago_la_exige(db, evento, stands, admin, ejecutivo):
    empresa = await empresas_service.crear_empresa(
        db,
        datos=empresas_schemas.PeticionCrearEmpresa(
            razon_social="Sin Forma",
            correo="sinforma@empresa.com",
            whatsapp="+59177000077",
            pais="Bolivia",
            sin_asignar=True,
        ),
        evento=evento,
        actor=admin,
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
    with pytest.raises(APIError) as e:
        await pagos_service.registrar_pago(
            db, operacion_id=operacion.id, datos=_pago("882.00"), actor=ejecutivo, evento=evento
        )
    assert e.value.codigo == "forma_pago_requerida"
    # Indicándola en el primer pago, queda fijada.
    pago = await pagos_service.registrar_pago(
        db,
        operacion_id=operacion.id,
        datos=_pago("882.00", numero="TX-FP", forma_pago="contado"),
        actor=ejecutivo,
        evento=evento,
    )
    assert pago.monto_usd == Decimal("882.00")
