"""Carreras reales de reservas, ejecutables sin PostgreSQL.

`test_07` comprueba la concurrencia contra PostgreSQL (bloqueo de fila). Estas pruebas
complementarias usan un SQLite en archivo con dos conexiones independientes y dos sesiones
que compiten de verdad (`asyncio.gather`): la garantía aquí es el índice único parcial de
`operacion_stand` y el reintento de código de operación, no el bloqueo de fila.
"""

import asyncio
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.errors import APIError
from app.core.security import hash_password
from app.models.catalogo import Stand
from app.models.empresas import Empresa
from app.models.enums import EstadoStand, EstadoUsuario, Origen, Rol
from app.models.evento import Evento
from app.models.operaciones import Operacion, OperacionStand
from app.models.usuarios import Usuario
from app.modules.reservations import repository, schemas, service
from app.modules.reservations.states import Actor


async def _preparar_base(ruta):
    """Base en archivo con NullPool: cada sesión obtiene su propia conexión real."""
    motor = create_async_engine(
        f"sqlite+aiosqlite:///{ruta}", poolclass=NullPool, connect_args={"timeout": 30}
    )
    async with motor.begin() as conexion:
        from app.core.db import Base

        await conexion.run_sync(Base.metadata.create_all)

    fabrica = async_sessionmaker(bind=motor, class_=AsyncSession, expire_on_commit=False)
    async with fabrica() as sesion:
        evento = Evento(
            nombre="EXPOINCO 2027 (carreras)",
            fecha_inicio=date(2027, 4, 21),
            fecha_fin=date(2027, 4, 23),
            lugar="El Alto",
            meta_ocupacion=100,
            activo=True,
        )
        sesion.add(evento)
        await sesion.commit()

        ejecutivo = Usuario(
            correo="carrera@pruebas.com",
            hash=hash_password("PasswordLarga123"),
            rol=Rol.EJECUTIVO,
            whatsapp="+59170000050",
            nombre="Ejecutivo Carrera",
            estado=EstadoUsuario.ACTIVO,
            debe_cambiar_password=False,
            evento_id=evento.id,
        )
        sesion.add(ejecutivo)

        stands = []
        for numero in (1, 2):
            stand = Stand(
                evento_id=evento.id,
                codigo=f"C{numero:02d}",
                numero=numero,
                sector="Sector de carreras",
                area=Decimal("9.00"),
                precio_m2=Decimal("98.00"),
                estado=EstadoStand.DISPONIBLE,
                habilitado=True,
            )
            sesion.add(stand)
            stands.append(stand)

        empresas = []
        for n in (1, 2):
            empresa = Empresa(
                evento_id=evento.id,
                razon_social=f"Empresa carrera {n}",
                correo=f"carrera{n}@empresa-pruebas.com",
                correo_normalizado=f"carrera{n}@empresa-pruebas.com",
                whatsapp=f"+5917500000{n}",
                whatsapp_normalizado=f"+5917500000{n}",
                pais="Bolivia",
                origen=Origen.WEB,
            )
            sesion.add(empresa)
            empresas.append(empresa)
        await sesion.commit()
    return motor, fabrica, evento, ejecutivo, stands, empresas


async def test_dos_reservas_simultaneas_del_mismo_stand_solo_gana_una(tmp_path):
    """Criterio de aceptación de B1, con dos conexiones reales en paralelo."""
    motor, fabrica, evento, _, stands, empresas = await _preparar_base(tmp_path / "mismo.db")
    evento_id, stand_id = evento.id, stands[0].id

    listos = asyncio.Event()
    llegadas = 0
    cerrojo = asyncio.Lock()

    async def reservar(empresa_id) -> str:
        nonlocal llegadas
        async with fabrica() as sesion:
            evento_local = await sesion.get(Evento, evento_id)
            async with cerrojo:
                llegadas += 1
                if llegadas == 2:
                    listos.set()
            await asyncio.wait_for(listos.wait(), timeout=5)
            try:
                await service.confirmar_reserva(
                    sesion,
                    datos=schemas.PeticionConfirmarReserva(
                        empresa_id=empresa_id,
                        stands=[schemas.LineaStand(stand_id=stand_id)],
                        origen=Origen.WEB,
                    ),
                    evento=evento_local,
                    actor=Actor.EMPRESA,
                )
                return "gano"
            except APIError as error:
                return f"conflicto:{error.codigo}"

    resultados = await asyncio.gather(*(reservar(e.id) for e in empresas))
    assert resultados.count("gano") == 1, f"resultados: {resultados}"
    assert sum(1 for r in resultados if r.startswith("conflicto")) == 1

    async with fabrica() as sesion:
        stand = await sesion.get(Stand, stand_id)
        assert stand.estado == EstadoStand.BLOQUEADO
        activas = await sesion.scalar(
            select(func.count())
            .select_from(OperacionStand)
            .where(OperacionStand.stand_id == stand_id, OperacionStand.activo.is_(True))
        )
        assert activas == 1, "solo puede quedar una línea activa"
    await motor.dispose()


