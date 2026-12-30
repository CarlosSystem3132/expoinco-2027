"""Catálogo comercial: stands, paquetes, promociones, cuentas, FAQ y conocimiento."""
import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel, pk_uuid
from app.models.enums import EstadoStand


class Stand(BaseModel):
    """Inventario único. `version` permite el bloqueo optimista (docs/04, AGENTS.md)."""

    __tablename__ = "stand"
    __table_args__ = (
        UniqueConstraint("evento_id", "codigo", name="uq_stand_evento_codigo"),
        CheckConstraint("area > 0", name="area_positiva"),
        CheckConstraint("precio_m2 >= 0", name="precio_m2_no_negativo"),
        CheckConstraint("precio_fijo IS NULL OR precio_fijo >= 0", name="precio_fijo_no_negativo"),
        Index("ix_stand_evento_estado", "evento_id", "estado"),
        Index("ix_stand_evento_sector", "evento_id", "sector"),
    )

    evento_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evento.id", ondelete="RESTRICT"), nullable=False
    )
    codigo: Mapped[str] = mapped_column(String(20), nullable=False)
    numero: Mapped[int] = mapped_column(Integer, nullable=False)
    sector: Mapped[str] = mapped_column(String(160), nullable=False)
    ubicacion: Mapped[str | None] = mapped_column(String(160))
    area: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    precio_m2: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    precio_fijo: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    mapref: Mapped[str | None] = mapped_column(String(40))
    paquete_defecto: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("paquete.id", ondelete="SET NULL", use_alter=True), nullable=True
    )
    estado: Mapped[EstadoStand] = mapped_column(nullable=False, default=EstadoStand.DISPONIBLE)
    habilitado: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    notas: Mapped[str | None] = mapped_column(String(500))


class Paquete(BaseModel):
    __tablename__ = "paquete"
    __table_args__ = (
        UniqueConstraint("evento_id", "nombre", name="uq_paquete_evento_nombre"),
        CheckConstraint("stands_incluidos IN (1,2,3)", name="stands_incluidos_valido"),
        CheckConstraint("precio >= 0", name="precio_no_negativo"),
    )

    evento_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evento.id", ondelete="RESTRICT"), nullable=False
    )
    nombre: Mapped[str] = mapped_column(String(60), nullable=False)
    descripcion: Mapped[str | None] = mapped_column(String(400))
    precio: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    stands_incluidos: Mapped[int] = mapped_column(Integer, nullable=False)
    aplica_a: Mapped[str] = mapped_column(String(30), nullable=False, default="stand")
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    orden: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    beneficios: Mapped[list["PaqueteBeneficio"]] = relationship(
        back_populates="paquete", cascade="all, delete-orphan", order_by="PaqueteBeneficio.orden"
    )


class PaqueteBeneficio(BaseModel):
    """Beneficios por cada stand incluido (posición 1, 2 o 3), RF-05."""

    __tablename__ = "paquete_beneficio"
    __table_args__ = (
        CheckConstraint("posicion_stand IN (1,2,3)", name="posicion_stand_valida"),
    )

    paquete_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("paquete.id", ondelete="CASCADE"), nullable=False
    )
    posicion_stand: Mapped[int] = mapped_column(Integer, nullable=False)
    texto: Mapped[str] = mapped_column(String(300), nullable=False)
    orden: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    paquete: Mapped["Paquete"] = relationship(back_populates="beneficios")


class Promocion(BaseModel):
    __tablename__ = "promocion"
    __table_args__ = (CheckConstraint("valor >= 0", name="valor_no_negativo"),)

    evento_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evento.id", ondelete="CASCADE"), nullable=False
    )
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    tipo: Mapped[str] = mapped_column(String(20), nullable=False)  # porcentaje | monto
    valor: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    detalle: Mapped[str | None] = mapped_column(String(400))
    stands: Mapped[str | None] = mapped_column(String(400))
    desde: Mapped[date | None] = mapped_column(Date)
    hasta: Mapped[date | None] = mapped_column(Date)
    activa: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class CuentaPago(BaseModel):
    """Cuentas bancarias y QR. Solo las activas consume la app (RF-34, RF-35)."""

    __tablename__ = "cuenta_pago"

    evento_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evento.id", ondelete="CASCADE"), nullable=False
    )
    banco: Mapped[str] = mapped_column(String(120), nullable=False)
    titular: Mapped[str] = mapped_column(String(160), nullable=False)
    numero: Mapped[str] = mapped_column(String(60), nullable=False)
    tipo_cuenta: Mapped[str] = mapped_column(String(40), nullable=False)
    moneda: Mapped[str] = mapped_column(String(10), nullable=False, default="USD")
    imagen_qr: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("archivo.id", ondelete="SET NULL"), nullable=True
    )
    qr_vence: Mapped[date | None] = mapped_column(Date)
    instrucciones: Mapped[str | None] = mapped_column(String(500))
    activa: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    orden: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class FAQ(BaseModel):
    __tablename__ = "faq"

    evento_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evento.id", ondelete="CASCADE"), nullable=False
    )
    pregunta: Mapped[str] = mapped_column(String(300), nullable=False)
    respuesta: Mapped[str] = mapped_column(String(1200), nullable=False)
    palabras_clave: Mapped[str | None] = mapped_column(String(300))
    activa: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class Conocimiento(BaseModel):
    """Conocimiento oficial que el Admin publica y las apps consumen (RF-10)."""

    __tablename__ = "conocimiento"

    evento_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evento.id", ondelete="CASCADE"), nullable=False
    )
    titulo: Mapped[str] = mapped_column(String(160), nullable=False)
    texto: Mapped[str] = mapped_column(String(4000), nullable=False)
    obligatorio: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
