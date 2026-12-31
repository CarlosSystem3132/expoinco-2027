"""Base declarativa y columnas comunes de todas las tablas (docs/04)."""

import enum
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Enum, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


def columna_enum(clase: type[enum.Enum], **kwargs: Any) -> Mapped[Any]:
    """Columna enum que guarda en la base los valores de docs/04, no los nombres.

    Sin values_callable, SQLAlchemy crearía los tipos de PostgreSQL con los nombres en
    mayúsculas ('DISPONIBLE'), en contradicción con docs/04 y con los valores estables que
    viajan por la API ('disponible').
    """
    return mapped_column(
        Enum(
            clase,
            name=clase.__name__.lower(),
            values_callable=lambda c: [miembro.value for miembro in c],
            validate_strings=True,
        ),
        nullable=False,
        **kwargs,
    )


class BaseModel(Base):
    """Todas las tablas: id UUID, creado_en, actualizado_en (docs/04)."""

    __abstract__ = True

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
