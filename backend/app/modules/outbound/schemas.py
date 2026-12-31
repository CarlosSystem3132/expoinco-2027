"""Esquemas de envíos, exclusiones y cuenta de correo (RF-07, RF-30)."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PeticionExclusion(BaseModel):
    tipo: str = Field(pattern="^(correo|dominio|telefono)$")
    valor: str = Field(min_length=3, max_length=180)
    motivo: str | None = Field(default=None, max_length=300)


class RespuestaExclusion(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tipo: str
    valor: str
    motivo: str | None = None
    creado_en: datetime


class PeticionCuentaCorreo(BaseModel):
    """La contraseña se escribe y no se vuelve a mostrar (docs/09)."""

    password_buzon: str | None = Field(default=None, min_length=1, max_length=200)
    tope_diario: int | None = Field(default=None, ge=1, le=10000)
    calentamiento_diario: int | None = Field(default=None, ge=1, le=10000)
    calentamiento_activo: bool | None = None


class RespuestaCuentaCorreo(BaseModel):
    buzon: str
    password_definida: bool
    tope_diario: int | None = None
    calentamiento_diario: int | None = None
    calentamiento_activo: bool
    enviados_hoy: int
    limite_efectivo_hoy: int | None = None


class RespuestaEnvio(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    empresa_id: uuid.UUID | None = None
    tipo: str
    destinatario: str
    documento_id: uuid.UUID | None = None
    estado: str
    intentos: int
    error: str | None = None
    creado_en: datetime


class PeticionEnviarDocumento(BaseModel):
    destinatario: str | None = Field(default=None, max_length=180)
    asunto: str | None = Field(default=None, max_length=250)


class PeticionEnviarCorreo(BaseModel):
    empresa_id: uuid.UUID
    plantilla_version_id: uuid.UUID
    destinatario: str | None = Field(default=None, max_length=180)
