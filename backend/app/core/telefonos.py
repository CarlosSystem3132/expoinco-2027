"""Normalización de teléfonos a E.164 con la librería phonenumbers (docs/04 «Restricciones»)."""

import phonenumbers

from app.core.errors import APIError

REGION_POR_DEFECTO = "BO"


def normalizar_whatsapp(valor: str, region: str = REGION_POR_DEFECTO) -> str:
    """Devuelve el número en formato E.164, por ejemplo +59170012345.

    Se acepta escrito con espacios, guiones o sin prefijo de país: se asume Bolivia,
    que es donde opera el evento (America/La_Paz, El Alto).
    """
    if not valor or not valor.strip():
        raise APIError("telefono_vacio", "El número de WhatsApp es obligatorio.", 422)
    try:
        numero = phonenumbers.parse(valor, region)
    except phonenumbers.NumberParseException as error:
        raise APIError(
            "telefono_invalido", "El número de WhatsApp no es válido.", 422, {"motivo": str(error)}
        ) from error

    if not phonenumbers.is_possible_number(numero) or not phonenumbers.is_valid_number(numero):
        raise APIError(
            "telefono_invalido",
            "El número de WhatsApp no es válido. Use el formato +591 7XX XXXX.",
            422,
        )
    return phonenumbers.format_number(numero, phonenumbers.PhoneNumberFormat.E164)


def es_whatsapp_movil(numero_e164: str) -> bool:
    """True si el número es un móvil, que es lo que necesita el ChatBot de WhatsApp."""
    try:
        numero = phonenumbers.parse(numero_e164, None)
    except phonenumbers.NumberParseException:
        return False
    from phonenumbers import PhoneNumberType, number_type

    return number_type(numero) in (PhoneNumberType.MOBILE, PhoneNumberType.FIXED_LINE_OR_MOBILE)
