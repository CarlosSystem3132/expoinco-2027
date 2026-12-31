"""Esquemas de plantillas versionadas y tema de marca (RF-06, RF-22)."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class BloquePlantilla(BaseModel):
    """Bloque de cuerpo: texto, texto_formato o clausula (docs/09)."""

    tipo: str = Field(pattern="^(texto|texto_formato|clausula)$")
    contenido: str = Field(min_length=1, max_length=8000)
    #: Un bloque «clausula» puede quedar bloqueado y entonces no se edita.
    bloqueado: bool = False


class PeticionCrearPlantilla(BaseModel):
    nombre: str = Field(min_length=1, max_length=160)
    tipo: str = Field(
        pattern="^(constancia|invitacion_correo|invitacion|propuesta|contrato|nutricion)$"
    )
    layout: str = Field(default="membrete", pattern="^(membrete|invitacion|texto_plano)$")
    bloques: list[BloquePlantilla] = Field(min_length=1)
    asunto: str | None = Field(default=None, max_length=250)


class PeticionNuevaVersion(BaseModel):
    bloques: list[BloquePlantilla] = Field(min_length=1)
    asunto: str | None = Field(default=None, max_length=250)


class PeticionEditarCuerpo(BaseModel):
    """Edición del cuerpo permitido; los bloques bloqueados no cambian (docs/09)."""

    bloques: list[BloquePlantilla] = Field(min_length=1)


class RespuestaVersion(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    numero: int
    asunto: str | None = None
    bloques: str
    estado: str
    propietario_id: uuid.UUID | None = None
    creado_en: datetime


class RespuestaPlantilla(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tipo: str
    nombre: str
    layout: str
    predeterminada: bool
    versiones: list[RespuestaVersion] = []


class PeticionDuplicar(BaseModel):
    nombre: str | None = Field(default=None, max_length=160)


class PeticionMarca(BaseModel):
    """Tema de marca; los valores por defecto son los de EXPOINCO (docs/09)."""

    nombre: str | None = Field(default=None, max_length=120)
    subtitulo: str | None = Field(default=None, max_length=200)
    firma_pie: str | None = Field(default=None, max_length=120)
    color_primario: str | None = Field(default=None, pattern="^#[0-9A-Fa-f]{6}$")
    color_secundario: str | None = Field(default=None, pattern="^#[0-9A-Fa-f]{6}$")
    color_oscuro: str | None = Field(default=None, pattern="^#[0-9A-Fa-f]{6}$")
