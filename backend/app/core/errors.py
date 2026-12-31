"""Errores con la forma {codigo, mensaje, detalles} que exige docs/06."""

from typing import Any

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class APIError(Exception):
    """Error de negocio con código estable para que el cliente pueda reaccionar."""

    def __init__(
        self,
        codigo: str,
        mensaje: str,
        status_code: int = 400,
        detalles: Any = None,
    ) -> None:
        super().__init__(mensaje)
        self.codigo = codigo
        self.mensaje = mensaje
        self.status_code = status_code
        self.detalles = detalles

    def cuerpo(self) -> dict[str, Any]:
        return {"codigo": self.codigo, "mensaje": self.mensaje, "detalles": self.detalles}


def error_no_encontrado(recurso: str = "Recurso") -> APIError:
    return APIError("no_encontrado", f"{recurso} no encontrado.", 404)


def error_conflicto(codigo: str, mensaje: str, detalles: Any = None) -> APIError:
    return APIError(codigo, mensaje, 409, detalles)


def error_prohibido(mensaje: str = "No tiene permiso para esta operación.") -> APIError:
    return APIError("prohibido", mensaje, 403)


def error_no_autenticado(mensaje: str = "Credenciales inválidas.") -> APIError:
    return APIError("no_autenticado", mensaje, 401)


async def manejar_api_error(_: Any, exc: Exception) -> JSONResponse:
    error = exc if isinstance(exc, APIError) else APIError("error", str(exc), 500)
    return JSONResponse(status_code=error.status_code, content=error.cuerpo())


async def manejar_error_validacion(_: Any, exc: Exception) -> JSONResponse:
    detalles = exc.errors() if isinstance(exc, RequestValidationError) else None
    return JSONResponse(
        status_code=422,
        content={
            "codigo": "datos_invalidos",
            "mensaje": "Los datos enviados no son válidos.",
            "detalles": detalles,
        },
    )


async def manejar_http(_: Any, exc: Exception) -> JSONResponse:
    status_code = exc.status_code if isinstance(exc, StarletteHTTPException) else 500
    detalle = exc.detail if isinstance(exc, StarletteHTTPException) else "Error"
    codigo = {
        401: "no_autenticado",
        403: "prohibido",
        404: "no_encontrado",
        405: "metodo_no_permitido",
        409: "conflicto",
        429: "demasiadas_solicitudes",
    }.get(status_code, "error")
    return JSONResponse(
        status_code=status_code,
        content={"codigo": codigo, "mensaje": str(detalle), "detalles": None},
    )


async def manejar_error_inesperado(_: Any, exc: Exception) -> JSONResponse:
    # Nunca se devuelven trazas ni datos internos al cliente (AGENTS.md).
    from app.core.registro import obtener_logger

    obtener_logger(__name__).error("error_interno_no_controlado", motivo=type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={
            "codigo": "error_interno",
            "mensaje": "Ocurrió un error interno.",
            "detalles": None,
        },
    )
