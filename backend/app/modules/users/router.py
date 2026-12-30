"""Rutas de usuarios. Toda ruta /admin/* exige rol Admin (docs/06)."""
import uuid

from fastapi import APIRouter, status

from app.core.deps import DBSesion, EventoActivo, SoloAdmin, UsuarioActual
from app.core.errors import error_no_encontrado
from app.models.enums import EstadoUsuario, Rol
from app.modules.users import repository, schemas, service

router = APIRouter(tags=["usuarios"])


@router.get("/admin/usuarios", response_model=list[schemas.RespuestaUsuario])
async def listar_usuarios(
    db: DBSesion,
    admin: SoloAdmin,
    rol: Rol | None = None,
    estado: EstadoUsuario | None = None,
    limite: int = 100,
    desplazamiento: int = 0,
):
    return await repository.listar(
        db, rol=rol, estado=estado, limite=limite, desplazamiento=desplazamiento
    )


@router.post(
    "/admin/usuarios", response_model=schemas.RespuestaUsuario, status_code=status.HTTP_201_CREATED
)
async def crear_usuario(
    datos: schemas.PeticionCrearUsuario, db: DBSesion, admin: SoloAdmin, evento: EventoActivo
):
    return await service.crear_usuario(db, datos=datos, actor=admin, evento_id=evento.id)


@router.get("/admin/usuarios/{usuario_id}", response_model=schemas.RespuestaUsuario)
async def obtener_usuario(usuario_id: uuid.UUID, db: DBSesion, admin: SoloAdmin):
    usuario = await repository.buscar(db, usuario_id)
    if usuario is None:
        raise error_no_encontrado("Usuario")
    return usuario


@router.patch("/admin/usuarios/{usuario_id}", response_model=schemas.RespuestaUsuario)
async def editar_usuario(
    usuario_id: uuid.UUID, datos: schemas.PeticionEditarUsuario, db: DBSesion, admin: SoloAdmin
):
    return await service.editar_usuario(db, usuario_id=usuario_id, datos=datos, actor=admin)


@router.patch("/admin/usuarios/{usuario_id}/estado", response_model=schemas.RespuestaUsuario)
async def cambiar_estado(
    usuario_id: uuid.UUID, datos: schemas.PeticionEstadoUsuario, db: DBSesion, admin: SoloAdmin
):
    return await service.cambiar_estado(
        db, usuario_id=usuario_id, estado=datos.estado, motivo=datos.motivo, actor=admin
    )


@router.post(
    "/admin/usuarios/{usuario_id}/password",
    response_model=schemas.RespuestaPasswordVisible,
)
async def restablecer_password(
    usuario_id: uuid.UUID,
    db: DBSesion,
    admin: SoloAdmin,
    datos: schemas.PeticionRestablecerPassword | None = None,
):
    _, nueva = await service.restablecer_password(
        db,
        usuario_id=usuario_id,
        password_nueva=datos.password_nueva if datos else None,
        actor=admin,
    )
    return schemas.RespuestaPasswordVisible(usuario_id=usuario_id, password=nueva)


@router.get("/perfil", response_model=schemas.RespuestaUsuario)
async def mi_perfil(usuario: UsuarioActual):
    """Datos propios. Correo, rol y WhatsApp son de solo lectura (docs/03)."""
    return usuario


@router.patch("/perfil", response_model=schemas.RespuestaUsuario)
async def editar_mi_perfil(datos: schemas.PeticionMiPerfil, db: DBSesion, usuario: UsuarioActual):
    return await service.editar_mi_perfil(db, usuario=usuario, datos=datos)
