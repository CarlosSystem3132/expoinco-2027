"""Esquemas de retenciones y operaciones (RF-14, RF-42, RF-51)."""
import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import FaseOperacion, Origen
from app.modules.reservations.states import Disparador


class PeticionRetener(BaseModel):
    stands: list[uuid.UUID] = Field(min_length=1)
    token_sesion: str = Field(min_length=8, max_length=120)


class RespuestaRetencion(BaseModel):
    stands: list[uuid.UUID]
    token_sesion: str
    vence_en: datetime
    minutos: int
    mensaje: str = "Stands retenidos mientras completa el formulario."


class PeticionLiberarRetencion(BaseModel):
    token_sesion: str = Field(min_length=8, max_length=120)
    stands: list[uuid.UUID] | None = None


class LineaStand(BaseModel):
    stand_id: uuid.UUID
    paquete_id: uuid.UUID | None = None


class PeticionConfirmarReserva(BaseModel):
    """Reserva confirmada desde la web o el ChatBot: Disponible -> Bloqueado."""

    empresa_id: uuid.UUID
    stands: list[LineaStand] = Field(min_length=1)
    origen: Origen
    token_sesion: str | None = Field(default=None, max_length=120)
    ejecutivo_id: uuid.UUID | None = None


class PeticionIniciarNegociacion(BaseModel):
    empresa_id: uuid.UUID
    stands: list[LineaStand] = Field(min_length=1)
    origen: Origen = Origen.LOCAL
    ejecutivo_id: uuid.UUID | None = None
    forma_pago: str | None = Field(default=None, max_length=20)


class PeticionTransicion(BaseModel):
    """Cambio de estado de una operación existente."""

    disparador: Disparador
    motivo: str | None = Field(default=None, max_length=400)


class PeticionCambiarStand(BaseModel):
    stand_actual_id: uuid.UUID
    stand_nuevo_id: uuid.UUID
    motivo: str | None = Field(default=None, max_length=400)


class RespuestaLineaStand(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    stand_id: uuid.UUID
    codigo: str | None = None
    paquete_id: uuid.UUID | None = None
    precio_aplicado: Decimal
    activo: bool


class RespuestaOperacion(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    codigo: str
    empresa_id: uuid.UUID
    ejecutivo_id: uuid.UUID | None = None
    fase: FaseOperacion
    origen: Origen
    vence_en: datetime | None = None
    bloqueado_en: datetime | None = None
    precio_congelado_en: datetime | None = None
    extensiones: int
    forma_pago: str | None = None
    subtotal: Decimal
    descuento_pct: Decimal
    total: Decimal
    motivo_cierre: str | None = None
    creado_en: datetime
    stands: list[RespuestaLineaStand] = []
