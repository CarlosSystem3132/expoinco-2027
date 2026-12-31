"""Esquemas de configuración y evento (RF-11)."""

import uuid
from datetime import date
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class PeticionEvento(BaseModel):
    nombre: str = Field(min_length=1, max_length=200)
    fecha_inicio: date
    fecha_fin: date
    lugar: str = Field(min_length=1, max_length=250)
    meta_ocupacion: int = Field(default=100, ge=0, le=1000)
    activo: bool = True


class RespuestaEvento(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nombre: str
    fecha_inicio: date
    fecha_fin: date
    lugar: str
    meta_ocupacion: int
    activo: bool


class PeticionConfiguracion(BaseModel):
    clave: str = Field(min_length=1, max_length=120)
    valor: Any


class RespuestaConfiguracion(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    clave: str
    valor: Any
    version: int
