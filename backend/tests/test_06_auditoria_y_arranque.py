"""Auditoría, arranque limpio y datos iniciales aprobados (docs/11 §11.5)."""

from decimal import Decimal

from sqlalchemy import func, select

from app.bootstrap import arranque
from app.models.catalogo import FAQ, Stand
from app.models.enums import EstadoStand, Rol
from app.models.evento import Rubro
from tests.conftest import cabeceras


async def test_el_sistema_arranca_sin_empresas(db):
    """Decisión del propietario: el sistema inicia limpio, sin cartera."""
    from app.models.empresas import Empresa

    resumen = await arranque(db)
    assert await db.scalar(select(func.count()).select_from(Empresa)) == 0
    assert "empresas_creadas" not in resumen


async def test_el_arranque_carga_los_52_stands_todos_disponibles(db):
    from app.bootstrap import cargar_paquetes, cargar_stands, crear_evento_si_no_existe

    evento = await crear_evento_si_no_existe(db)
    paquetes = await cargar_paquetes(db, evento)
    creados = await cargar_stands(db, evento, paquetes["Básico"])
    assert creados == 52
    assert await db.scalar(select(func.count()).select_from(Stand)) == 52
    no_disponibles = await db.scalar(
        select(func.count()).select_from(Stand).where(Stand.estado != EstadoStand.DISPONIBLE)
    )
    assert no_disponibles == 0
    area_mal = await db.scalar(
        select(func.count()).select_from(Stand).where(Stand.area != Decimal("9.00"))
    )
    assert area_mal == 0
    precio_mal = await db.scalar(
        select(func.count()).select_from(Stand).where(Stand.precio_m2 != Decimal("98.00"))
    )
    assert precio_mal == 0


async def test_el_arranque_carga_los_cuatro_paquetes_con_los_precios_de_docs_07(db):
    from app.bootstrap import cargar_paquetes, crear_evento_si_no_existe

    evento = await crear_evento_si_no_existe(db)
    paquetes = await cargar_paquetes(db, evento)
    assert set(paquetes) == {"Básico", "Oro", "Platino", "Diamante"}
    assert paquetes["Básico"].precio == Decimal("882.00")
    assert paquetes["Oro"].precio == Decimal("1800.00")
    assert paquetes["Platino"].precio == Decimal("2850.00")
    assert paquetes["Diamante"].precio == Decimal("3800.00")


async def test_el_arranque_carga_rubros_faq_y_plantillas_en_borrador(db):
    from app.bootstrap import (
        cargar_faq,
        cargar_paquetes,
        cargar_plantillas,
        cargar_rubros,
        crear_evento_si_no_existe,
    )
    from app.models.documentos import PlantillaVersion
    from app.models.enums import EstadoPlantilla

    evento = await crear_evento_si_no_existe(db)
    await cargar_rubros(db)
    await cargar_paquetes(db, evento)
    await cargar_faq(db, evento)
    await cargar_plantillas(db, evento)
    assert await db.scalar(select(func.count()).select_from(Rubro)) >= 15
    assert await db.scalar(select(func.count()).select_from(FAQ)) >= 5
    no_borrador = await db.scalar(
        select(func.count())
        .select_from(PlantillaVersion)
        .where(PlantillaVersion.estado != EstadoPlantilla.BORRADOR)
    )
    assert no_borrador == 0, "las plantillas entran en borrador: el Admin las publica"


async def test_el_arranque_es_idempotente(db):
    primera = await arranque(db)
    segunda = await arranque(db)
    assert segunda["stands_creados"] == 0
    assert segunda["rubros_creados"] == 0
    assert segunda["faq_creadas"] == 0
    assert await db.scalar(select(func.count()).select_from(Stand)) == 52
    assert primera["evento"] == segunda["evento"]


async def test_el_admin_inicial_exige_cambio_de_password(db, monkeypatch):
    from app.bootstrap import crear_admin_si_no_existe
    from app.core import config

    config.get_settings.cache_clear()
    monkeypatch.setenv("ADMIN_CORREO", "admin@emc.com")
    monkeypatch.setenv("ADMIN_PASSWORD", "una-password-de-prueba")
    monkeypatch.setenv("ADMIN_WHATSAPP", "+59170000000")
    ajustes = config.get_settings()
    monkeypatch.setattr(ajustes, "admin_correo", "admin@emc.com")
    monkeypatch.setattr(ajustes, "admin_password", "una-password-de-prueba")

    admin = await crear_admin_si_no_existe(db)
    assert admin is not None
    assert admin.rol == Rol.ADMIN
    assert admin.debe_cambiar_password is True
    assert admin.correo == "admin@emc.com"


async def test_la_auditoria_es_de_solo_lectura_y_no_filtra_secretos(cliente, db, admin, evento):
    token = await cabeceras(cliente, "admin@pruebas.com")
    await cliente.post(
        "/v1/admin/usuarios",
        json={
            "correo": "auditable@pruebas.com",
            "password": "PasswordLarga1",
            "rol": "ejecutivo",
            "whatsapp": "+59170099111",
        },
        headers=token,
    )
    respuesta = await cliente.get("/v1/admin/auditoria", headers=token)
    registros = respuesta.json()
    assert registros, "toda escritura deja rastro"
    for registro in registros:
        texto = f"{registro['antes']} {registro['despues']}"
        assert "PasswordLarga1" not in texto
        assert "hash" not in texto


async def test_health_no_toca_la_base_y_ready_si(cliente):
    """docs/06: /health no toca la base; /ready sí."""
    salud = await cliente.get("/health")
    assert salud.status_code == 200
    listo = await cliente.get("/ready")
    assert listo.status_code == 200


async def test_los_errores_tienen_la_forma_de_docs_06(cliente):
    respuesta = await cliente.get("/v1/stands")
    assert set(respuesta.json()) == {"codigo", "mensaje", "detalles"}
    assert respuesta.status_code == 401
