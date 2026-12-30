"""Perfiles y acciones de los agentes de IA, y auditoría (docs/04, docs/08). Fase B5."""
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class Auditoria(BaseModel):
    """Auditoría inmutable. Nada comercial se borra físicamente (docs/04)."""

    __tablename__ = "auditoria"
    __table_args__ = (
        Index("ix_auditoria_entidad", "entidad", "entidad_id"),
        Index("ix_auditoria_actor_fecha", "actor_id", "creado_en"),
    )

    evento_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("evento.id", ondelete="SET NULL"), nullable=True
    )
    actor_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), nullable=True
    )
    actor_nombre: Mapped[str | None] = mapped_column(String(180))
    accion: Mapped[str] = mapped_column(String(80), nullable=False)
    entidad: Mapped[str] = mapped_column(String(80), nullable=False)
    entidad_id: Mapped[str | None] = mapped_column(String(60))
    antes: Mapped[str | None] = mapped_column(String(8000))
    despues: Mapped[str | None] = mapped_column(String(8000))
    motivo: Mapped[str | None] = mapped_column(String(400))


class PerfilIA(BaseModel):
    """Reglas, conocimientos y estrategia propios del ejecutivo, privados para él (RF-33)."""

    __tablename__ = "perfil_ia"
    __table_args__ = (Index("ix_perfil_ia_ejecutivo_tipo", "ejecutivo_id", "tipo"),)

    ejecutivo_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("usuario.id", ondelete="CASCADE"), nullable=False
    )
    tipo: Mapped[str] = mapped_column(String(30), nullable=False)
    contenido: Mapped[str] = mapped_column(String(20000), nullable=False, default="{}")
    estado: Mapped[str] = mapped_column(String(30), nullable=False, default="activo")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class AccionAgente(BaseModel):
    """Toda acción de un agente es idempotente y queda auditada (RNF-11)."""

    __tablename__ = "accion_agente"
    __table_args__ = (
        UniqueConstraint("clave_idempotencia", name="uq_accion_agente_idempotencia"),
    )

    ejecutivo_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="CASCADE"), nullable=True
    )
    tipo: Mapped[str] = mapped_column(String(40), nullable=False)
    codigo_referencia: Mapped[str | None] = mapped_column(String(40))
    motivo: Mapped[str | None] = mapped_column(String(400))
    contenido: Mapped[str] = mapped_column(String(20000), nullable=False, default="{}")
    estado: Mapped[str] = mapped_column(String(20), nullable=False, default="propuesta")
    clave_idempotencia: Mapped[str] = mapped_column(String(160), nullable=False)
    ejecutada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resultado: Mapped[str | None] = mapped_column(String(2000))


class PropuestaAdmin(BaseModel):
    __tablename__ = "propuesta_admin"
    __table_args__ = (
        UniqueConstraint("clave_idempotencia", name="uq_propuesta_admin_idempotencia"),
    )

    area: Mapped[str] = mapped_column(String(40), nullable=False)
    motivo: Mapped[str | None] = mapped_column(String(400))
    datos_usados: Mapped[str | None] = mapped_column(String(4000))
    contenido: Mapped[str] = mapped_column(String(20000), nullable=False, default="{}")
    estado: Mapped[str] = mapped_column(String(20), nullable=False, default="propuesta")
    clave_idempotencia: Mapped[str] = mapped_column(String(160), nullable=False)
    resuelta_por: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), nullable=True
    )
    resuelta_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resultado: Mapped[str | None] = mapped_column(String(2000))


class EjecucionAgente(BaseModel):
    __tablename__ = "ejecucion_agente"

    disparador: Mapped[str] = mapped_column(String(20), nullable=False)
    proveedor: Mapped[str | None] = mapped_column(String(40))
    modelo: Mapped[str | None] = mapped_column(String(80))
    resultado: Mapped[str | None] = mapped_column(String(2000))
    error: Mapped[str | None] = mapped_column(String(400))
    duracion_ms: Mapped[int | None] = mapped_column(Integer)


class ProveedorIAAdmin(BaseModel):
    """Claves de EMC cifradas en el servidor; no llegan al navegador (RNF-04, RF-40)."""

    __tablename__ = "proveedor_ia_admin"

    proveedor: Mapped[str] = mapped_column(String(40), nullable=False)
    clave_cifrada: Mapped[str] = mapped_column(String(800), nullable=False)
    modelo: Mapped[str | None] = mapped_column(String(80))
    prioridad: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    enfriado_hasta: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
