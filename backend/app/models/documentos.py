"""Archivos, plantillas, documentos, envíos, chat y conversaciones (docs/04). Fases B3 y B4."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel, columna_enum
from app.models.enums import EstadoEnvio, EstadoPlantilla, TipoEnlace, TipoPlantilla


class Archivo(BaseModel):
    """Archivos privados en R2: PDF, JPG o PNG, máximo 5 MB (RNF-10)."""

    __tablename__ = "archivo"

    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    mime: Mapped[str] = mapped_column(String(80), nullable=False)
    tamano: Mapped[int] = mapped_column(Integer, nullable=False)
    ruta_privada: Mapped[str] = mapped_column(String(400), nullable=False)


class Plantilla(BaseModel):
    __tablename__ = "plantilla"

    evento_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evento.id", ondelete="CASCADE"), nullable=False
    )
    tipo: Mapped[TipoPlantilla] = columna_enum(TipoPlantilla)
    nombre: Mapped[str] = mapped_column(String(160), nullable=False)
    layout: Mapped[str] = mapped_column(String(120), nullable=False, default="membrete")
    predeterminada: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    versiones: Mapped[list["PlantillaVersion"]] = relationship(
        back_populates="plantilla", cascade="all, delete-orphan"
    )


class PlantillaVersion(BaseModel):
    __tablename__ = "plantilla_version"
    __table_args__ = (
        UniqueConstraint("plantilla_id", "numero", name="uq_plantilla_version_numero"),
    )

    plantilla_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("plantilla.id", ondelete="CASCADE"), nullable=False
    )
    numero: Mapped[int] = mapped_column(Integer, nullable=False)
    asunto: Mapped[str | None] = mapped_column(String(250))
    bloques: Mapped[str] = mapped_column(String(20000), nullable=False, default="[]")
    bloqueos: Mapped[str] = mapped_column(String(4000), nullable=False, default="[]")
    estado: Mapped[EstadoPlantilla] = columna_enum(
        EstadoPlantilla, default=EstadoPlantilla.BORRADOR
    )
    propietario_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), nullable=True
    )

    plantilla: Mapped["Plantilla"] = relationship(back_populates="versiones")


class Documento(BaseModel):
    """El archivo emitido es inmutable aunque cambie la plantilla (docs/04, docs/09)."""

    __tablename__ = "documento"

    evento_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evento.id", ondelete="CASCADE"), nullable=False
    )
    empresa_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("empresa.id", ondelete="RESTRICT"), nullable=False
    )
    operacion_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("operacion.id", ondelete="SET NULL"), nullable=True
    )
    plantilla_version_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("plantilla_version.id", ondelete="SET NULL"), nullable=True
    )
    archivo_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("archivo.id", ondelete="SET NULL"), nullable=True
    )
    datos: Mapped[str | None] = mapped_column(String(20000))
    generado_por: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), nullable=True
    )


class Envio(BaseModel):
    __tablename__ = "envio"
    __table_args__ = (Index("ix_envio_estado_programado", "estado", "programado"),)

    evento_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evento.id", ondelete="CASCADE"), nullable=False
    )
    empresa_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("empresa.id", ondelete="SET NULL"), nullable=True
    )
    tipo: Mapped[str] = mapped_column(String(40), nullable=False)
    destinatario: Mapped[str] = mapped_column(String(180), nullable=False)
    documento_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("documento.id", ondelete="SET NULL"), nullable=True
    )
    estado: Mapped[EstadoEnvio] = columna_enum(EstadoEnvio, default=EstadoEnvio.EN_COLA)
    intentos: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error: Mapped[str | None] = mapped_column(String(400))
    programado: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Exclusion(BaseModel):
    """Correos, dominios o teléfonos que no reciben nada (RF-07)."""

    __tablename__ = "exclusion"
    __table_args__ = (UniqueConstraint("tipo", "valor", name="uq_exclusion_tipo_valor"),)

    tipo: Mapped[str] = mapped_column(String(20), nullable=False)
    valor: Mapped[str] = mapped_column(String(180), nullable=False)
    motivo: Mapped[str | None] = mapped_column(String(300))


class EnlacePublico(BaseModel):
    """Enlaces temporales de QR, contrato modelo, propuesta y constancia (RF-56)."""

    __tablename__ = "enlace_publico"
    __table_args__ = (UniqueConstraint("token", name="uq_enlace_token"),)

    evento_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evento.id", ondelete="CASCADE"), nullable=False
    )
    token: Mapped[str] = mapped_column(String(120), nullable=False)
    tipo: Mapped[TipoEnlace] = columna_enum(TipoEnlace)
    recurso: Mapped[str] = mapped_column(String(400), nullable=False)
    vence_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ChatWeb(BaseModel):
    __tablename__ = "chat_web"

    evento_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evento.id", ondelete="CASCADE"), nullable=False
    )
    ip_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    empresa_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("empresa.id", ondelete="SET NULL"), nullable=True
    )
    intencion: Mapped[str | None] = mapped_column(String(80))
    derivada: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    mensajes: Mapped[list["ChatMensaje"]] = relationship(
        back_populates="chat", cascade="all, delete-orphan"
    )


class ChatMensaje(BaseModel):
    __tablename__ = "chat_mensaje"

    chat_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("chat_web.id", ondelete="CASCADE"), nullable=False
    )
    autor: Mapped[str] = mapped_column(String(20), nullable=False)
    texto: Mapped[str] = mapped_column(String(2000), nullable=False)

    chat: Mapped["ChatWeb"] = relationship(back_populates="mensajes")


class ConversacionWa(BaseModel):
    """Conversaciones de empresas registradas. El Admin las consulta con auditoría (docs/08)."""

    __tablename__ = "conversacion_wa"
    __table_args__ = (Index("ix_conversacion_wa_empresa_fecha", "empresa_id", "fecha"),)

    evento_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evento.id", ondelete="CASCADE"), nullable=False
    )
    empresa_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("empresa.id", ondelete="SET NULL"), nullable=True
    )
    ejecutivo_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), nullable=True
    )
    direccion: Mapped[str] = mapped_column(String(10), nullable=False)
    texto: Mapped[str] = mapped_column(String(4000), nullable=False)
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    respondido_por: Mapped[str] = mapped_column(String(20), nullable=False)
