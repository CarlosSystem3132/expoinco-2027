"""Cifrado simétrico de secretos registrados desde el panel Admin (docs/14 §4).

La contraseña del buzón `ventas@`, sus topes y las claves de IA de EMC se registran en el
panel y quedan cifrados en el servidor: se escriben y no se vuelven a mostrar. La clave
maestra (`CLAVE_MAESTRA_IA`, variable de entorno) nunca está en el repositorio.

Sin dependencias nuevas (requirements.txt está fijado por el propietario): cifrado
encrypt-then-MAC con la stdlib de Python.

- Keystream: HMAC-SHA256(clave_cifrado, nonce || contador) en modo contador (PRF como
  cifrado de flujo), con nonce aleatorio de 16 bytes por cada cifrado.
- Autenticación: HMAC-SHA256(clave_mac, nonce || texto_cifrado), comparado en tiempo
  constante. Cualquier alteración o clave incorrecta falla de forma explícita.

Las claves de cifrado y de MAC se derivan por separado de la clave maestra del entorno.
"""

import base64
import hashlib
import hmac
import secrets

from app.core.config import get_settings
from app.core.errors import APIError

_NONCE = 16
_BLOQUE = hashlib.sha256().digest_size  # 32 bytes por bloque de keystream


def _claves() -> tuple[bytes, bytes]:
    maestra = get_settings().clave_maestra_ia
    if not maestra:
        raise APIError(
            "clave_maestra_no_definida",
            "Falta CLAVE_MAESTRA_IA en el entorno del servidor: no se pueden guardar secretos.",
            409,
        )
    raiz = hashlib.sha256(maestra.encode("utf-8")).digest()
    clave_cifrado = hmac.new(raiz, b"expoinco-cifrado-v1", hashlib.sha256).digest()
    clave_mac = hmac.new(raiz, b"expoinco-mac-v1", hashlib.sha256).digest()
    return clave_cifrado, clave_mac


def _keystream(clave: bytes, nonce: bytes, longitud: int) -> bytes:
    salida = bytearray()
    contador = 0
    while len(salida) < longitud:
        salida += hmac.new(clave, nonce + contador.to_bytes(8, "big"), hashlib.sha256).digest()
        contador += 1
    return bytes(salida[:longitud])


def cifrar(valor: str) -> str:
    clave_cifrado, clave_mac = _claves()
    nonce = secrets.token_bytes(_NONCE)
    claro = valor.encode("utf-8")
    flujo = _keystream(clave_cifrado, nonce, len(claro))
    cifrado = bytes(a ^ b for a, b in zip(claro, flujo, strict=True))
    etiqueta = hmac.new(clave_mac, nonce + cifrado, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(nonce + etiqueta + cifrado).decode("ascii")


def descifrar(valor_cifrado: str) -> str:
    clave_cifrado, clave_mac = _claves()
    try:
        crudo = base64.urlsafe_b64decode(valor_cifrado.encode("ascii"))
    except Exception as error:
        raise APIError("secreto_indescifrable", "El secreto guardado está dañado.", 409) from error
    if len(crudo) < _NONCE + _BLOQUE:
        raise APIError("secreto_indescifrable", "El secreto guardado está dañado.", 409)
    nonce = crudo[:_NONCE]
    etiqueta = crudo[_NONCE : _NONCE + _BLOQUE]
    cifrado = crudo[_NONCE + _BLOQUE :]
    esperada = hmac.new(clave_mac, nonce + cifrado, hashlib.sha256).digest()
    if not hmac.compare_digest(etiqueta, esperada):
        raise APIError(
            "secreto_indescifrable",
            "No se pudo descifrar el secreto: la clave maestra cambió o el dato fue alterado.",
            409,
        )
    flujo = _keystream(clave_cifrado, nonce, len(cifrado))
    claro = bytes(a ^ b for a, b in zip(cifrado, flujo, strict=True))
    return claro.decode("utf-8")
