"""Tareas programadas. Las llama un programador externo con secreto (docs/06, RF-28).

Render gratuito no incluye cron, así que estas rutas se invocan desde fuera. Todas son
repetibles sin duplicar. `internal/` solo tiene routers delgados que llaman a los servicios
existentes (AGENTS.md).
"""

from fastapi import APIRouter, Depends

from app.core.deps import DBSesion, EventoActivo, secreto_tareas_valido
from app.modules.internal import tareas_service
from app.modules.reservations import service as reservas_service

router = APIRouter(
    prefix="/internal",
    tags=["internal"],
    dependencies=[Depends(secreto_tareas_valido)],
)


@router.post("/vencimientos")
async def ejecutar_vencimientos(db: DBSesion):
    """Cada minuto: vencimientos de negociaciones y de retenciones (docs/06)."""
    negociaciones = await reservas_service.vencer_negociaciones(db)
    retenciones = await reservas_service.expirar_retenciones(db)
    return {"negociaciones_vencidas": negociaciones, "retenciones_expiradas": retenciones}


@router.post("/minuto")
async def ejecutar_tareas_del_minuto(db: DBSesion, evento: EventoActivo):
    """Cada minuto: vencimientos, avisos de negociación y cola de correo (docs/06)."""
    return await tareas_service.tareas_del_minuto(db, evento=evento)


@router.post("/diario")
async def ejecutar_tareas_diarias(db: DBSesion, evento: EventoActivo):
    """Cada día: cuotas vencidas, respaldo con retención, sin asignar y agente (docs/06)."""
    return await tareas_service.tareas_diarias(db, evento=evento)
