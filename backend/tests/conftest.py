"""Preparación de las pruebas, con base de datos asíncrona.

La base de pruebas se define con DATABASE_URL_TEST. Si no existe, se usa un SQLite en
memoria con aiosqlite: los índices únicos parciales están declarados para los dos motores,
de modo que las reglas de docs/07 se comprueban igual. La prueba de concurrencia real
necesita PostgreSQL y se omite si la base no lo es.
"""

import os
from datetime import date
from decimal import Decimal

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

os.environ.setdefault("JWT_SECRET", "secreto-de-pruebas-no-usar-en-produccion")
os.environ.setdefault("ENTORNO", "prueba")
os.environ.setdefault("SECRETO_TAREAS", "secreto-tareas-de-pruebas")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite://")

from app.core.db import Base, get_db
from app.core.security import hash_password
from app.main import crear_app
from app.models.catalogo import Paquete, PaqueteBeneficio, Stand
from app.models.enums import EstadoStand, EstadoUsuario, Origen, Rol
from app.models.evento import Evento
from app.models.usuarios import Usuario

URL_PRUEBAS = os.environ.get("DATABASE_URL_TEST", "sqlite+aiosqlite://")


@pytest_asyncio.fixture
async def engine():
    if URL_PRUEBAS.startswith("sqlite"):
        motor = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool, future=True)
    else:
        motor = create_async_engine(URL_PRUEBAS, future=True)
    async with motor.begin() as conexion:
        await conexion.run_sync(Base.metadata.create_all)
    yield motor
    async with motor.begin() as conexion:
        await conexion.run_sync(Base.metadata.drop_all)
    await motor.dispose()


@pytest_asyncio.fixture
async def db(engine) -> AsyncSession:
    fabrica = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with fabrica() as sesion:
        yield sesion
    # Se vacían todas las tablas entre pruebas para que sean independientes.
    async with engine.begin() as conexion:

        def _vacias(sync_conn):
            for tabla in reversed(Base.metadata.sorted_tables):
                sync_conn.execute(tabla.delete())

        await conexion.run_sync(_vacias)


@pytest_asyncio.fixture
async def evento(db):
    nuevo = Evento(
        nombre="EXPOINCO 2027 (pruebas)",
        fecha_inicio=date(2027, 4, 21),
        fecha_fin=date(2027, 4, 23),
        lugar="El Alto",
        meta_ocupacion=100,
        activo=True,
    )
    db.add(nuevo)
    await db.commit()
    return nuevo


async def _crear_usuario(db, evento, correo, rol, whatsapp, nombre):
    usuario = Usuario(
        correo=correo,
        hash=hash_password("PasswordLarga123"),
        rol=rol,
        whatsapp=whatsapp,
        nombre=nombre,
        estado=EstadoUsuario.ACTIVO,
        debe_cambiar_password=False,
        evento_id=evento.id,
    )
    db.add(usuario)
    await db.commit()
    return usuario


@pytest_asyncio.fixture
async def admin(db, evento):
    return await _crear_usuario(db, evento, "admin@pruebas.com", Rol.ADMIN, "+59170000001", "Admin")


@pytest_asyncio.fixture
async def ejecutivo(db, evento):
    return await _crear_usuario(
        db, evento, "ejecutivo1@pruebas.com", Rol.EJECUTIVO, "+59170000002", "Ejecutivo Uno"
    )


@pytest_asyncio.fixture
async def otro_ejecutivo(db, evento):
    return await _crear_usuario(
        db, evento, "ejecutivo2@pruebas.com", Rol.EJECUTIVO, "+59170000003", "Ejecutivo Dos"
    )


@pytest_asyncio.fixture
async def stands(db, evento):
    creados = []
    for numero in range(1, 7):
        stand = Stand(
            evento_id=evento.id,
            codigo=f"S{numero:02d}",
            numero=numero,
            sector="Sector de pruebas",
            area=Decimal("9.00"),
            precio_m2=Decimal("98.00"),
            estado=EstadoStand.DISPONIBLE,
            habilitado=True,
        )
        db.add(stand)
        creados.append(stand)
    await db.commit()
    return creados


@pytest_asyncio.fixture
async def paquetes(db, evento):
    datos = [
        ("Básico", Decimal("882.00"), 1),
        ("Oro", Decimal("1800.00"), 1),
        ("Platino", Decimal("2850.00"), 2),
        ("Diamante", Decimal("3800.00"), 3),
    ]
    salida = {}
    for orden, (nombre, precio, incluidos) in enumerate(datos):
        paquete = Paquete(
            evento_id=evento.id,
            nombre=nombre,
            precio=precio,
            stands_incluidos=incluidos,
            aplica_a="stand" if incluidos == 1 else "paquete",
            activo=True,
            orden=orden,
        )
        paquete.beneficios.append(
            PaqueteBeneficio(posicion_stand=1, texto=f"Beneficio {nombre}", orden=0)
        )
        db.add(paquete)
        salida[nombre] = paquete
    await db.commit()
    return salida


@pytest_asyncio.fixture
async def cliente(db):
    """Cliente HTTP asíncrono que comparte la sesión de la prueba."""
    aplicacion = crear_app()

    async def _get_db():
        yield db

    aplicacion.dependency_overrides[get_db] = _get_db
    transporte = ASGITransport(app=aplicacion)
    async with AsyncClient(transport=transporte, base_url="http://pruebas") as http:
        yield http


async def cabeceras(cliente: AsyncClient, correo: str, password: str = "PasswordLarga123") -> dict:
    respuesta = await cliente.post("/v1/auth/login", json={"correo": correo, "password": password})
    assert respuesta.status_code == 200, respuesta.text
    return {"Authorization": f"Bearer {respuesta.json()['access_token']}"}


async def crear_empresa(db, evento, n: int = 1):
    """Empresa de prueba real: la clave foránea de la operación lo exige.

    Compartida por todas las pruebas que necesitan cartera (antes estaba duplicada).
    """
    from app.models.empresas import Empresa

    empresa = Empresa(
        evento_id=evento.id,
        razon_social=f"Empresa de prueba {n} S.R.L.",
        correo=f"compras{n}@empresa-pruebas.com",
        correo_normalizado=f"compras{n}@empresa-pruebas.com",
        whatsapp=f"+59171000{n:03d}",
        whatsapp_normalizado=f"+59171000{n:03d}",
        pais="Bolivia",
        origen=Origen.WEB,
    )
    db.add(empresa)
    await db.commit()
    return empresa
