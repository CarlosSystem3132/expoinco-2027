"""Esquemas de precios, promociones y descuentos (RF-04, RF-11, RF-44)."""

import uuid
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PeticionPromocion(BaseModel):
    nombre: str = Field(min_length=1, max_length=120)
    tipo: str = Field(pattern="^(porcentaje|monto)$")
    valor: Decimal = Field(ge=0, decimal_places=2)
    detalle: str | None = Field(default=None, max_length=400)
    #: Códigos de stand separados por coma; vacío = todos los stands.
    stands: str | None = Field(default=None, max_length=400)
    desde: date | None = None
    hasta: date | None = None
    activa: bool = False


class PeticionEditarPromocion(BaseModel):
    nombre: str | None = Field(default=None, min_length=1, max_length=120)
    tipo: str | None = Field(default=None, pattern="^(porcentaje|monto)$")
    valor: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    detalle: str | None = Field(default=None, max_length=400)
    stands: str | None = Field(default=None, max_length=400)
    desde: date | None = None
    hasta: date | None = None
    activa: bool | None = None


class RespuestaPromocion(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nombre: str
    tipo: str
    valor: Decimal
    detalle: str | None = None
    stands: str | None = None
    desde: date | None = None
    hasta: date | None = None
    activa: bool
    vigente: bool = False


class PeticionAplicarDescuento(BaseModel):
    """Descuento del ejecutivo: solo porcentajes permitidos por el Admin (docs/07)."""

    descuento_pct: Decimal = Field(ge=0, le=100, decimal_places=2)
    motivo: str | None = Field(default=None, max_length=400)


class PeticionEditarTotal(BaseModel):
    """Solo el Admin edita el total, con motivo (docs/03 §4, docs/07)."""

    total: Decimal = Field(ge=0, decimal_places=2)
    motivo: str = Field(min_length=1, max_length=400)


class RespuestaPrecio(BaseModel):
    subtotal: Decimal
    promocion_id: uuid.UUID | None = None
    promocion_nombre: str | None = None
    descuento_pct: Decimal = Decimal("0.00")
    total: Decimal
    origen_descuento: str  # "promocion" | "ejecutivo" | "ninguno"
