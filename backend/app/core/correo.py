"""Salida de correo por el relay de Hostinger (docs/06, docs/09).

Render gratuito bloquea SMTP: la API entrega cada correo por HTTPS autenticado al relay de
Hostinger, que envía desde el buzón `ventas@`. La URL y el secreto del relay son variables
de entorno del servidor. En desarrollo y pruebas el envío es simulado (docs/14 T4); en
producción sin relay configurado, el envío falla y queda registrado, nunca se pierde.
"""

import base64

from app.core.config import get_settings
from app.core.registro import obtener_logger

log = obtener_logger(__name__)

REMITENTE_EMC = "ventas@expoinmobiliariayconstruccion.com"


class ResultadoEnvio:
    def __init__(self, ok: bool, detalle: str, simulado: bool = False):
        self.ok = ok
        self.detalle = detalle
        self.simulado = simulado


async def enviar_por_relay(
    *,
    destinatario: str,
    asunto: str,
    cuerpo_texto: str,
    adjunto_nombre: str | None = None,
    adjunto_mime: str | None = None,
    adjunto_bytes: bytes | None = None,
) -> ResultadoEnvio:
    """Un intento de envío por el relay HTTPS. Devuelve éxito o el motivo del fallo."""
    ajuste = get_settings()
    if not ajuste.relay_url:
        if ajuste.es_produccion:
            return ResultadoEnvio(False, "relay_no_configurado")
        # docs/14 T4: en desarrollo y pruebas el envío es simulado.
        log.info("envio_simulado", asunto=asunto)
        return ResultadoEnvio(True, "envio_simulado", simulado=True)

    import httpx

    carga: dict = {
        "remitente": REMITENTE_EMC,
        "destinatario": destinatario,
        "asunto": asunto,
        "texto": cuerpo_texto,
    }
    if adjunto_bytes is not None and adjunto_nombre and adjunto_mime:
        carga["adjunto"] = {
            "nombre": adjunto_nombre,
            "mime": adjunto_mime,
            "contenido_base64": base64.b64encode(adjunto_bytes).decode("ascii"),
        }
    try:
        async with httpx.AsyncClient(timeout=30) as cliente:
            respuesta = await cliente.post(
                ajuste.relay_url,
                json=carga,
                headers={"X-Relay-Secreto": ajuste.relay_secreto},
            )
        if 200 <= respuesta.status_code < 300:
            return ResultadoEnvio(True, f"relay_{respuesta.status_code}")
        return ResultadoEnvio(False, f"relay_{respuesta.status_code}: {respuesta.text[:200]}")
    except Exception as error:
        # Nunca se registran direcciones ni cuerpos en el log (RNF-05).
        log.warning("envio_fallido", motivo=type(error).__name__)
        return ResultadoEnvio(False, f"error_de_relay: {type(error).__name__}")
