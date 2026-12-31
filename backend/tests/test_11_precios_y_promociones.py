"""Precio final, promociones y congelamiento (docs/07 «Precio final», RF-04, RF-11, RF-44)."""

from datetime import timedelta
from decimal import Decimal

import pytest

from app.core.errors import APIError
from app.models.catalogo import Promocion
from app.models.enums import Origen
from app.modules.companies import schemas as empresas_schemas
from app.modules.companies import service as empresas_service
from app.modules.pricing import service
from app.modules.reservations import schemas as reservas_schemas
from app.modules.reservations import service as reservas_service


async def _empresa(db, evento, admin, n=1):
    return await empresas_service.crear_empresa(
        db,
        datos=empresas_schemas.PeticionCrearEmpresa(
            razon_social=f"Constructora Precio {n}",
            correo=f"precio{n}@empresa.com",
            whatsapp=f"+59176000{n:03d}",
            pais="Bolivia",
            sin_asignar=True,
        ),
        evento=evento,
        actor=admin,
    )


async def _promocion(
    db, evento, *, tipo="porcentaje", valor="10", activa=True, stands=None, desde=None, hasta=None
):
    promocion = Promocion(
        evento_id=evento.id,
        nombre=f"Promo {tipo} {valor}",
        tipo=tipo,
        valor=Decimal(valor),
        stands=stands,
        desde=desde,
        hasta=hasta,
        activa=activa,
    )
    db.add(promocion)
    await db.commit()
    return promocion


async def test_precio_final_con_promocion_vigente(db, evento, stands):
    """Subtotal → promoción vigente → total (docs/07)."""
    await _promocion(db, evento, tipo="porcentaje", valor="10")
    promocion = await service.promocion_vigente_para(
        db, evento_id=evento.id, codigos_stand=[stands[0].codigo]
    )
    assert promocion is not None
    total, origen = service.calcular_precio_final(Decimal("882.00"), promocion=promocion)
    assert total == Decimal("793.80")
    assert origen == "promocion"


async def test_promocion_por_monto_y_vigencia_por_fechas(db, evento):
    hoy = service.hoy()
    vigente = await _promocion(
        db,
        evento,
        tipo="monto",
        valor="100",
        desde=hoy - timedelta(days=1),
        hasta=hoy + timedelta(days=1),
    )
    total, _ = service.calcular_precio_final(Decimal("1800.00"), promocion=vigente)
    assert total == Decimal("1700.00")

    futura = await _promocion(
        db, evento, tipo="porcentaje", valor="50", desde=hoy + timedelta(days=5)
    )
    assert service.es_vigente(futura) is False
    pasada = await _promocion(db, evento, hasta=hoy - timedelta(days=1))
    assert service.es_vigente(pasada) is False


async def test_promocion_limitada_a_stands_concretos(db, evento, stands):
    limitada = await _promocion(db, evento, stands=f"{stands[0].codigo}, {stands[1].codigo}")
    aplicable = await service.promocion_vigente_para(
        db, evento_id=evento.id, codigos_stand=[stands[0].codigo]
    )
    assert aplicable is not None and aplicable.id == limitada.id
    no_aplicable = await service.promocion_vigente_para(
        db, evento_id=evento.id, codigos_stand=[stands[5].codigo]
    )
    assert no_aplicable is None


async def test_promocion_y_descuento_del_ejecutivo_no_se_suman(db, evento):
    """No se suman: con promoción vigente, el descuento no se aplica (docs/07)."""
    promocion = await _promocion(db, evento, tipo="porcentaje", valor="10")
    total, origen = service.calcular_precio_final(
        Decimal("1000.00"), promocion=promocion, descuento_pct=Decimal("20")
    )
    assert total == Decimal("900.00"), "solo la promoción del 10 %"
    assert origen == "promocion"

    sin_promo, origen2 = service.calcular_precio_final(
        Decimal("1000.00"), promocion=None, descuento_pct=Decimal("20")
    )
    assert sin_promo == Decimal("800.00")
    assert origen2 == "ejecutivo"


