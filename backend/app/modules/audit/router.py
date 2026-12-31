"""Auditoría: solo lectura y solo para el Admin (docs/03 «Auditoría», RF-12)."""

import uuid

from fastapi import APIRouter
from fastapi.responses import PlainTextResponse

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
    accion: str | None = None,
    desde: str | None = None,
    hasta: str | None = None,
    limite: int = 100,
    desplazamiento: int = 0,
):
    """Filtros de docs/03: fecha, usuario, acción y entidad. Solo lectura."""
    registros = await service.listar(
        db,
        entidad=entidad,
        entidad_id=entidad_id,
        actor_id=actor_id,
        accion=accion,
        desde=desde,
        hasta=hasta,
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


@router.get("/admin/auditoria/exportar", response_class=PlainTextResponse)
async def exportar_auditoria(
    db: DBSesion,
    admin: SoloAdmin,
    desde: str | None = None,
    hasta: str | None = None,
    entidad: str | None = None,
    limite: int = 1000,
):
    """Auditoría exportable en CSV, solo lectura (RF-12, docs/03 «Auditoría»)."""
    import csv
    import io

    from app.modules.audit import service as auditoria_service

    registros = await auditoria_service.listar(
        db, desde=desde, hasta=hasta, entidad=entidad, limite=limite
    )
    salida = io.StringIO()
    escritor = csv.writer(salida)
    escritor.writerow(["fecha", "usuario", "accion", "entidad", "entidad_id", "detalle", "motivo"])
    for r in registros:
        escritor.writerow(
            [
                r.creado_en.isoformat(),
                r.actor_nombre or "",
                r.accion,
                r.entidad,
                r.entidad_id or "",
                (r.despues or "")[:500],
                r.motivo or "",
            ]
        )
    return PlainTextResponse(
        salida.getvalue(),
        headers={"Content-Disposition": 'attachment; filename="auditoria.csv"'},
        media_type="text/csv; charset=utf-8",
    )
