"""Sentry, opcional y sin datos personales.

RNF-05 y docs/08: nombres, razón social, teléfonos, correos y NIT no salen del sistema.
Por eso la recolección de datos del SDK está desactivada por categorías (datos de
usuario, cookies, cabeceras, cuerpos HTTP y parámetros de consulta) y `before_send`
limpia además el evento. Si no hay SENTRY_DSN, no se inicializa nada.
"""

from typing import Any

from app.core.config import get_settings
from app.core.registro import obtener_logger

log = obtener_logger(__name__)


def _coleccion_sin_datos_personales() -> Any:
    """Equivale al antiguo send_default_pii=False de sentry-sdk < 3 (RNF-05).

    El tipo real es `DataCollectionUserOptions` del SDK; se devuelve como dict porque el SDK
    lo valida en tiempo de ejecución y su tipado no es público.
    """
    return {
        "user_info": False,
        "cookies": {"mode": "off"},
        "http_headers": {"mode": "off"},
        "http_bodies": [],
        "url_query_params": {"mode": "off"},
        "database_query_data": False,
        "stack_frame_variables": False,
    }


def iniciar_observabilidad() -> bool:
    ajuste = get_settings()
    if not ajuste.sentry_dsn:
        log.info("observabilidad_desactivada", motivo="sin SENTRY_DSN")
        return False

    try:
        import sentry_sdk
    except ImportError:  # pragma: no cover
        log.warning("sentry_no_disponible")
        return False

    sentry_sdk.init(
        dsn=ajuste.sentry_dsn,
        environment=ajuste.entorno,
        # Nunca datos personales ni cuerpo de las peticiones (RNF-05).
        data_collection=_coleccion_sin_datos_personales(),
        max_request_body_size="never",
        traces_sample_rate=0.0,
        before_send=_sin_datos_personales,
    )
    log.info("observabilidad_activa", entorno=ajuste.entorno)
    return True


def _sin_datos_personales(evento: Any, _hint: dict[str, Any]) -> Any:
    """Limpia cabeceras, cookies y datos de usuario antes de enviar nada."""
    for clave in ("request", "user", "cookies"):
        evento.pop(clave, None)
    return evento
