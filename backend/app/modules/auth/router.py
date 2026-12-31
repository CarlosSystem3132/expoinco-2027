"""Rutas de acceso. Prefijo /v1 (docs/06)."""

from fastapi import APIRouter, status

from app.core.deps import DBSesion, UsuarioActual
from app.modules.auth import schemas, service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=schemas.RespuestaLogin, status_code=status.HTTP_200_OK)
async def login(datos: schemas.PeticionLogin, db: DBSesion):
    usuario, access, refresh = await service.iniciar_sesion(
        db, correo=datos.correo, password=datos.password, dispositivo=datos.dispositivo
    )
    return schemas.RespuestaLogin(
        access_token=access,
        refresh_token=refresh,
        expira_en_minutos=service.minutos_de_acceso(),
        debe_cambiar_password=usuario.debe_cambiar_password,
        usuario=schemas.DatosUsuario.model_validate(usuario),
    )


@router.post("/refresh", response_model=schemas.RespuestaRefresh)
async def refresh(datos: schemas.PeticionRefresh, db: DBSesion):
    _, access, refresh_nuevo = await service.renovar(db, refresh_token=datos.refresh_token)
    return schemas.RespuestaRefresh(
        access_token=access,
        refresh_token=refresh_nuevo,
        expira_en_minutos=service.minutos_de_acceso(),
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(datos: schemas.PeticionRefresh, db: DBSesion):
    await service.cerrar_sesion(db, refresh_token=datos.refresh_token)


@router.post("/password", status_code=status.HTTP_204_NO_CONTENT)
async def cambiar_password(
    datos: schemas.PeticionCambioPassword, db: DBSesion, usuario: UsuarioActual
):
    await service.cambiar_password(
        db,
        usuario=usuario,
        password_actual=datos.password_actual,
        password_nueva=datos.password_nueva,
    )


@router.get("/yo", response_model=schemas.DatosUsuario)
async def yo(usuario: UsuarioActual):
    return schemas.DatosUsuario.model_validate(usuario)
