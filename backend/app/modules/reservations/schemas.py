"""Esquemas de retenciones y operaciones (RF-14, RF-42, RF-51)."""

import uuid
from datetime import date, datetime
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
    #: Contacto y cargo de la negociación, opcionales (docs/03 §4).
    contacto_nombre: str | None = Field(default=None, max_length=160)
    contacto_cargo: str | None = Field(default=None, max_length=120)
    forma_pago: str | None = Field(default=None, pattern="^(contado|2_cuotas)$")
    #: Solo con 2 cuotas: monto pactado de la primera cuota (nunca menor al 50 % del
    #: total) y fecha comprometida de la segunda cuota o saldo (petición del propietario).
    monto_primera_cuota: Decimal | None = Field(default=None, gt=0, decimal_places=2)
    fecha_compromiso_saldo: date | None = None
    #: Descuento del ejecutivo, solo porcentajes permitidos por el Admin (docs/07).
    descuento_pct: Decimal | None = Field(default=None, ge=0, le=100, decimal_places=2)
    #: Solo el Admin edita el total, con motivo (docs/03 §4, docs/07).
    total_ajuste: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    motivo_ajuste: str | None = Field(default=None, max_length=400)


class PeticionTransicion(BaseModel):
    """Cambio de estado de una operación existente."""

    disparador: Disparador
    motivo: str | None = Field(default=None, max_length=400)


class PeticionCancelar(BaseModel):
    """Cancelación con motivo: el disparador lo deriva el servicio según la fase (docs/07)."""

    motivo: str = Field(min_length=1, max_length=400)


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
    monto_primera_cuota: Decimal | None = None
    fecha_compromiso_saldo: date | None = None
    subtotal: Decimal
    descuento_pct: Decimal
    total: Decimal
    motivo_cierre: str | None = None
    creado_en: datetime
    stands: list[RespuestaLineaStand] = []


class LineaStandPublica(BaseModel):
    """Línea del formulario web: stand con Básico (por defecto) u Oro, o paquete."""

    stand_id: uuid.UUID
    paquete_id: uuid.UUID | None = None


class PeticionReservaWeb(BaseModel):
    """Formulario de reserva del sitio (docs/05 §1): solicitud con datos de la empresa."""

    empresa: str = Field(min_length=1, max_length=200)  # razón social
    contacto_nombre: str = Field(min_length=1, max_length=160)
    contacto_cargo: str | None = Field(default=None, max_length=120)
    correo: str | None = Field(default=None, max_length=180)
    rubro: str | None = Field(default=None, max_length=120)
    pais: str = Field(min_length=1, max_length=80)
    whatsapp: str = Field(min_length=6, max_length=30)
    telefono: str | None = Field(default=None, max_length=30)
    stands: list[LineaStandPublica] = Field(min_length=1)  # sin máximo (docs/07)
    token_sesion: str | None = Field(default=None, min_length=8, max_length=120)
    #: Token del captcha Turnstile cuando está activo.
    turnstile_token: str | None = Field(default=None, max_length=400)


class RespuestaReservaWeb(BaseModel):
    codigo: str
    operacion_id: str
    empresa_id: str
    empresa_creada: bool
    stands: list[str]
    estado_web: str
    total_referencial: str
    ejecutivo: dict
    constancia: dict | None = None
    confirmacion_enviada: bool
    whatsapp_url: str
    texto_whatsapp: str
    #: Si el navegador bloquea la apertura de WhatsApp, la web ofrece este botón (RF-15).
    texto_boton_abrir_whatsapp: str = "Abrir WhatsApp"
