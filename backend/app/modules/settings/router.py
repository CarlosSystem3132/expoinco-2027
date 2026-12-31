"""Rutas de configuración, evento y rubros (RF-11)."""

import uuid

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.core.deps import AdminOEjecutivo, DBSesion, EventoActivo, SoloAdmin
from app.models.enums import Rol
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


# --------------------------------------------- conocimiento oficial (RF-10, docs/08)


from pydantic import BaseModel, ConfigDict, Field  # noqa: E402


class PeticionConocimiento(BaseModel):
    titulo: str = Field(min_length=1, max_length=160)
    texto: str = Field(min_length=1, max_length=4000)
    obligatorio: bool = False
    activa: bool = True


class PeticionEditarConocimiento(BaseModel):
    titulo: str | None = Field(default=None, min_length=1, max_length=160)
    texto: str | None = Field(default=None, min_length=1, max_length=4000)
    obligatorio: bool | None = None
    activa: bool | None = None


class RespuestaConocimiento(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    titulo: str
    texto: str
    obligatorio: bool
    activo: bool


@router.get("/conocimiento", response_model=list[RespuestaConocimiento])
async def conocimiento_oficial(db: DBSesion, usuario: AdminOEjecutivo, evento: EventoActivo):
    """Reglas y conocimiento oficial activo que las apps consumen (RF-10)."""
    from sqlalchemy import select

    from app.models.catalogo import Conocimiento

    filas = (
        await db.scalars(
            select(Conocimiento)
            .where(Conocimiento.evento_id == evento.id, Conocimiento.activo.is_(True))
            .order_by(Conocimiento.obligatorio.desc(), Conocimiento.titulo)
        )
    ).all()
    return [RespuestaConocimiento.model_validate(c) for c in filas]


@router.get("/admin/conocimiento", response_model=list[RespuestaConocimiento])
async def listar_conocimiento(db: DBSesion, admin: SoloAdmin, evento: EventoActivo):
    from sqlalchemy import select

    from app.models.catalogo import Conocimiento

    filas = (
        await db.scalars(
            select(Conocimiento)
            .where(Conocimiento.evento_id == evento.id)
            .order_by(Conocimiento.obligatorio.desc(), Conocimiento.titulo)
        )
    ).all()
    return [RespuestaConocimiento.model_validate(c) for c in filas]


@router.post("/admin/conocimiento", response_model=RespuestaConocimiento, status_code=201)
async def crear_conocimiento(
    datos: PeticionConocimiento, db: DBSesion, admin: SoloAdmin, evento: EventoActivo
):
    """El Admin publica reglas y conocimiento oficiales (RF-10, docs/08)."""
    from app.core.errors import error_prohibido
    from app.models.catalogo import Conocimiento
    from app.modules.audit import service as auditoria

    if admin.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin publica conocimiento oficial.")
    fila = Conocimiento(
        evento_id=evento.id,
        titulo=datos.titulo.strip(),
        texto=datos.texto.strip(),
        obligatorio=datos.obligatorio,
        activo=datos.activa,
    )
    db.add(fila)
    await db.flush()
    auditoria.anotar(
        db,
        actor=admin,
        accion="crear_conocimiento",
        entidad="conocimiento",
        entidad_id=fila.id,
        despues=fila,
        evento_id=evento.id,
    )
    await db.commit()
    return RespuestaConocimiento.model_validate(fila)


@router.patch("/admin/conocimiento/{conocimiento_id}", response_model=RespuestaConocimiento)
async def editar_conocimiento(
    conocimiento_id: uuid.UUID, datos: PeticionEditarConocimiento, db: DBSesion, admin: SoloAdmin
):
    from app.core.errors import error_no_encontrado, error_prohibido
    from app.models.catalogo import Conocimiento
    from app.modules.audit import service as auditoria

    if admin.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin edita el conocimiento oficial.")
    fila = await db.get(Conocimiento, conocimiento_id)
    if fila is None:
        raise error_no_encontrado("Conocimiento")
    antes = auditoria.instantanea(fila)
    for campo, valor in datos.model_dump(exclude_unset=True).items():
        setattr(fila, campo, valor.strip() if isinstance(valor, str) else valor)
    auditoria.anotar(
        db,
        actor=admin,
        accion="editar_conocimiento",
        entidad="conocimiento",
        entidad_id=fila.id,
        antes=antes,
        despues=fila,
    )
    await db.commit()
    return RespuestaConocimiento.model_validate(fila)
