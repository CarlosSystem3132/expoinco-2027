"""Salida de correo por el relay de Hostinger (docs/06, docs/09).

Render gratuito bloquea SMTP: la API entrega cada correo por HTTPS autenticado al relay de
Hostinger, que envía desde el buzón `ventas@`. La URL y el secreto del relay son variables
de entorno del servidor. En desarrollo y pruebas el envío es simulado (docs/14 T4); en
producción sin relay configurado, el envío falla y queda registrado, nunca se pierde.

**Alternativa gratuita (docs/20)**: si no hay relay pero sí `RESEND_API_KEY`, el correo sale
por la API HTTPS de Resend (plan gratuito: 100 correos/día) con el remitente verificado en
Resend (`RESEND_REMITENTE`). El relay de Hostinger tiene prioridad cuando ambos existen.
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
    if not ajuste.relay_url and not ajuste.resend_api_key:
        if ajuste.es_produccion:
            return ResultadoEnvio(False, "relay_no_configurado")
        # docs/14 T4: en desarrollo y pruebas el envío es simulado.
        log.info("envio_simulado", asunto=asunto)
        return ResultadoEnvio(True, "envio_simulado", simulado=True)

    if not ajuste.relay_url and ajuste.resend_api_key:
        return await _enviar_por_resend(
            destinatario=destinatario,
            asunto=asunto,
            cuerpo_texto=cuerpo_texto,
            adjunto_nombre=adjunto_nombre,
            adjunto_mime=adjunto_mime,
            adjunto_bytes=adjunto_bytes,
        )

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


async def _enviar_por_resend(
    *,
    destinatario: str,
    asunto: str,
    cuerpo_texto: str,
    adjunto_nombre: str | None,
    adjunto_mime: str | None,
    adjunto_bytes: bytes | None,
) -> ResultadoEnvio:
    """Envío por la API HTTPS de Resend, plan gratuito (docs/20 «Correo»).

    El remitente debe ser un dominio verificado en Resend; si `RESEND_REMITENTE` está
    vacío se usa el remitente de EMC. Nunca se registran direcciones ni cuerpos (RNF-05).
    """
    ajuste = get_settings()
    import httpx

    carga: dict = {
        "from": ajuste.resend_remitente or REMITENTE_EMC,
        "to": [destinatario],
        "subject": asunto,
        "text": cuerpo_texto,
    }
    if adjunto_bytes is not None and adjunto_nombre:
        carga["attachments"] = [
            {
                "filename": adjunto_nombre,
                "content": base64.b64encode(adjunto_bytes).decode("ascii"),
            }
        ]
    try:
        async with httpx.AsyncClient(timeout=30) as cliente:
            respuesta = await cliente.post(
                "https://api.resend.com/emails",
                json=carga,
                headers={"Authorization": f"Bearer {ajuste.resend_api_key}"},
            )
        if 200 <= respuesta.status_code < 300:
            return ResultadoEnvio(True, f"resend_{respuesta.status_code}")
        return ResultadoEnvio(False, f"resend_{respuesta.status_code}: {respuesta.text[:200]}")
    except Exception as error:
        log.warning("envio_fallido_resend", motivo=type(error).__name__)
        return ResultadoEnvio(False, f"error_de_resend: {type(error).__name__}")
