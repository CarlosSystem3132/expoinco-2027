"""Esquemas de ejecutivos y administradores (RF-08, RF-18)."""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.telefonos import normalizar_whatsapp as _normalizar
from app.models.enums import EstadoUsuario, Rol


class PeticionCrearUsuario(BaseModel):
    correo: EmailStr
    password: str = Field(min_length=10, max_length=200)
    rol: Rol
    whatsapp: str
    nombre: str | None = Field(default=None, max_length=120)
    apellido: str | None = Field(default=None, max_length=120)
    ci: str | None = Field(default=None, max_length=30)
    direccion: str | None = Field(default=None, max_length=250)
    experiencia: str | None = Field(default=None, max_length=500)
    meta_monto: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    meta_ventas: int | None = Field(default=None, ge=0)

    @field_validator("whatsapp")
    @classmethod
    def _whatsapp(cls, v: str) -> str:
        # Normalizado a E.164 con phonenumbers (docs/04 «Restricciones»).
        return _normalizar(v)


class PeticionEditarUsuario(BaseModel):
    whatsapp: str | None = None
    nombre: str | None = Field(default=None, max_length=120)
    apellido: str | None = Field(default=None, max_length=120)
    ci: str | None = Field(default=None, max_length=30)
    direccion: str | None = Field(default=None, max_length=250)
    experiencia: str | None = Field(default=None, max_length=500)
    meta_monto: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    meta_ventas: int | None = Field(default=None, ge=0)

    @field_validator("whatsapp")
    @classmethod
    def _whatsapp(cls, v: str | None) -> str | None:
        return _normalizar(v) if v else v


class PeticionMiPerfil(BaseModel):
    """Lo único que el ejecutivo puede cambiar de sí mismo (docs/03 «Mi perfil»)."""

    nombre: str | None = Field(default=None, max_length=120)
    apellido: str | None = Field(default=None, max_length=120)
    experiencia: str | None = Field(default=None, max_length=500)
    meta_monto: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    meta_ventas: int | None = Field(default=None, ge=0)
    direccion: str | None = Field(default=None, max_length=250)


class PeticionEstadoUsuario(BaseModel):
    estado: EstadoUsuario
    motivo: str | None = Field(default=None, max_length=400)


class PeticionRestablecerPassword(BaseModel):
    password_nueva: str | None = Field(default=None, min_length=10, max_length=200)


class RespuestaUsuario(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    correo: EmailStr
    rol: Rol
    whatsapp: str
    nombre: str | None = None
    apellido: str | None = None
    ci: str | None = None
    direccion: str | None = None
    experiencia: str | None = None
    meta_monto: Decimal | None = None
    meta_ventas: int | None = None
    estado: EstadoUsuario
    debe_cambiar_password: bool
    ultima_conexion: datetime | None = None
    creado_en: datetime


class RespuestaPasswordVisible(BaseModel):
    """La contraseña se muestra una sola vez al crearla o restablecerla (docs/03)."""

    usuario_id: uuid.UUID
    password: str
    aviso: str = "Anote esta contraseña: no volverá a mostrarse."
