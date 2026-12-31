"""Concurrencia real: dos reservas simultáneas sobre el mismo stand.

Solo se ejecuta contra PostgreSQL, que es el motor de producción. Con SQLite la prueba se
omite, porque ese motor no tiene bloqueo de fila y la simultaneidad no es real.
"""

import asyncio
import os
import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.errors import APIError
from app.models.empresas import Empresa
from app.models.enums import Origen
from app.models.evento import Evento
from app.modules.reservations import schemas, service
from app.modules.reservations.states import Actor

pytestmark = pytest.mark.skipif(
    not os.environ.get("DATABASE_URL_TEST", "").startswith("postgresql"),
    reason="La concurrencia real solo se comprueba contra PostgreSQL (defina DATABASE_URL_TEST)",
)


async def test_dos_reservas_simultaneas_del_mismo_stand_y_solo_gana_una(engine, db, evento, stands):
    """Criterio de aceptación de B1: «Reservas simultáneas: gana una»."""
    empresas = []
    for n in range(2):
        empresa = Empresa(
            evento_id=evento.id,
            razon_social=f"Concurrente {n}",
            correo=f"c{n}@x.bo",
            correo_normalizado=f"c{n}@x.bo",
            whatsapp=f"+5917400000{n}",
            whatsapp_normalizado=f"+5917400000{n}",
            pais="Bolivia",
            origen=Origen.WEB,
        )
        db.add(empresa)
        empresas.append(empresa)
    await db.commit()
    evento_id, stand_id = evento.id, stands[0].id

    fabrica = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    listos = asyncio.Event()
    llegadas = 0
    cerrojo = asyncio.Lock()

    async def reservar(empresa_id: uuid.UUID) -> str:
        nonlocal llegadas
        async with fabrica() as sesion:
            evento_local = await sesion.get(Evento, evento_id)
            # Las dos peticiones salen a la vez: se sincronizan en el mismo punto.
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

    # El stand queda Bloqueado y con una sola línea activa: ganó exactamente una reserva.
    from sqlalchemy import func, select

    from app.models.enums import EstadoStand
    from app.models.operaciones import OperacionStand

    await db.refresh(stands[0])
    assert stands[0].estado == EstadoStand.BLOQUEADO
    activas = await db.scalar(
        select(func.count())
        .select_from(OperacionStand)
        .where(OperacionStand.stand_id == stands[0].id, OperacionStand.activo.is_(True))
    )
    assert activas == 1
