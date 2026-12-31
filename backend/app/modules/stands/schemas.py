"""Esquemas del plano y el inventario (RF-03, RF-13, RF-14)."""

import uuid
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import EstadoStand


class PeticionCrearStand(BaseModel):
    codigo: str = Field(min_length=1, max_length=20)
    numero: int = Field(ge=1)
    sector: str = Field(min_length=1, max_length=160)
    ubicacion: str | None = Field(default=None, max_length=160)
    area: Decimal = Field(gt=0, decimal_places=2)
    precio_m2: Decimal = Field(ge=0, decimal_places=2)
    precio_fijo: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    mapref: str | None = Field(default=None, max_length=40)
    paquete_defecto_id: uuid.UUID | None = None
    notas: str | None = Field(default=None, max_length=500)


class PeticionEditarStand(BaseModel):
    sector: str | None = Field(default=None, min_length=1, max_length=160)
    ubicacion: str | None = Field(default=None, max_length=160)
    area: Decimal | None = Field(default=None, gt=0, decimal_places=2)
    precio_m2: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    precio_fijo: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    mapref: str | None = Field(default=None, max_length=40)
    paquete_defecto_id: uuid.UUID | None = None
    notas: str | None = Field(default=None, max_length=500)
    version: int | None = None


class PeticionHabilitarStand(BaseModel):
    habilitado: bool
    motivo: str | None = Field(default=None, max_length=400)


class RespuestaStand(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    codigo: str
    numero: int
    sector: str
    ubicacion: str | None = None
    area: Decimal
    precio_m2: Decimal
    precio_fijo: Decimal | None = None
    mapref: str | None = None
    paquete_defecto: uuid.UUID | None = None
    estado: EstadoStand
    habilitado: bool
    version: int
    notas: str | None = None


class RespuestaStandPublico(BaseModel):
    """Lo que ve cualquiera en el plano: ocupado o libre, sin datos del cliente (docs/07)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    codigo: str
    numero: int
    sector: str
    ubicacion: str | None = None
    area: Decimal
    precio_m2: Decimal
    precio_fijo: Decimal | None = None
    mapref: str | None = None
    # La web solo conoce Disponible, Reservado y Vendido (docs/07); lo calcula el router.
    estado_web: str = "disponible"
    habilitado: bool


class PeticionCrearLoteStands(BaseModel):
    """Alta de los 52 stands de una sola vez (criterio de aceptación de W1)."""

    precio_m2: Decimal = Field(ge=0, decimal_places=2)
    area: Decimal = Field(gt=0, decimal_places=2)
    stands: list[PeticionCrearStand]


class RespuestaLoteStands(BaseModel):
    creados: int
    omitidos: int
    codigos_omitidos: list[str]
