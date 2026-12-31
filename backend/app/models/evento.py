"""Evento y configuración general (docs/04)."""

import uuid
from datetime import date
from typing import Any

from sqlalchemy import JSON, Boolean, Date, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class Evento(BaseModel):
    __tablename__ = "evento"

    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    fecha_inicio: Mapped[date] = mapped_column(Date, nullable=False)
    fecha_fin: Mapped[date] = mapped_column(Date, nullable=False)
    lugar: Mapped[str] = mapped_column(String(250), nullable=False)
    meta_ocupacion: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class Configuracion(BaseModel):
    """Parámetros con versión. Los edita el Admin desde el panel (RF-11)."""

    __tablename__ = "configuracion"
    __table_args__ = (UniqueConstraint("clave", name="uq_configuracion_clave"),)

    clave: Mapped[str] = mapped_column(String(120), nullable=False)
    valor: Mapped[Any] = mapped_column(JSON, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    evento_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("evento.id", ondelete="SET NULL"), nullable=True
    )


class Rubro(BaseModel):
    __tablename__ = "rubro"
    __table_args__ = (UniqueConstraint("nombre", name="uq_rubro_nombre"),)

    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    orden: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
