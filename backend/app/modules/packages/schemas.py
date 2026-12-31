"""Esquemas de paquetes (RF-05, docs/07 «Stands y paquetes»)."""

import uuid
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class BeneficioEntrada(BaseModel):
    posicion_stand: int = Field(ge=1, le=3)
    texto: str = Field(min_length=1, max_length=300)
    orden: int = Field(default=0, ge=0)


class PeticionCrearPaquete(BaseModel):
    nombre: str = Field(min_length=1, max_length=60)
    descripcion: str | None = Field(default=None, max_length=400)
    precio: Decimal = Field(ge=0, decimal_places=2)
    stands_incluidos: int = Field(ge=1, le=3)
    aplica_a: str = Field(default="stand", max_length=30)
    activo: bool = True
    orden: int = Field(default=0, ge=0)
    beneficios: list[BeneficioEntrada] = Field(default_factory=list)


class PeticionEditarPaquete(BaseModel):
    nombre: str | None = Field(default=None, min_length=1, max_length=60)
    descripcion: str | None = Field(default=None, max_length=400)
    precio: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    stands_incluidos: int | None = Field(default=None, ge=1, le=3)
    activo: bool | None = None
    orden: int | None = Field(default=None, ge=0)
    beneficios: list[BeneficioEntrada] | None = None


class RespuestaBeneficio(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    posicion_stand: int
    texto: str
    orden: int


class RespuestaPaquete(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nombre: str
    descripcion: str | None = None
    precio: Decimal
    stands_incluidos: int
    aplica_a: str
    activo: bool
    orden: int
    beneficios: list[RespuestaBeneficio] = []


class PeticionReordenar(BaseModel):
    orden: list[uuid.UUID]
