"""Rutas de la cartera de empresas. Prefijo /v1 (docs/06, RF-02, RF-19)."""

import uuid

from fastapi import APIRouter

from app.core.deps import AdminOEjecutivo, DBSesion, EventoActivo, SoloAdmin
from app.models.enums import EstadoEmpresa
from app.modules.companies import repository, schemas, service

router = APIRouter(tags=["empresas"])


async def _respuesta(db, empresa) -> schemas.RespuestaEmpresa:
    salida = schemas.RespuestaEmpresa.model_validate(empresa)
    salida.sin_seguimiento = not await repository.tiene_seguimiento_visible(db, empresa.id)
    return salida


@router.get("/empresas", response_model=list[schemas.RespuestaEmpresa])
async def listar_empresas(
    db: DBSesion,
    usuario: AdminOEjecutivo,
    evento: EventoActivo,
    estado: EstadoEmpresa | None = None,
    rubro_id: uuid.UUID | None = None,
    sin_asignar: bool = False,
    busqueda: str | None = None,
    limite: int = 100,
    desplazamiento: int = 0,
):
    """El ejecutivo ve solo su cartera; el Admin, todas (docs/07)."""
    propietario_id = None if usuario.rol.value == "admin" else usuario.id
    empresas = await repository.listar(
        db,
        evento_id=evento.id,
        propietario_id=propietario_id,
        estado=estado,
        rubro_id=rubro_id,
        sin_asignar=sin_asignar,
        busqueda=busqueda,
        limite=limite,
        desplazamiento=desplazamiento,
    )
    return [await _respuesta(db, e) for e in empresas]


@router.post("/empresas", response_model=schemas.RespuestaEmpresa, status_code=201)
async def crear_empresa(
    datos: schemas.PeticionCrearEmpresa,
    db: DBSesion,
    usuario: AdminOEjecutivo,
    evento: EventoActivo,
):
    empresa = await service.crear_empresa(db, datos=datos, evento=evento, actor=usuario)
    return await _respuesta(db, empresa)


@router.get("/empresas/{empresa_id}")
async def ficha_empresa(empresa_id: uuid.UUID, db: DBSesion, usuario: AdminOEjecutivo):
    ficha = await service.ficha_empresa(db, empresa_id=empresa_id, actor=usuario)
    return {
        "empresa": await _respuesta(db, ficha["empresa"]),
        "seguimiento": [
            schemas.RespuestaSeguimiento.model_validate(s) for s in ficha["seguimiento"]
        ],
        "ventas": [
            {
                "id": v.id,
                "codigo": v.codigo,
                "fase": v.fase.value,
                "total": str(v.total),
                "fecha": v.creado_en,
            }
            for v in ficha["ventas"]
        ],
        "sin_seguimiento": ficha["sin_seguimiento"],
    }


@router.patch("/empresas/{empresa_id}", response_model=schemas.RespuestaEmpresa)
async def editar_empresa(
    empresa_id: uuid.UUID,
    datos: schemas.PeticionEditarEmpresa,
    db: DBSesion,
    usuario: AdminOEjecutivo,
):
    empresa = await service.editar_empresa(db, empresa_id=empresa_id, datos=datos, actor=usuario)
    return await _respuesta(db, empresa)


@router.post("/empresas/{empresa_id}/descartar", response_model=schemas.RespuestaEmpresa)
async def descartar_empresa(
    empresa_id: uuid.UUID, datos: schemas.PeticionDescartarEmpresa, db: DBSesion, admin: SoloAdmin
):
    empresa = await service.descartar_empresa(
        db, empresa_id=empresa_id, motivo=datos.motivo, actor=admin
    )
    return await _respuesta(db, empresa)


@router.post("/empresas/{empresa_id}/reasignar", response_model=schemas.RespuestaEmpresa)
async def reasignar_empresa(
    empresa_id: uuid.UUID, datos: schemas.PeticionReasignarEmpresa, db: DBSesion, admin: SoloAdmin
):
    empresa = await service.reasignar_empresa(
        db, empresa_id=empresa_id, ejecutivo_id=datos.ejecutivo_id, actor=admin
    )
    return await _respuesta(db, empresa)


@router.post("/empresas/{empresa_id}/limpiar-seguimiento")
async def limpiar_seguimiento(empresa_id: uuid.UUID, db: DBSesion, usuario: AdminOEjecutivo):
    """Admin, o ejecutivo en sus empresas. Oculta; no borra (docs/07)."""
    ocultos = await service.limpiar_seguimiento(db, empresa_id=empresa_id, actor=usuario)
    return {"registros_ocultados": ocultos}


@router.post(
    "/empresas/{empresa_id}/seguimiento",
    response_model=schemas.RespuestaSeguimiento,
    status_code=201,
)
async def registrar_seguimiento(
    empresa_id: uuid.UUID,
    datos: schemas.PeticionSeguimiento,
    db: DBSesion,
    usuario: AdminOEjecutivo,
):
    registro = await service.registrar_seguimiento(
        db, empresa_id=empresa_id, datos=datos, actor=usuario
    )
    return schemas.RespuestaSeguimiento.model_validate(registro)
