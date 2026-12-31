"""Rutas de indicadores, reportes y respaldos (RF-01, RF-12, RF-23)."""

import uuid

from fastapi import APIRouter
from fastapi.responses import PlainTextResponse

from app.core.deps import AdminOEjecutivo, DBSesion, EventoActivo, SoloAdmin
from app.modules.reports import respaldos_service, service

router = APIRouter(tags=["reportes"])


@router.get("/admin/inicio")
async def inicio_admin(db: DBSesion, admin: SoloAdmin, evento: EventoActivo):
    """Indicadores, embudo, carga por ejecutivo y alertas con contador (RF-01)."""
    return await service.indicadores_inicio(db, evento=evento)


@router.get("/admin/reportes/ocupacion")
async def reporte_ocupacion(db: DBSesion, admin: SoloAdmin, evento: EventoActivo):
    return await service.reporte_ocupacion(db, evento=evento)


@router.get("/admin/reportes/ventas")
async def reporte_ventas(db: DBSesion, admin: SoloAdmin, evento: EventoActivo):
    return await service.reporte_ventas_cobros(db, evento=evento)


@router.get("/admin/reportes/embudo")
async def reporte_embudo(db: DBSesion, admin: SoloAdmin, evento: EventoActivo):
    return await service.reporte_embudo(db, evento=evento)


@router.get("/admin/reportes/desempeno")
async def reporte_desempeno(db: DBSesion, admin: SoloAdmin, evento: EventoActivo):
    return await service.reporte_desempeno(db, evento=evento)


@router.get("/admin/reportes/{tipo}/exportar", response_class=PlainTextResponse)
async def exportar_reporte_admin(tipo: str, db: DBSesion, admin: SoloAdmin, evento: EventoActivo):
    contenido = await service.exportar_reporte(db, evento=evento, tipo=tipo, usuario=admin)
    return PlainTextResponse(
        contenido,
        headers={"Content-Disposition": f'attachment; filename="reporte-{tipo}.csv"'},
        media_type="text/csv; charset=utf-8",
    )


@router.get("/mis-reportes")
async def mis_reportes(db: DBSesion, usuario: AdminOEjecutivo, evento: EventoActivo):
    """Ocupación general, oportunidades, ventas y progreso del ejecutivo (RF-23)."""
    return await service.mis_reportes(db, usuario=usuario, evento=evento)


@router.get("/mis-reportes/exportar", response_class=PlainTextResponse)
async def exportar_mis_ventas(db: DBSesion, usuario: AdminOEjecutivo, evento: EventoActivo):
    contenido = await service.exportar_reporte(
        db, evento=evento, tipo="mis-ventas", usuario=usuario
    )
    return PlainTextResponse(
        contenido,
        headers={"Content-Disposition": 'attachment; filename="mis-ventas.csv"'},
        media_type="text/csv; charset=utf-8",
    )


# ------------------------------------------------------------------------ respaldos


@router.post("/admin/respaldos", status_code=201)
async def generar_respaldo(db: DBSesion, admin: SoloAdmin, evento: EventoActivo):
    """Excel con empresas, seguimiento, ventas y ejecutivos (RF-23)."""
    return await respaldos_service.generar_respaldo(db, actor=admin, evento=evento)


@router.get("/admin/respaldos")
async def listar_respaldos(db: DBSesion, admin: SoloAdmin):
    return await respaldos_service.listar_respaldos(db)


@router.post("/admin/respaldos/{archivo_id}/restaurar")
async def restaurar_respaldo(
    archivo_id: uuid.UUID, db: DBSesion, admin: SoloAdmin, evento: EventoActivo
):
    """Restauración conservadora: reincorpora solo empresas que falten (criterio de B5)."""
    return await respaldos_service.restaurar_respaldo(
        db, archivo_id=archivo_id, actor=admin, evento=evento
    )
