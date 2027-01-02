"""Esquemas de documentos, archivos y enlaces temporales (RF-21, RF-56)."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class LineaDocumento(BaseModel):
    """Un stand incluido en el documento (lista `stands[]` de docs/09)."""

    stand_id: uuid.UUID
    paquete_id: uuid.UUID | None = None


class PeticionGenerarDocumento(BaseModel):
    """Generar, previsualizar o emitir un documento desde una plantilla publicada.

    `plantilla_version_id` es opcional solo para el documento de detalle de la
    negociación, que no usa plantilla (petición del propietario)."""

    plantilla_version_id: uuid.UUID | None = None
    empresa_id: uuid.UUID
    operacion_id: uuid.UUID | None = None
    #: Stands del documento si no hay operación (uno o varios, `stands[]`).
    stands: list[LineaDocumento] = Field(default_factory=list)
    contacto_nombre: str | None = Field(default=None, max_length=160)
    #: Carta (por defecto) o A4 (docs/09).
    pagina: str = Field(default="letter", pattern="^(letter|A4)$")
    #: Solo constancia: código visible; si falta se genera uno.
    codigo_documento: str | None = Field(default=None, max_length=40)
    validez_horas: int | None = Field(default=None, ge=1, le=720)


class RespuestaDocumento(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    empresa_id: uuid.UUID
    operacion_id: uuid.UUID | None = None
    plantilla_version_id: uuid.UUID | None = None
    archivo_id: uuid.UUID | None = None
    creado_en: datetime


class PeticionCrearEnlace(BaseModel):
    tipo: str = Field(pattern="^(qr|contrato_modelo|propuesta|constancia)$")
    recurso: str = Field(min_length=1, max_length=400)
    validez_horas: int = Field(default=24, ge=1, le=720)


class RespuestaEnlace(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    token: str
    tipo: str
    recurso: str
    vence_en: datetime
    url: str = ""


class RespuestaArchivo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nombre: str
    mime: str
    tamano: int
