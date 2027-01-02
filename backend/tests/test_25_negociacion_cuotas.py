"""Cuotas pactadas en la negociación y documento de detalle (petición del propietario).

Flujo pedido: para el pago en 2 cuotas se ingresan el monto de la primera cuota y la
fecha comprometida de la segunda cuota o saldo, el descuento permitido se aplica, se
genera el documento con los detalles de la negociación y se adjunta el comprobante.
"""

from datetime import timedelta
from decimal import Decimal

import pytest

from app.core.errors import APIError
from app.core.security import ahora
from app.models.enums import EstadoStand, Origen
from app.modules.companies import schemas as empresas_schemas
from app.modules.companies import service as empresas_service
from app.modules.documents import service as documentos_service
from app.modules.reservations import schemas, service


async def _empresa_y_stand(db, evento, admin, n):
    from app.models.catalogo import Stand

    stand = Stand(
        evento_id=evento.id,
        codigo=f"CU{n:02d}",
        numero=200 + n,
        sector="Sector de cuotas",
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
            razon_social=f"Inmobiliaria Cuotas {n}",
            correo=f"cuotas{n}@empresa.com",
            whatsapp=f"+59177100{n:03d}",
            pais="Bolivia",
            sin_asignar=True,
        ),
        evento=evento,
        actor=admin,
    )
    return empresa, stand


async def test_2_cuotas_pacta_monto_y_fecha_de_la_segunda_cuota(db, evento, admin, ejecutivo):
    empresa, stand = await _empresa_y_stand(db, evento, admin, 1)
    precio = Decimal("9.00") * Decimal("98.00")  # 882.00
    operacion = await service.iniciar_negociacion(
        db,
        datos=schemas.PeticionIniciarNegociacion(
            empresa_id=empresa.id,
            stands=[schemas.LineaStand(stand_id=stand.id)],
            origen=Origen.LOCAL,
            forma_pago="2_cuotas",
            monto_primera_cuota=precio / 2,
            fecha_compromiso_saldo=(ahora() + timedelta(days=10)).date(),
        ),
        evento=evento,
        usuario=ejecutivo,
    )
    assert Decimal(operacion.monto_primera_cuota) == Decimal("441.00")
    assert operacion.fecha_compromiso_saldo == (ahora() + timedelta(days=10)).date()

    saldo = None
    from app.modules.reservations import pagos_service

    saldo = await pagos_service.saldo_de_operacion(db, operacion=operacion, evento=evento)
    assert saldo["fecha_compromiso_saldo"] == operacion.fecha_compromiso_saldo.isoformat()
    assert saldo["compromiso_vencido"] is False


async def test_primera_cuota_pactada_menor_al_50_se_rechaza(db, evento, admin, ejecutivo):
    empresa, stand = await _empresa_y_stand(db, evento, admin, 2)
    with pytest.raises(APIError) as error:
        await service.iniciar_negociacion(
            db,
            datos=schemas.PeticionIniciarNegociacion(
                empresa_id=empresa.id,
                stands=[schemas.LineaStand(stand_id=stand.id)],
                origen=Origen.LOCAL,
                forma_pago="2_cuotas",
                monto_primera_cuota=Decimal("100.00"),
            ),
            evento=evento,
            usuario=ejecutivo,
        )
    assert error.value.codigo == "cuota_insuficiente"


async def test_fecha_compromiso_posterior_al_tope_se_rechaza(db, evento, admin, ejecutivo):
    empresa, stand = await _empresa_y_stand(db, evento, admin, 3)
    # Tope del saldo por defecto: 15 días antes de la feria; el evento de prueba
    # empieza pronto, así que una fecha muy futura debe rechazarse.
    with pytest.raises(APIError) as error:
        await service.iniciar_negociacion(
            db,
            datos=schemas.PeticionIniciarNegociacion(
                empresa_id=empresa.id,
                stands=[schemas.LineaStand(stand_id=stand.id)],
                origen=Origen.LOCAL,
                forma_pago="2_cuotas",
                fecha_compromiso_saldo=(ahora() + timedelta(days=900)).date(),
            ),
            evento=evento,
            usuario=ejecutivo,
        )
    assert error.value.codigo in ("fecha_compromiso_fuera_de_tope", "fecha_compromiso_pasada")


async def test_cuotas_sin_forma_de_pago_se_rechazan(db, evento, admin, ejecutivo):
    empresa, stand = await _empresa_y_stand(db, evento, admin, 4)
    with pytest.raises(APIError) as error:
        await service.iniciar_negociacion(
            db,
            datos=schemas.PeticionIniciarNegociacion(
                empresa_id=empresa.id,
                stands=[schemas.LineaStand(stand_id=stand.id)],
                origen=Origen.LOCAL,
                forma_pago="contado",
                monto_primera_cuota=Decimal("441.00"),
            ),
            evento=evento,
            usuario=ejecutivo,
        )
    assert error.value.codigo == "cuotas_sin_forma_de_pago"


async def test_documento_con_detalles_de_negociacion(db, evento, admin, ejecutivo):
    empresa, stand = await _empresa_y_stand(db, evento, admin, 5)
    precio = Decimal("882.00")
    operacion = await service.iniciar_negociacion(
        db,
        datos=schemas.PeticionIniciarNegociacion(
            empresa_id=empresa.id,
            stands=[schemas.LineaStand(stand_id=stand.id)],
            origen=Origen.LOCAL,
            forma_pago="2_cuotas",
            monto_primera_cuota=precio / 2,
            fecha_compromiso_saldo=(ahora() + timedelta(days=10)).date(),
        ),
        evento=evento,
        usuario=ejecutivo,
    )
    documento, pdf = await documentos_service.generar_documento_negociacion(
        db, operacion_id=operacion.id, actor=admin, evento=evento
    )
    assert pdf.startswith(b"%PDF")
    assert documento.operacion_id == operacion.id
    assert documento.plantilla_version_id is None
    assert documento.archivo_id is not None
    # El detalle guardado incluye la primera cuota pactada y la fecha del saldo.
    import json

    datos = json.loads(documento.datos)
    assert "Primera cuota pactada" in datos["cuerpo_html"]
    assert "Fecha comprometida de la segunda cuota" in datos["cuerpo_html"]
    assert "CU05" in datos["cuerpo_html"]