async def test_dos_reservas_simultaneas_de_stands_distintos_ganan_las_dos(tmp_path):
    """Dos empresas reservan a la vez stands distintos: ambas deben prosperar.

    Antes de la corrección, el conteo para generar el código de operación podía coincidir y
    una de las dos peticiones moría con un error 500 por código duplicado.
    """
    motor, fabrica, evento, _, stands, empresas = await _preparar_base(tmp_path / "distintos.db")
    evento_id = evento.id
    ids_stands = [s.id for s in stands]

    listos = asyncio.Event()
    llegadas = 0
    cerrojo = asyncio.Lock()

    async def reservar(empresa_id, stand_id) -> str:
        nonlocal llegadas
        async with fabrica() as sesion:
            evento_local = await sesion.get(Evento, evento_id)
            async with cerrojo:
                llegadas += 1
                if llegadas == 2:
                    listos.set()
            await asyncio.wait_for(listos.wait(), timeout=5)
            try:
                operacion = await service.confirmar_reserva(
                    sesion,
                    datos=schemas.PeticionConfirmarReserva(
                        empresa_id=empresa_id,
                        stands=[schemas.LineaStand(stand_id=stand_id)],
                        origen=Origen.WEB,
                    ),
                    evento=evento_local,
                    actor=Actor.EMPRESA,
                )
                return f"gano:{operacion.codigo}"
            except APIError as error:
                return f"conflicto:{error.codigo}"

    resultados = await asyncio.gather(
        reservar(empresas[0].id, ids_stands[0]),
        reservar(empresas[1].id, ids_stands[1]),
    )
    ganadoras = [r for r in resultados if r.startswith("gano")]
    assert len(ganadoras) == 2, f"las dos deben ganar: {resultados}"
    codigos = {r.split(":", 1)[1] for r in ganadoras}
    assert len(codigos) == 2, f"los códigos no pueden repetirse: {codigos}"
    await motor.dispose()


async def test_el_codigo_de_operacion_duplicado_reintenta_sin_error(tmp_path, monkeypatch):
    """Si el generador entrega un código ya existente, se reintenta: nunca un 500."""
    motor, fabrica, evento, _, stands, empresas = await _preparar_base(tmp_path / "codigo.db")
    async with fabrica() as sesion:
        evento_local = await sesion.get(Evento, evento.id)

        # Primera reserva normal: crea el código OP-000001.
        primera = await service.confirmar_reserva(
            sesion,
            datos=schemas.PeticionConfirmarReserva(
                empresa_id=empresas[0].id,
                stands=[schemas.LineaStand(stand_id=stands[0].id)],
                origen=Origen.WEB,
            ),
            evento=evento_local,
            actor=Actor.EMPRESA,
        )
        assert primera.codigo == "OP-000001"

        # El generador se estropea y devuelve primero un código repetido.
        original = repository.generar_codigo
        llamadas = {"n": 0}

        async def generar_con_choice(db, prefijo="OP"):
            llamadas["n"] += 1
            if llamadas["n"] == 1:
                return "OP-000001"  # duplicado: debe reintentar
            return await original(db, prefijo)

        monkeypatch.setattr(repository, "generar_codigo", generar_con_choice)

        segunda = await service.confirmar_reserva(
            sesion,
            datos=schemas.PeticionConfirmarReserva(
                empresa_id=empresas[1].id,
                stands=[schemas.LineaStand(stand_id=stands[1].id)],
                origen=Origen.WEB,
            ),
            evento=evento_local,
            actor=Actor.EMPRESA,
        )
        assert segunda.codigo != primera.codigo
        assert llamadas["n"] >= 2, "hubo reintento tras el código duplicado"
        total = await sesion.scalar(select(func.count()).select_from(Operacion))
        assert total == 2
    await motor.dispose()
