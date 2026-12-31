"""Registro estructurado con structlog.

Nunca se escriben contraseñas, tokens, claves ni datos personales (AGENTS.md, RNF-05).
"""

import logging
import sys
from collections.abc import Mapping, MutableMapping
from typing import Any

import structlog

from app.core.config import get_settings

#: Claves que se eliminan de todo evento antes de escribirlo.
CLAVES_PROHIBIDAS = {
    "password",
    "hash",
    "hash_refresh",
    "token",
    "access_token",
    "refresh_token",
    "clave",
    "clave_cifrada",
    "jwt_secret",
    "secreto",
    "authorization",
    "x-secreto-tareas",
    "correo",
    "whatsapp",
    "telefono",
    "nit",
    "razon_social",
    "nombre",
    "apellido",
}

#: Solo un entorno de desarrollo explícito registra en DEBUG; prueba y producción, en INFO.
ENTORNOS_DESARROLLO = {"desarrollo", "dev", "local"}


def _nivel_de_registro() -> int:
    ajuste = get_settings()
    if ajuste.entorno.lower() in ENTORNOS_DESARROLLO and not ajuste.es_produccion:
        return logging.DEBUG
    return logging.INFO


def _quitar_datos_personales(
    _logger: Any, _nombre_metodo: str, evento: MutableMapping[str, Any]
) -> Mapping[str, Any]:
    return {k: ("[omitido]" if k.lower() in CLAVES_PROHIBIDAS else v) for k, v in evento.items()}


def configurar_registro() -> None:
    nivel = _nivel_de_registro()
    logging.basicConfig(format="%(message)s", stream=sys.stdout, level=nivel)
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
        wrapper_class=structlog.make_filtering_bound_logger(nivel),
        cache_logger_on_first_use=True,
    )


def obtener_logger(nombre: str = "expoinco"):
    return structlog.get_logger(nombre)
