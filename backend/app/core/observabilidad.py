"""Sentry, opcional y sin datos personales.

RNF-05 y docs/08: nombres, razón social, teléfonos, correos y NIT no salen del sistema.
Por eso `send_default_pii` está desactivado y no se envía el cuerpo de las peticiones.
Si no hay SENTRY_DSN, no se inicializa nada.
"""
from app.core.config import get_settings
from app.core.registro import obtener_logger

log = obtener_logger(__name__)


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
        send_default_pii=False,
        max_request_body_size="never",
        traces_sample_rate=0.0,
        before_send=_sin_datos_personales,
    )
    log.info("observabilidad_activa", entorno=ajuste.entorno)
    return True


def _sin_datos_personales(evento: dict, _hint: dict) -> dict:
    """Limpia cabeceras, cookies y datos de usuario antes de enviar nada."""
    for clave in ("request", "user", "cookies"):
        evento.pop(clave, None)
    return evento
