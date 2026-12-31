"""Contraseñas con Argon2id y sesiones JWT revocables (RNF-03, docs/06)."""

import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.core.config import get_settings
from app.core.errors import error_no_autenticado

_ph = PasswordHasher()  # Argon2id por defecto en argon2-cffi


def ahora() -> datetime:
    """Todas las fechas se guardan en UTC (AGENTS.md)."""
    return datetime.now(UTC)


def vencida(expira: datetime) -> bool:
    """True si la fecha ya pasó. SQLite devuelve fechas sin zona: se normalizan a UTC."""
    if expira.tzinfo is None:
        expira = expira.replace(tzinfo=UTC)
    return expira <= ahora()


def hash_password(password: str) -> str:
    return _ph.hash(password)


def verificar_password(hash_guardado: str, password: str) -> bool:
    try:
        _ph.verify(hash_guardado, password)
        return True
    except (VerifyMismatchError, InvalidHashError, Exception):
        return False


def password_necesita_rehash(hash_guardado: str) -> bool:
    try:
        return _ph.check_needs_rehash(hash_guardado)
    except Exception:
        return False


def crear_access_token(usuario_id: uuid.UUID, rol: str, extra: dict[str, Any] | None = None) -> str:
    s = get_settings()
    expira = ahora() + timedelta(minutes=s.jwt_access_minutes)
    carga: dict[str, Any] = {
        "sub": str(usuario_id),
        "rol": rol,
        "tipo": "access",
        "exp": expira,
        "iat": ahora(),
        "jti": secrets.token_urlsafe(16),
    }
    if extra:
        carga.update(extra)
    return jwt.encode(carga, s.jwt_secret, algorithm=s.jwt_algoritmo)


def crear_refresh_token() -> tuple[str, str, datetime]:
    """Devuelve (token en claro, hash que se guarda, expiración). El token no se guarda."""
    s = get_settings()
    token = secrets.token_urlsafe(48)
    expira = ahora() + timedelta(days=s.jwt_refresh_days)
    return token, hash_token(token), expira


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def decodificar_access_token(token: str) -> dict[str, Any]:
    s = get_settings()
    try:
        carga = jwt.decode(token, s.jwt_secret, algorithms=[s.jwt_algoritmo])
    except jwt.ExpiredSignatureError as error:
        raise error_no_autenticado("La sesión expiró.") from error
    except jwt.PyJWTError as error:
        raise error_no_autenticado("Credenciales inválidas.") from error
    if carga.get("tipo") != "access":
        raise error_no_autenticado("Tipo de token inválido.")
    return carga
