"""Operaciones sobre stands, retenciones y pagos (docs/04, docs/07).

Aquí vive la garantía de que ningún stand se compromete dos veces:
índices únicos parciales en la base de datos, no comprobaciones en el código.
"""

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel, columna_enum
from app.models.enums import Conciliacion, FaseOperacion, Origen


class Operacion(BaseModel):
    __tablename__ = "operacion"
    __table_args__ = (
        UniqueConstraint("codigo", name="uq_operacion_codigo"),
        Index("ix_operacion_evento_fase", "evento_id", "fase"),
        Index("ix_operacion_ejecutivo_fase", "ejecutivo_id", "fase"),
        CheckConstraint("descuento_pct >= 0 AND descuento_pct <= 100", name="descuento_valido"),
        CheckConstraint("total >= 0", name="total_no_negativo"),
    )

    evento_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evento.id", ondelete="RESTRICT"), nullable=False
    )
    codigo: Mapped[str] = mapped_column(String(30), nullable=False)
    empresa_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("empresa.id", ondelete="RESTRICT"), nullable=False
    )
    ejecutivo_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), nullable=True
    )
    fase: Mapped[FaseOperacion] = columna_enum(FaseOperacion)
    origen: Mapped[Origen] = columna_enum(Origen)
    # El bloqueo no vence: vence_en es NULL mientras la fase sea bloqueo (docs/07).
    vence_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    bloqueado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    precio_congelado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    extensiones: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    forma_pago: Mapped[str | None] = mapped_column(String(20))
    #: Pactados en el formulario de negociación cuando la forma de pago es 2 cuotas
    #: (petición del propietario): monto de la primera cuota y fecha comprometida del
    #: saldo. La primera cuota nunca baja del 50 % y la fecha no pasa del tope del saldo.
    monto_primera_cuota: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    fecha_compromiso_saldo: Mapped[date | None] = mapped_column()
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    promocion_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("promocion.id", ondelete="SET NULL"), nullable=True
    )
    descuento_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=0)
    total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    motivo_ajuste: Mapped[str | None] = mapped_column(String(400))
    motivo_cierre: Mapped[str | None] = mapped_column(String(400))

    stands: Mapped[list["OperacionStand"]] = relationship(
        back_populates="operacion", cascade="all, delete-orphan"
    )
    pagos: Mapped[list["Pago"]] = relationship(back_populates="operacion")


class OperacionStand(BaseModel):
    """Un stand solo puede estar en UNA operacion_stand activa (índice único parcial)."""

    __tablename__ = "operacion_stand"
    __table_args__ = (
        Index(
            "uq_operacion_stand_activo",
            "stand_id",
            unique=True,
            postgresql_where=text("activo"),
            sqlite_where=text("activo"),
        ),
        Index("ix_operacion_stand_operacion", "operacion_id"),
    )

    operacion_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("operacion.id", ondelete="CASCADE"), nullable=False
    )
    stand_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stand.id", ondelete="RESTRICT"), nullable=False
    )
    paquete_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("paquete.id", ondelete="SET NULL"), nullable=True
    )
    grupo_paquete: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    precio_aplicado: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    beneficios: Mapped[str | None] = mapped_column(String(2000))
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    operacion: Mapped["Operacion"] = relationship(back_populates="stands")


class Retencion(BaseModel):
    """Retención temporal del formulario web. No es un estado del stand (docs/07, RF-51).

    Una predicción basada en `now()` no puede formar parte de un índice parcial porque no es
    inmutable, así que la vigencia se materializa en la columna `activa`: el servicio marca
    como inactivas las retenciones vencidas dentro de la misma transacción antes de insertar.
    """

    __tablename__ = "retencion"
    __table_args__ = (
        Index(
            "uq_retencion_vigente",
            "stand_id",
            unique=True,
            postgresql_where=text("activa"),
            sqlite_where=text("activa"),
        ),
        Index("ix_retencion_token", "token_sesion"),
        Index("ix_retencion_vence", "vence_en"),
    )

    evento_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evento.id", ondelete="CASCADE"), nullable=False
    )
    stand_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stand.id", ondelete="CASCADE"), nullable=False
    )
    token_sesion: Mapped[str] = mapped_column(String(120), nullable=False)
    vence_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    activa: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    liberada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Pago(BaseModel):
    """Pagos. El desarrollo completo es de la fase B2; aquí se crea el esquema."""

    __tablename__ = "pago"
    __table_args__ = (
        # El número de transacción o recibo no se repite (RF-46, docs/07).
        Index(
            "uq_pago_transaccion",
            "cuenta_pago_id",
            "numero_transaccion",
            unique=True,
            postgresql_where=text("NOT anulado"),
            sqlite_where=text("NOT anulado"),
        ),
        CheckConstraint("monto_usd >= 0", name="monto_usd_no_negativo"),
    )

    operacion_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("operacion.id", ondelete="RESTRICT"), nullable=False
    )
    numero: Mapped[int] = mapped_column(Integer, nullable=False)
    monto_usd: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    moneda_recibida: Mapped[str] = mapped_column(String(10), nullable=False, default="USD")
    monto_recibido: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    tipo_cambio: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False, default=1)
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    comprobante: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("archivo.id", ondelete="SET NULL"), nullable=True
    )
    numero_transaccion: Mapped[str] = mapped_column(String(80), nullable=False)
    cuenta_pago_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("cuenta_pago.id", ondelete="SET NULL"), nullable=True
    )
    conciliacion: Mapped[Conciliacion] = columna_enum(Conciliacion, default=Conciliacion.PENDIENTE)
    conciliado_por: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), nullable=True
    )
    registrado_por: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), nullable=True
    )
    anulado: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    motivo_anulacion: Mapped[str | None] = mapped_column(String(400))
    anulado_por: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), nullable=True
    )
    devolucion: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))

    operacion: Mapped["Operacion"] = relationship(back_populates="pagos")
