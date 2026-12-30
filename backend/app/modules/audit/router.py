"""Auditoría: solo lectura y solo para el Admin (docs/03 «Auditoría», RF-12)."""
import uuid

from fastapi import APIRouter

from app.core.deps import DBSesion, SoloAdmin
from app.modules.audit import service

router = APIRouter(tags=["auditoria"])


@router.get("/admin/auditoria")
async def listar_auditoria(
    db: DBSesion,
    admin: SoloAdmin,
    entidad: str | None = None,
    entidad_id: str | None = None,
    actor_id: uuid.UUID | None = None,
    limite: int = 100,
    desplazamiento: int = 0,
):
    registros = await service.listar(
        db,
        entidad=entidad,
        entidad_id=entidad_id,
        actor_id=actor_id,
        limite=limite,
        desplazamiento=desplazamiento,
    )
    return [
        {
            "id": r.id,
            "fecha": r.creado_en,
            "actor": r.actor_nombre,
            "accion": r.accion,
            "entidad": r.entidad,
            "entidad_id": r.entidad_id,
            "antes": r.antes,
            "despues": r.despues,
            "motivo": r.motivo,
        }
        for r in registros
    ]
