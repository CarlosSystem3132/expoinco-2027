"""Esquemas de cuentas bancarias y QR (RF-34)."""

import uuid
from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class PeticionCuentaPago(BaseModel):
    banco: str = Field(min_length=1, max_length=120)
    titular: str = Field(min_length=1, max_length=160)
    numero: str = Field(min_length=1, max_length=60)
    tipo_cuenta: str = Field(min_length=1, max_length=40)
    moneda: str = Field(default="USD", max_length=10)
    imagen_qr: uuid.UUID | None = None
    qr_vence: date | None = None
    instrucciones: str | None = Field(default=None, max_length=500)
    activa: bool = True
    orden: int = Field(default=0, ge=0)


class PeticionEditarCuentaPago(BaseModel):
    banco: str | None = Field(default=None, min_length=1, max_length=120)
    titular: str | None = Field(default=None, min_length=1, max_length=160)
    numero: str | None = Field(default=None, min_length=1, max_length=60)
    tipo_cuenta: str | None = Field(default=None, min_length=1, max_length=40)
    moneda: str | None = Field(default=None, max_length=10)
    imagen_qr: uuid.UUID | None = None
    qr_vence: date | None = None
    instrucciones: str | None = Field(default=None, max_length=500)
    activa: bool | None = None
    orden: int | None = Field(default=None, ge=0)


class RespuestaCuentaPago(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    banco: str
    titular: str
    numero: str
    tipo_cuenta: str
    moneda: str
    imagen_qr: uuid.UUID | None = None
    qr_vence: date | None = None
    instrucciones: str | None = None
    activa: bool
    orden: int
    qr_por_vencer: bool = False
