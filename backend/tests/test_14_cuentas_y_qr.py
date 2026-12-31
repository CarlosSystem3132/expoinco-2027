"""Cuentas bancarias y QR de pago (RF-34, RF-35)."""

from datetime import date, timedelta

from app.modules.settings import cuentas_schemas, cuentas_service


async def _cuenta(**extra):
    base = {
        "banco": "Banco Unión",
        "titular": "EMC Producciones S.R.L.",
        "numero": "1000-2000-3000",
        "tipo_cuenta": "Cuenta corriente",
        "moneda": "USD",
        "instrucciones": "Adjunte el comprobante al ejecutivo.",
    }
    base.update(extra)
    return cuentas_schemas.PeticionCuentaPago(**base)


async def test_el_admin_registra_cuentas_y_la_app_solo_ve_las_activas(
    db, evento, admin, ejecutivo, cliente
):
    from tests.conftest import cabeceras

    activa = await cuentas_service.crear(
        db, datos=await _cuenta(), actor=admin, evento_id=evento.id
    )
    inactiva = await cuentas_service.crear(
        db,
        datos=await _cuenta(banco="Banco Mercantil", numero="4000-5000", activa=False),
        actor=admin,
        evento_id=evento.id,
    )
    assert activa.activa is True and inactiva.activa is False

    sin_sesion = await cliente.get("/v1/cuentas")
    assert sin_sesion.status_code == 401, "la app exige sesión"

    token = await cabeceras(cliente, "ejecutivo1@pruebas.com")
    respuesta = await cliente.get("/v1/cuentas", headers=token)
    assert respuesta.status_code == 200
    bancos = [c["banco"] for c in respuesta.json()]
    assert bancos == ["Banco Unión"], "solo las activas (RF-35)"


async def test_listar_activas_filtra_y_marca_qr_por_vencer(db, evento, admin):
    proximo = date.today() + timedelta(days=3)
    por_vencer = await cuentas_service.crear(
        db,
        datos=await _cuenta(banco="Banco con QR", qr_vence=proximo),
        actor=admin,
        evento_id=evento.id,
    )
    assert cuentas_service.qr_por_vencer(por_vencer) is True

    lejano = await cuentas_service.crear(
        db,
        datos=await _cuenta(
            banco="Banco sin prisa", numero="999", qr_vence=date.today() + timedelta(days=90)
        ),
        actor=admin,
        evento_id=evento.id,
    )
    assert cuentas_service.qr_por_vencer(lejano) is False

    activas = await cuentas_service.listar(db, evento_id=evento.id, solo_activas=True)
    assert {c.banco for c in activas} == {"Banco con QR", "Banco sin prisa"}

    todas = await cuentas_service.listar(db, evento_id=evento.id, solo_activas=False)
    assert len(todas) == 2


async def test_editar_y_desactivar_cuenta(db, evento, admin):
    cuenta = await cuentas_service.crear(
        db, datos=await _cuenta(), actor=admin, evento_id=evento.id
    )
    editada = await cuentas_service.editar(
        db,
        cuenta_id=cuenta.id,
        datos=cuentas_schemas.PeticionEditarCuentaPago(titular="EMC Producciones"),
        actor=admin,
    )
    assert editada.titular == "EMC Producciones"

    desactivada = await cuentas_service.cambiar_activacion(
        db, cuenta_id=cuenta.id, activa=False, actor=admin
    )
    assert desactivada.activa is False
    activas = await cuentas_service.listar(db, evento_id=evento.id, solo_activas=True)
    assert activas == []
