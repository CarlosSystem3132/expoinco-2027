"""Esquemas de pagos, conciliación y excepciones de venta (RF-20, RF-36, RF-45 a RF-49)."""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PeticionRegistrarPago(BaseModel):
    """Registro de un pago sobre una operación (docs/07 «Pagos», docs/03 §4)."""

    monto: Decimal = Field(gt=0, decimal_places=2)
    moneda: str = Field(default="USD", pattern="^(USD|BOB|Bs)$")
    #: Obligatorio: número de transacción o de recibo, sin repetidos (RF-46).
    numero_transaccion: str = Field(min_length=1, max_length=80)
    comprobante_id: uuid.UUID | None = None
    cuenta_pago_id: uuid.UUID | None = None
    #: Solo si la operación aún no tiene forma de pago fijada.
    forma_pago: str | None = Field(default=None, pattern="^(contado|2_cuotas)$")


class RespuestaPago(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    operacion_id: uuid.UUID
    numero: int
    monto_usd: Decimal
    moneda_recibida: str
    monto_recibido: Decimal
    tipo_cambio: Decimal
    fecha: datetime
    numero_transaccion: str
    cuenta_pago_id: uuid.UUID | None = None
    conciliacion: str
    anulado: bool
    motivo_anulacion: str | None = None
    devolucion: Decimal | None = None


class PeticionConciliarPago(BaseModel):
    accion: str = Field(pattern="^(conciliado|observado)$")
    motivo: str | None = Field(default=None, max_length=400)


class PeticionAnularPago(BaseModel):
    motivo: str = Field(min_length=1, max_length=400)


class PeticionDevolucion(BaseModel):
    monto: Decimal = Field(gt=0, decimal_places=2)
    motivo: str = Field(min_length=1, max_length=400)


class RespuestaSaldo(BaseModel):
    total: Decimal
    pagado: Decimal
    saldo: Decimal
    fecha_limite_saldo: str | None = None
    saldo_vencido: bool
    pagos_validos: int
    #: Fecha comprometida de la segunda cuota pactada en la negociación, si existe.
    fecha_compromiso_saldo: str | None = None
    compromiso_vencido: bool = False


class PeticionCambiarStand(BaseModel):
    stand_actual_id: uuid.UUID
    stand_nuevo_id: uuid.UUID
    motivo: str | None = Field(default=None, max_length=400)


class PeticionCancelacionParcial(BaseModel):
    stands_retirar: list[uuid.UUID] = Field(min_length=1)
    #: Con un solo stand restante se elige Básico u Oro (docs/07).
    paquete_destino_id: uuid.UUID | None = None
    motivo: str = Field(min_length=1, max_length=400)


class PeticionBajaEjecutivo(BaseModel):
    ejecutivo_destino_id: uuid.UUID
    motivo: str = Field(min_length=1, max_length=400)
