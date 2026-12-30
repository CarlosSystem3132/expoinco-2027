"""Usuarios y sesiones revocables (docs/04, RF-08, RF-18, RNF-03)."""
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel, pk_uuid
from app.models.enums import EstadoUsuario, Rol


class Usuario(BaseModel):
    __tablename__ = "usuario"
    __table_args__ = (UniqueConstraint("correo", name="uq_usuario_correo"),)

    rol: Mapped[Rol] = mapped_column(nullable=False)
    correo: Mapped[str] = mapped_column(String(180), nullable=False)
    hash: Mapped[str] = mapped_column(String(255), nullable=False)
    whatsapp: Mapped[str] = mapped_column(String(20), nullable=False)
    nombre: Mapped[str | None] = mapped_column(String(120))
    apellido: Mapped[str | None] = mapped_column(String(120))
    ci: Mapped[str | None] = mapped_column(String(30))
    direccion: Mapped[str | None] = mapped_column(String(250))
    experiencia: Mapped[str | None] = mapped_column(String(500))
    meta_monto: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    meta_ventas: Mapped[int | None] = mapped_column()
    estado: Mapped[EstadoUsuario] = mapped_column(
        nullable=False, default=EstadoUsuario.ACTIVO
    )
    debe_cambiar_password: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    ultima_conexion: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    evento_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("evento.id", ondelete="SET NULL"), nullable=True
    )

    sesiones: Mapped[list["Sesion"]] = relationship(back_populates="usuario")


class Sesion(BaseModel):
    """Renovación revocable. Bloquear a un usuario cierra sus sesiones (docs/06)."""

    __tablename__ = "sesion"
    __table_args__ = (Index("ix_sesion_usuario_revocada", "usuario_id", "revocada"),)

    usuario_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("usuario.id", ondelete="CASCADE"), nullable=False
    )
    hash_refresh: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    dispositivo: Mapped[str | None] = mapped_column(String(200))
    expira: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revocada: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    usuario: Mapped["Usuario"] = relationship(back_populates="sesiones")


class Notificacion(BaseModel):
    __tablename__ = "notificacion"
    __table_args__ = (Index("ix_notificacion_usuario_leida", "usuario_id", "leida"),)

    usuario_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("usuario.id", ondelete="CASCADE"), nullable=False
    )
    tipo: Mapped[str] = mapped_column(String(60), nullable=False)
    titulo: Mapped[str] = mapped_column(String(160), nullable=False)
    detalle: Mapped[str | None] = mapped_column(String(500))
    leida: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    recurso: Mapped[str | None] = mapped_column(String(120))