async def test_el_ejecutivo_no_supera_el_descuento_permitido(db, evento, ejecutivo, admin):
    """El Admin define los porcentajes permitidos; sin definición, 0 (docs/07)."""
    with pytest.raises(APIError) as e:
        await service.validar_descuento_de_ejecutivo(
            db, usuario=ejecutivo, descuento_pct=Decimal("5")
        )
    assert e.value.status_code == 403

    # El Admin fija un 10 % permitido y el ejecutivo ya puede aplicarlo.
    from app.models.evento import Configuracion

    db.add(
        Configuracion(
            clave="pagos", valor={"descuento_max_pct": 10}, version=1, evento_id=evento.id
        )
    )
    await db.commit()
    await service.validar_descuento_de_ejecutivo(db, usuario=ejecutivo, descuento_pct=Decimal("10"))
    with pytest.raises(APIError):
        await service.validar_descuento_de_ejecutivo(
            db, usuario=ejecutivo, descuento_pct=Decimal("11")
        )
    # El Admin no tiene tope.
    await service.validar_descuento_de_ejecutivo(db, usuario=admin, descuento_pct=Decimal("50"))


async def test_solo_el_admin_edita_el_total_con_motivo(db, evento, stands, ejecutivo, admin):
    empresa = await _empresa(db, evento, admin, 9)
    operacion = await reservas_service.iniciar_negociacion(
        db,
        datos=reservas_schemas.PeticionIniciarNegociacion(
            empresa_id=empresa.id,
            stands=[reservas_schemas.LineaStand(stand_id=stands[0].id)],
            origen=Origen.LOCAL,
        ),
        evento=evento,
        usuario=ejecutivo,
    )
    with pytest.raises(APIError) as e:
        await service.editar_total(
            db, operacion=operacion, total=Decimal("700.00"), motivo="Acuerdo", actor=ejecutivo
        )
    assert e.value.status_code == 403

    editada = await service.editar_total(
        db, operacion=operacion, total=Decimal("700.00"), motivo="Acuerdo comercial", actor=admin
    )
    assert editada.total == Decimal("700.00")
    assert editada.motivo_ajuste == "Acuerdo comercial"


async def test_el_precio_se_congela_al_negociar_y_la_promocion_posterior_no_altera(
    db, evento, stands, ejecutivo, admin
):
    """RF-44: rigen mientras la negociación siga activa, incluidas las extensiones."""
    empresa = await _empresa(db, evento, admin, 10)
    operacion = await reservas_service.iniciar_negociacion(
        db,
        datos=reservas_schemas.PeticionIniciarNegociacion(
            empresa_id=empresa.id,
            stands=[reservas_schemas.LineaStand(stand_id=stands[0].id)],
            origen=Origen.LOCAL,
        ),
        evento=evento,
        usuario=ejecutivo,
    )
    total_congelado = operacion.total
    assert total_congelado == Decimal("882.00")
    assert operacion.precio_congelado_en is not None

    # Una promoción nueva no toca la negociación ya iniciada.
    await _promocion(db, evento, tipo="porcentaje", valor="50")
    recargada = await reservas_service.extender_negociacion(
        db, operacion_id=operacion.id, usuario=ejecutivo
    )
    assert recargada.total == total_congelado, "la extensión respeta el precio congelado"


async def test_venta_cerca_de_la_feria_solo_contado(db, evento, stands, ejecutivo, admin):
    """docs/11 §2.9: venta iniciada a menos de 15 días de la feria, solo contado."""
    from app.core.security import ahora

    evento.fecha_inicio = (ahora() + timedelta(days=10)).date()
    await db.commit()

    empresa = await _empresa(db, evento, admin, 11)
    with pytest.raises(APIError) as e:
        await reservas_service.iniciar_negociacion(
            db,
            datos=reservas_schemas.PeticionIniciarNegociacion(
                empresa_id=empresa.id,
                stands=[reservas_schemas.LineaStand(stand_id=stands[1].id)],
                origen=Origen.LOCAL,
                forma_pago="2_cuotas",
            ),
            evento=evento,
            usuario=ejecutivo,
        )
    assert e.value.codigo == "solo_contado"


async def test_promociones_publicas_solo_vigentes(db, evento, cliente):
    hoy = service.hoy()
    await _promocion(
        db,
        evento,
        tipo="porcentaje",
        valor="5",
        activa=True,
        desde=hoy - timedelta(days=1),
        hasta=hoy + timedelta(days=1),
    )
    await _promocion(db, evento, tipo="porcentaje", valor="50", activa=False)
    respuesta = await cliente.get("/v1/public/promociones")
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert len(datos) == 1
    assert datos[0]["valor"] == "5" or Decimal(str(datos[0]["valor"])) == Decimal("5")
