"""Seguridad de las rutas públicas: Turnstile, tasa por IP e Idempotency-Key.

- `docs/05 §1.3`: «La API valida Turnstile y tasa». Turnstile se valida solo cuando hay
  secreto configurado en el entorno; en desarrollo y pruebas está desactivado (docs/14 T4).
- RNF-02 y T11: reintentos sin duplicados mediante la cabecera `Idempotency-Key` en toda
  operación que pueda repetirse. La guarda es en memoria con TTL de 24 h: en el plan
  gratuito de Render corre una sola instancia; si algún día hay varias, se sustituye por
  un almacén compartido sin tocar las rutas.
"""

import hashlib
import threading
import time

from app.core.config import get_settings
from app.core.errors import APIError

# ------------------------------------------------------------------ tasa por IP

_ventanas: dict[str, list[float]] = {}
_cerrojo = threading.Lock()


def exigir_tasa(clave: str, *, maximo: int, ventana_segundos: int) -> None:
    """Limita peticiones por clave (normalmente hash de IP) en una ventana de tiempo."""
    ahora = time.monotonic()
    with _cerrojo:
        marcas = [m for m in _ventanas.get(clave, []) if ahora - m < ventana_segundos]
        if len(marcas) >= maximo:
            raise APIError(
                "demasiadas_solicitudes",
                "Demasiadas solicitudes desde este origen. Intente más tarde.",
                429,
                {"ventana_segundos": ventana_segundos, "maximo": maximo},
            )
        marcas.append(ahora)
        _ventanas[clave] = marcas
        # Limpieza oportunista para que el diccionario no crezca sin control.
        if len(_ventanas) > 10_000:
            for k in list(_ventanas)[:5_000]:
                if not _ventanas[k] or ahora - _ventanas[k][-1] > ventana_segundos:
                    _ventanas.pop(k, None)


def hash_ip(ip: str) -> str:
    """La IP nunca se guarda en claro (RNF-05): solo su hash."""
    return hashlib.sha256(f"expoinco:{ip}".encode()).hexdigest()


# ------------------------------------------------------------------- Turnstile


async def validar_turnstile(token: str | None, ip: str | None) -> None:
    """Valida el captcha cuando está configurado; desactivado en desarrollo y pruebas."""
    ajuste = get_settings()
    if not ajuste.turnstile_activo or not ajuste.turnstile_secret:
        return
    if not token:
        raise APIError("captcha_requerido", "Falta la verificación anti-bots.", 422)
    import httpx

    try:
        async with httpx.AsyncClient(timeout=10) as cliente:
            respuesta = await cliente.post(
                "https://challenges.cloudflare.com/turnstile/v0/siteverify",
                data={"secret": ajuste.turnstile_secret, "response": token, "remoteip": ip or ""},
            )
        datos = respuesta.json()
    except Exception:
        raise APIError(
            "captcha_no_disponible",
            "No se pudo verificar el captcha. Intente de nuevo.",
            503,
        ) from None
    if not datos.get("success"):
        raise APIError("captcha_invalido", "La verificación anti-bots no es válida.", 422)


# --------------------------------------------------------------- Idempotency-Key

_TTL_SEGUNDOS = 24 * 3600
_resultados: dict[str, tuple[float, int, dict]] = {}


def _limpiar_idempotencia() -> None:
    ahora = time.monotonic()
    for clave in list(_resultados):
        if ahora - _resultados[clave][0] > _TTL_SEGUNDOS:
            _resultados.pop(clave, None)


def buscar_respuesta_previa(clave: str | None, ruta: str) -> tuple[int, dict] | None:
    """Si la cabecera ya se usó en esta ruta, se repite la respuesta guardada (RNF-02)."""
    if not clave:
        return None
    _limpiar_idempotencia()
    previo = _resultados.get(f"{ruta}:{clave}")
    if previo is None:
        return None
    return previo[1], previo[2]


def guardar_respuesta(clave: str | None, ruta: str, status_code: int, cuerpo: dict) -> None:
    if not clave:
        return
    _resultados[f"{ruta}:{clave}"] = (time.monotonic(), status_code, cuerpo)
