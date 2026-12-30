"""Registro estructurado con structlog.

Nunca se escriben contraseñas, tokens, claves ni datos personales (AGENTS.md, RNF-05).
"""
import logging
import sys

import structlog

from app.core.config import get_settings

#: Claves que se eliminan de todo evento antes de escribirlo.
CLAVES_PROHIBIDAS = {
    "password", "hash", "hash_refresh", "token", "access_token", "refresh_token",
    "clave", "clave_cifrada", "jwt_secret", "secreto", "authorization", "x-secreto-tareas",
    "correo", "whatsapp", "telefono", "nit", "razon_social", "nombre", "apellido",
}


def _quitar_datos_personales(_, __, evento: dict) -> dict:
    return {
        k: ("[omitido]" if k.lower() in CLAVES_PROHIBIDAS else v) for k, v in evento.items()
    }


def configurar_registro() -> None:
    ajuste = get_settings()
    logging.basicConfig(
        format="%(message)s", stream=sys.stdout,
        level=logging.INFO if ajuste.es_produccion else logging.DEBUG,
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            _quitar_datos_personales,
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(ensure_ascii=False),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            logging.INFO if ajuste.es_produccion else logging.DEBUG
        ),
        cache_logger_on_first_use=True,
    )


def obtener_logger(nombre: str = "expoinco"):
    return structlog.get_logger(nombre)
