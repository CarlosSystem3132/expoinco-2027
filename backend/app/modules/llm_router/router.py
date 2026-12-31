"""Rutas de perfil IA, acciones del agente y proveedores (RF-10, RF-33, RF-58, RF-60)."""

import json
import uuid
from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from app.core.deps import AdminOEjecutivo, DBSesion, EventoActivo, SoloAdmin, UsuarioActual
from app.modules.llm_router import service

router = APIRouter(tags=["agente e IA"])


class PeticionPerfilIA(BaseModel):
    contenido: dict


class RespuestaPerfilIA(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tipo: str
    contenido: dict
    estado: str
    version: int

    @classmethod
    def desde(cls, registro) -> "RespuestaPerfilIA":
        return cls(
            id=registro.id,
            tipo=registro.tipo,
            contenido=json.loads(registro.contenido or "{}"),
            estado=registro.estado,
            version=registro.version,
        )


class PeticionEstadoAccion(BaseModel):
    resultado: str | None = Field(default=None, max_length=2000)


class RespuestaAccion(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tipo: str
    codigo_referencia: str | None = None
    estado: str
    contenido: dict
    creado_en: datetime

    @classmethod
    def desde(cls, accion) -> "RespuestaAccion":
        return cls(
            id=accion.id,
            tipo=accion.tipo,
            codigo_referencia=accion.codigo_referencia,
            estado=accion.estado,
            contenido=json.loads(accion.contenido or "{}"),
            creado_en=accion.creado_en,
        )


class PeticionProveedores(BaseModel):
    permitidos: list[str] | None = None
    tiempo_max_respuesta_s: int | None = Field(default=None, ge=5, le=120)
    tope_llamadas_diarias_ejecutivo: int | None = Field(default=None, ge=1, le=500)
    tope_llamadas_diarias_admin: int | None = Field(default=None, ge=1, le=500)


# ------------------------------------------------------------------------ perfil IA


@router.get("/perfil-ia", response_model=list[RespuestaPerfilIA])
async def ver_perfil(db: DBSesion, usuario: UsuarioActual):
    """Reglas, conocimientos, estrategia y planes propios, privados para él (RF-33)."""
    registros = await service.ver_perfil(db, usuario=usuario)
    return [RespuestaPerfilIA.desde(r) for r in registros]


@router.put("/perfil-ia/{tipo}", response_model=RespuestaPerfilIA)
async def guardar_perfil(tipo: str, datos: PeticionPerfilIA, db: DBSesion, usuario: UsuarioActual):
    registro = await service.guardar_perfil(db, tipo=tipo, contenido=datos.contenido, actor=usuario)
    return RespuestaPerfilIA.desde(registro)


# ------------------------------------------------------------------- acciones del agente


@router.get("/agente/acciones", response_model=list[RespuestaAccion])
async def bandeja_acciones(
    db: DBSesion, usuario: AdminOEjecutivo, estado: str | None = None, limite: int = 100
):
    acciones = await service.bandeja(db, usuario=usuario, estado=estado, limite=limite)
    return [RespuestaAccion.desde(a) for a in acciones]


@router.post("/agente/acciones/estrategia/{empresa_id}", status_code=201)
async def preparar_estrategia(
    empresa_id: uuid.UUID, db: DBSesion, usuario: AdminOEjecutivo, evento: EventoActivo
):
    """Lista base de acciones para empresa nueva, sin IA (RF-58). Idempotente."""
    return await service.preparar_estrategia_empresa(
        db, empresa_id=empresa_id, actor=usuario, evento=evento
    )


@router.post("/agente/acciones/revision-cartera")
async def revision_cartera(db: DBSesion, usuario: AdminOEjecutivo, evento: EventoActivo):
    """Revisión del seguimiento con la acción preparada por empresa (RF-60)."""
    return await service.revisar_cartera(db, actor=usuario, evento=evento)


@router.post("/agente/acciones/{accion_id}/aprobar", response_model=RespuestaAccion)
async def aprobar_accion(accion_id: uuid.UUID, db: DBSesion, usuario: AdminOEjecutivo):
    accion = await service.cambiar_estado_accion(
        db, accion_id=accion_id, nuevo="aprobar", actor=usuario
    )
    return RespuestaAccion.desde(accion)


@router.post("/agente/acciones/{accion_id}/descartar", response_model=RespuestaAccion)
async def descartar_accion(accion_id: uuid.UUID, db: DBSesion, usuario: AdminOEjecutivo):
    accion = await service.cambiar_estado_accion(
        db, accion_id=accion_id, nuevo="descartar", actor=usuario
    )
    return RespuestaAccion.desde(accion)


@router.post("/agente/acciones/{accion_id}/ejecutada", response_model=RespuestaAccion)
async def marcar_ejecutada(
    accion_id: uuid.UUID, datos: PeticionEstadoAccion, db: DBSesion, usuario: AdminOEjecutivo
):
    """El ejecutivo la aplicó manualmente. Una acción no se ejecuta dos veces (RNF-11)."""
    accion = await service.cambiar_estado_accion(
        db, accion_id=accion_id, nuevo="ejecutada", actor=usuario, resultado=datos.resultado
    )
    return RespuestaAccion.desde(accion)


# ------------------------------------------------------------------- proveedores (Admin)


@router.get("/admin/ia/proveedores")
async def ver_proveedores(db: DBSesion, admin: SoloAdmin):
    return await service.proveedores_permitidos(db)


@router.put("/admin/ia/proveedores")
async def guardar_proveedores(
    datos: PeticionProveedores, db: DBSesion, admin: SoloAdmin, evento: EventoActivo
):
    """El Admin define proveedores permitidos y límites; las apps lo consumen (RF-10)."""
    return await service.guardar_proveedores(db, datos=datos, actor=admin, evento_id=evento.id)


# ------------------------------------------------- nutrición y recordatorio (RF-31)


@router.post("/agente/nutricion/{empresa_id}/proponer")
async def proponer_nutricion(
    empresa_id: uuid.UUID, db: DBSesion, usuario: AdminOEjecutivo, evento: EventoActivo
):
    """El agente propone la nutrición si corresponde (7 días sin actividad, máx. 3)."""
    from app.modules.llm_router import nutricion_service

    return await nutricion_service.proponer_nutricion(
        db, empresa_id=empresa_id, actor=usuario, evento=evento
    )


@router.post("/agente/nutricion/{empresa_id}/enviar")
async def enviar_nutricion(
    empresa_id: uuid.UUID, db: DBSesion, usuario: AdminOEjecutivo, evento: EventoActivo
):
    """Envío manual por el buzón de EMC; consulta el bloqueo al enviar (RF-31)."""
    from app.modules.llm_router import nutricion_service

    return await nutricion_service.enviar_nutricion(
        db, empresa_id=empresa_id, actor=usuario, evento=evento
    )


@router.post("/agente/recordatorio/{empresa_id}")
async def recordatorio_whatsapp(
    empresa_id: uuid.UUID, db: DBSesion, usuario: AdminOEjecutivo, evento: EventoActivo
):
    """Texto preparado y enlace wa.me; lo envía el ejecutivo, máx. 3, nunca a excluidos."""
    from app.modules.llm_router import nutricion_service

    return await nutricion_service.preparar_recordatorio_whatsapp(
        db, empresa_id=empresa_id, actor=usuario, evento=evento
    )


# --------------------------------------------------- agente del Admin (RF-38, RF-39)


class PeticionResolverPropuesta(BaseModel):
    accion: str = Field(pattern="^(aprobar|editar|descartar)$")
    edicion: dict | None = None


class PeticionConfigAgenteAdmin(BaseModel):
    nivel: str | None = Field(default=None, pattern="^(sugerir|preparar|automatico)$")
    hora_analisis: str | None = Field(default=None, pattern="^([01][0-9]|2[0-3]):[0-5][0-9]$")
    cupo_diario: int | None = Field(default=None, ge=1, le=200)


class PeticionClaveIA(BaseModel):
    proveedor: str = Field(pattern="^(gemini|groq|openrouter)$")
    clave: str = Field(min_length=1, max_length=300)
    modelo: str | None = Field(default=None, max_length=120)
    prioridad: int = Field(default=1, ge=1, le=10)


@router.get("/admin/agente/bandeja")
async def bandeja_agente_admin(db: DBSesion, admin: SoloAdmin, estado: str | None = None):
    """Resumen diario y propuestas por área (RF-38, RF-39)."""
    from app.modules.llm_router import admin_agente_service

    return await admin_agente_service.bandeja(db, estado=estado)


@router.post("/admin/agente/analizar")
async def analizar_ahora(
    db: DBSesion, admin: SoloAdmin, evento: EventoActivo, area: str | None = None
):
    """«Analizar ahora»: todas las áreas o una concreta (docs/03 «Agentes IA»)."""
    from app.modules.llm_router import admin_agente_service

    if area:
        return {
            "area": area,
            "propuestas": await admin_agente_service.generar_propuestas(
                db, area=area, evento=evento, manual=True
            ),
        }
    total = 0
    for una in admin_agente_service.AREAS:
        total += len(
            await admin_agente_service.generar_propuestas(db, area=una, evento=evento, manual=True)
        )
    return {"propuestas_generadas": total}


@router.post("/admin/agente/propuestas/{propuesta_id}/resolver")
async def resolver_propuesta(
    propuesta_id: uuid.UUID,
    datos: PeticionResolverPropuesta,
    db: DBSesion,
    admin: SoloAdmin,
    evento: EventoActivo,
):
    """Aprobar (con su efecto), editar o descartar, con auditoría (RF-39)."""
    from app.modules.llm_router import admin_agente_service

    return await admin_agente_service.resolver_propuesta(
        db,
        propuesta_id=propuesta_id,
        accion=datos.accion,
        actor=admin,
        edicion=datos.edicion,
        evento=evento,
    )


@router.get("/admin/agente/ajustes")
async def ver_ajustes_agente_admin(db: DBSesion, admin: SoloAdmin):
    from app.modules.llm_router import admin_agente_service

    return await admin_agente_service.configuracion(db)


@router.put("/admin/agente/ajustes")
async def guardar_ajustes_agente_admin(
    datos: PeticionConfigAgenteAdmin, db: DBSesion, admin: SoloAdmin, evento: EventoActivo
):
    from app.modules.llm_router import admin_agente_service

    return await admin_agente_service.guardar_configuracion(
        db, datos=datos, actor=admin, evento_id=evento.id
    )


@router.post("/admin/agente/analisis-diario")
async def analisis_diario_manual(db: DBSesion, admin: SoloAdmin, evento: EventoActivo):
    """Lanza el análisis diario del agente (la tarea programada usa el mismo servicio)."""
    from app.modules.llm_router import admin_agente_service

    return await admin_agente_service.analisis_diario(db, evento=evento)


# --------------------------------------------- claves de IA de EMC (RF-40, RNF-04)


@router.get("/admin/ia/estado")
async def estado_ia_admin(db: DBSesion, admin: SoloAdmin):
    """Qué proveedores tienen clave y el consumo; las claves NUNCA se devuelven (RNF-04)."""
    from app.core import ia

    return await ia.estado_publico(db)


@router.post("/admin/ia/claves")
async def guardar_clave_ia(
    datos: PeticionClaveIA, db: DBSesion, admin: SoloAdmin, evento: EventoActivo
):
    """Registra la clave de un proveedor, cifrada: se escribe y no se vuelve a mostrar."""
    from app.core import ia

    return await ia.guardar_clave(
        db,
        proveedor=datos.proveedor,
        clave=datos.clave,
        modelo=datos.modelo,
        prioridad=datos.prioridad,
        evento_id=evento.id,
    )
