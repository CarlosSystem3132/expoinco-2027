"""Rutas de importación y exportación CSV de empresas (RF-02, RF-19)."""

from fastapi import APIRouter
from fastapi.responses import PlainTextResponse

from app.core.deps import AdminOEjecutivo, DBSesion, EventoActivo
from app.modules.companies.schemas import PeticionImportarCsv, RespuestaImportacion
from app.modules.imports import service

router = APIRouter(tags=["empresas"])


@router.get("/empresas/modelo-csv", response_class=PlainTextResponse)
async def descargar_modelo_csv(usuario: AdminOEjecutivo):
    """Modelo oficial con las columnas de docs/03 «Importar»."""
    return PlainTextResponse(
        service.modelo_csv(),
        headers={"Content-Disposition": 'attachment; filename="modelo-empresas.csv"'},
        media_type="text/csv; charset=utf-8",
    )


@router.post("/empresas/importar", response_model=RespuestaImportacion)
async def importar_empresas_csv(
    datos: PeticionImportarCsv, db: DBSesion, usuario: AdminOEjecutivo, evento: EventoActivo
):
    """confirmar=false: vista previa sin guardar. confirmar=true: importa y resume."""
    service.exigir_puede_importar(usuario)
    return await service.importar_csv(db, datos=datos, evento=evento, actor=usuario)


@router.get("/empresas/exportar", response_class=PlainTextResponse)
async def exportar_empresas_csv(db: DBSesion, usuario: AdminOEjecutivo, evento: EventoActivo):
    contenido = await service.exportar_csv(db, evento_id=evento.id, usuario=usuario)
    return PlainTextResponse(
        contenido,
        headers={"Content-Disposition": 'attachment; filename="empresas.csv"'},
        media_type="text/csv; charset=utf-8",
    )
