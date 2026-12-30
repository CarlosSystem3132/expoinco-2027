"""Tareas programadas. Las llama un programador externo con secreto (docs/06, RF-28).

Render gratuito no incluye cron, así que estas rutas se invocan desde fuera. Todas son
repetibles sin duplicar.
"""
from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.deps import DBSesion, secreto_tareas_valido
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
