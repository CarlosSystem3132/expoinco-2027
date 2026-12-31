"""Cartera de empresas, contactos y seguimiento (docs/04). El desarrollo es de la fase B2."""

import uuid

from sqlalchemy import Boolean, ForeignKey, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel, columna_enum
from app.models.enums import EstadoEmpresa, Origen, TipoSeguimiento


class Empresa(BaseModel):
    """Duplicado = coincide correo O WhatsApp (docs/07, RF-50)."""

    __tablename__ = "empresa"
    __table_args__ = (
        # Índices únicos parciales normalizados: correo en minúsculas y WhatsApp en E.164.
        Index(
            "uq_empresa_correo",
            "correo_normalizado",
            unique=True,
            postgresql_where=text("correo_normalizado IS NOT NULL"),
            sqlite_where=text("correo_normalizado IS NOT NULL"),
        ),
        Index(
            "uq_empresa_whatsapp",
            "whatsapp_normalizado",
            unique=True,
            postgresql_where=text("whatsapp_normalizado IS NOT NULL"),
            sqlite_where=text("whatsapp_normalizado IS NOT NULL"),
        ),
        Index("ix_empresa_propietario_estado", "propietario_id", "estado"),
    )

    evento_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evento.id", ondelete="RESTRICT"), nullable=False
    )
    razon_social: Mapped[str] = mapped_column(String(200), nullable=False)
    nit: Mapped[str | None] = mapped_column(String(30))
    rubro_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("rubro.id", ondelete="SET NULL"), nullable=True
    )
    correo: Mapped[str | None] = mapped_column(String(180))
    whatsapp: Mapped[str | None] = mapped_column(String(20))
    # Normalizados por el servicio; nunca se escriben a mano.
    correo_normalizado: Mapped[str | None] = mapped_column(String(180))
    whatsapp_normalizado: Mapped[str | None] = mapped_column(String(20))
    telefono: Mapped[str | None] = mapped_column(String(30))
    pais: Mapped[str] = mapped_column(String(80), nullable=False)
    departamento: Mapped[str | None] = mapped_column(String(80))
    ciudad: Mapped[str | None] = mapped_column(String(120))
    propietario_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), nullable=True
    )
    origen: Mapped[Origen] = columna_enum(Origen)
    estado: Mapped[EstadoEmpresa] = columna_enum(EstadoEmpresa, default=EstadoEmpresa.ACTIVA)
    motivo_descarte: Mapped[str | None] = mapped_column(String(400))

    contactos: Mapped[list["Contacto"]] = relationship(
        back_populates="empresa", cascade="all, delete-orphan"
    )


class Contacto(BaseModel):
    __tablename__ = "contacto"

    empresa_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("empresa.id", ondelete="CASCADE"), nullable=False
    )
    nombre: Mapped[str] = mapped_column(String(160), nullable=False)
    cargo: Mapped[str | None] = mapped_column(String(120))
    correo: Mapped[str | None] = mapped_column(String(180))
    whatsapp: Mapped[str | None] = mapped_column(String(20))
    principal: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    empresa: Mapped["Empresa"] = relationship(back_populates="contactos")


class Seguimiento(BaseModel):
    """Los documentos y contactos son seguimiento, no estados (docs/07)."""

    __tablename__ = "seguimiento"
    __table_args__ = (Index("ix_seguimiento_empresa_fecha", "empresa_id", "fecha"),)

    evento_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evento.id", ondelete="CASCADE"), nullable=False
    )
    empresa_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("empresa.id", ondelete="CASCADE"), nullable=False
    )
    tipo: Mapped[TipoSeguimiento] = columna_enum(TipoSeguimiento)
    resultado: Mapped[str | None] = mapped_column(String(300))
    actor_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), nullable=True
    )
    fecha: Mapped[str] = mapped_column(String(40), nullable=False)
    oculto: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
