"""API de la Plataforma Comercial EXPOINCO.

Única que escribe en la base de datos. Prefijo /v1. Interfaz y mensajes en español.
"""
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import __version__
from app.bootstrap import arranque
from app.core.config import get_settings
from app.core.db import SesionLocal, cerrar_motor
from app.core.errors import (
    APIError,
    manejar_api_error,
    manejar_error_inesperado,
    manejar_error_validacion,
    manejar_http,
)
from app.core.observabilidad import iniciar_observabilidad
from app.core.registro import configurar_registro, obtener_logger
from app.modules.audit.router import router as auditoria_router
from app.modules.auth.router import router as auth_router
from app.modules.internal.router import router as internal_router
from app.modules.packages.router import router as packages_router
from app.modules.reservations.router import router as reservations_router
from app.modules.settings.router import router as settings_router
from app.modules.stands.router import router as stands_router
from app.modules.users.router import router as users_router

log = obtener_logger("expoinco")


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI):
    """Carga inicial idempotente al arrancar y cierre ordenado del motor."""
    try:
        async with SesionLocal() as sesion:
            resumen = await arranque(sesion)
        log.info("arranque_completado", **{k: str(v) for k, v in resumen.items()})
    except Exception as error:  # pragma: no cover - solo si la base aún no responde
        log.warning("arranque_incompleto", motivo=type(error).__name__)
    yield
    await cerrar_motor()


def crear_app() -> FastAPI:
    configurar_registro()
    iniciar_observabilidad()
    ajuste = get_settings()
    ajuste.validar_arranque()

    app = FastAPI(
        title="API EXPOINCO · Plataforma Comercial EMC",
        description=(
            "API de la venta de stands de la Expo Inmobiliaria y Construcción EMC El Alto 2027. "
            "Única que modifica stands, precios, pagos y ventas."
        ),
        version=__version__,
        docs_url="/docs",
        openapi_url="/openapi.json",
        lifespan=ciclo_de_vida,
    )

    if ajuste.lista_cors:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=ajuste.lista_cors,
            allow_credentials=True,  # cookie httpOnly del refresh token (docs/06)
            allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
            allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-Secreto-Tareas"],
        )

    app.add_exception_handler(APIError, manejar_api_error)
    app.add_exception_handler(RequestValidationError, manejar_error_validacion)
    app.add_exception_handler(StarletteHTTPException, manejar_http)
    app.add_exception_handler(Exception, manejar_error_inesperado)

    api = APIRouter(prefix="/v1")
    for router in (
        auth_router,
        users_router,
        stands_router,
        packages_router,
        reservations_router,
        settings_router,
        auditoria_router,
        internal_router,
    ):
        api.include_router(router)
    app.include_router(api)

    @app.get("/health", tags=["salud"])
    async def health():
        """No toca la base de datos (docs/06)."""
        return {"estado": "ok", "version": __version__}

    @app.get("/ready", tags=["salud"])
    async def ready():
        """Sí toca la base de datos (docs/06)."""
        async with SesionLocal() as sesion:
            await sesion.execute(text("SELECT 1"))
        return {"estado": "listo"}

    return app


app = crear_app()
