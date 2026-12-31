"""Rutas de acceso. Prefijo /v1 (docs/06).

El token de renovación viaja además como cookie httpOnly en el dominio raíz (docs/06
«Despliegue»): así el panel y el sitio renuevan sin exponer el token al JavaScript. El
cuerpo de la respuesta conserva el token para la app del ejecutivo, que no usa cookies.
"""
from fastapi import APIRouter, Request, Response, status

from app.core.config import get_settings
from app.core.deps import DBSesion, UsuarioActual
from app.modules.auth import schemas, service

router = APIRouter(prefix="/auth", tags=["auth"])

#: Cookie httpOnly del token de renovación (docs/06). Mismo dominio raíz que panel y sitio.
COOKIE_REFRESH = "expoinco_refresh"
RUTA_COOKIE = "/v1/auth"


def _poner_cookie_refresh(response: Response, refresh: str) -> None:
    ajuste = get_settings()
    response.set_cookie(
        key=COOKIE_REFRESH,
        value=refresh,
        max_age=ajuste.jwt_refresh_days * 86400,
        httponly=True,
        secure=ajuste.es_produccion,
        samesite="lax",
        path=RUTA_COOKIE,
    )


def _borrar_cookie_refresh(response: Response) -> None:
    response.delete_cookie(key=COOKIE_REFRESH, path=RUTA_COOKIE)


@router.post("/login", response_model=schemas.RespuestaLogin, status_code=status.HTTP_200_OK)
async def login(datos: schemas.PeticionLogin, db: DBSesion, response: Response):
    usuario, access, refresh = await service.iniciar_sesion(
        db, correo=datos.correo, password=datos.password, dispositivo=datos.dispositivo
    )
    _poner_cookie_refresh(response, refresh)
    return schemas.RespuestaLogin(
        access_token=access,
        refresh_token=refresh,
        expira_en_minutos=service.minutos_de_acceso(),
        debe_cambiar_password=usuario.debe_cambiar_password,
        usuario=schemas.DatosUsuario.model_validate(usuario),
    )


def _refresh_de(datos: schemas.PeticionRefresh | None, request: Request) -> str | None:
    """El token llega en el cuerpo (app) o en la cookie httpOnly (panel y sitio)."""
    if datos is not None and datos.refresh_token:
        return datos.refresh_token
    return request.cookies.get(COOKIE_REFRESH)


@router.post("/refresh", response_model=schemas.RespuestaRefresh)
async def refresh(
    db: DBSesion, request: Request, response: Response, datos: schemas.PeticionRefresh | None = None
):
    from app.core.errors import error_no_autenticado

    token = _refresh_de(datos, request)
    if not token:
        raise error_no_autenticado("No hay token de renovación.")
    _, access, refresh_nuevo = await service.renovar(db, refresh_token=token)
    _poner_cookie_refresh(response, refresh_nuevo)
    return schemas.RespuestaRefresh(
        access_token=access,
        refresh_token=refresh_nuevo,
        expira_en_minutos=service.minutos_de_acceso(),
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    db: DBSesion, request: Request, response: Response, datos: schemas.PeticionRefresh | None = None
):
    token = _refresh_de(datos, request)
    if token:
        await service.cerrar_sesion(db, refresh_token=token)
    _borrar_cookie_refresh(response)
    return None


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
