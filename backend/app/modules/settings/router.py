"""Rutas de configuración, evento y rubros (RF-11)."""
import uuid

from fastapi import APIRouter, status
from pydantic import BaseModel, Field

from app.core.deps import AdminOEjecutivo, DBSesion, EventoActivo, SoloAdmin
from app.modules.settings import repository, schemas, service

router = APIRouter(tags=["configuracion"])


class PeticionRubro(BaseModel):
    nombre: str = Field(min_length=1, max_length=120)
    orden: int = Field(default=0, ge=0)


class RespuestaRubro(BaseModel):
    id: uuid.UUID
    nombre: str
    orden: int
    activo: bool

    model_config = {"from_attributes": True}


@router.get("/admin/eventos", response_model=list[schemas.RespuestaEvento])
async def listar_eventos(db: DBSesion, admin: SoloAdmin):
    return await repository.listar_eventos(db)


@router.post("/admin/eventos", response_model=schemas.RespuestaEvento, status_code=201)
async def crear_evento(datos: schemas.PeticionEvento, db: DBSesion, admin: SoloAdmin):
    return await service.crear_evento(db, datos=datos, actor=admin)


@router.get("/public/evento", response_model=schemas.RespuestaEvento, tags=["publico"])
def evento_publico(evento: EventoActivo):
    """Datos públicos del evento para el sitio (RF-17)."""
    return evento


@router.get("/admin/configuracion", response_model=list[schemas.RespuestaConfiguracion])
async def listar_configuracion(db: DBSesion, admin: SoloAdmin):
    return await repository.listar_configuracion(db)


@router.put("/admin/configuracion", response_model=schemas.RespuestaConfiguracion)
async def guardar_configuracion(
    datos: schemas.PeticionConfiguracion, db: DBSesion, admin: SoloAdmin, evento: EventoActivo
):
    return await service.guardar_configuracion(
        db, clave=datos.clave, valor=datos.valor, actor=admin, evento_id=evento.id
    )


@router.get("/admin/configuracion/claves")
def claves_conocidas(admin: SoloAdmin):
    return [{"clave": k, "descripcion": v} for k, v in service.CLAVES_CONOCIDAS.items()]


@router.get("/parametros")
def parametros(usuario: AdminOEjecutivo):
    """Reglas vigentes que consumen el panel y la app (docs/11 §2.11)."""
    return service.parametros_vigentes()


@router.get("/rubros", response_model=list[RespuestaRubro])
async def listar_rubros(db: DBSesion, usuario: AdminOEjecutivo, solo_activos: bool = True):
    return await repository.listar_rubros(db, solo_activos=solo_activos)


@router.post("/admin/rubros", response_model=RespuestaRubro, status_code=201)
async def crear_rubro(datos: PeticionRubro, db: DBSesion, admin: SoloAdmin):
    return await service.crear_rubro(db, nombre=datos.nombre, orden=datos.orden, actor=admin)


@router.delete("/admin/rubros/{rubro_id}", response_model=RespuestaRubro)
async def desactivar_rubro(rubro_id: uuid.UUID, db: DBSesion, admin: SoloAdmin):
    return await service.desactivar_rubro(db, rubro_id=rubro_id, actor=admin)
