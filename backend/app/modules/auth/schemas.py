"""Esquemas Pydantic de acceso y sesión."""

import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.enums import Rol


class PeticionLogin(BaseModel):
    correo: EmailStr
    password: str = Field(min_length=1, max_length=200)
    dispositivo: str | None = Field(default=None, max_length=200)


class PeticionRefresh(BaseModel):
    refresh_token: str = Field(min_length=10)


class PeticionCambioPassword(BaseModel):
    password_actual: str = Field(min_length=1, max_length=200)
    password_nueva: str = Field(min_length=10, max_length=200)


class DatosUsuario(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    correo: EmailStr
    rol: Rol
    nombre: str | None = None
    apellido: str | None = None
    whatsapp: str
    debe_cambiar_password: bool = False


class RespuestaLogin(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expira_en_minutos: int
    debe_cambiar_password: bool
    usuario: DatosUsuario


class RespuestaRefresh(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expira_en_minutos: int
