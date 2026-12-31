"""Esquemas de empresas, contactos y seguimiento (RF-02, RF-19, RF-50)."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.core.telefonos import normalizar_whatsapp
from app.models.enums import EstadoEmpresa, Origen, TipoSeguimiento


class PeticionCrearEmpresa(BaseModel):
    razon_social: str = Field(min_length=1, max_length=200)
    nit: str | None = Field(default=None, max_length=30)
    rubro_id: uuid.UUID | None = None
    correo: EmailStr | None = None
    whatsapp: str | None = Field(default=None, max_length=30)
    telefono: str | None = Field(default=None, max_length=30)
    pais: str = Field(min_length=1, max_length=80)
    departamento: str | None = Field(default=None, max_length=80)
    ciudad: str | None = Field(default=None, max_length=120)
    contacto_nombre: str | None = Field(default=None, max_length=160)
    contacto_cargo: str | None = Field(default=None, max_length=120)
    origen: Origen = Origen.LOCAL
    # Solo el Admin elige ejecutivo o deja sin asignar (docs/07 «Asignación»).
    ejecutivo_id: uuid.UUID | None = None
    sin_asignar: bool = False

    @field_validator("whatsapp")
    @classmethod
    def _whatsapp(cls, v: str | None) -> str | None:
        return normalizar_whatsapp(v) if v and v.strip() else None

    @model_validator(mode="after")
    def _contacto_obligatorio(self):
        # Sin correo ni WhatsApp no se puede detectar duplicados (RF-50): se exige al menos uno.
        if not self.correo and not self.whatsapp and not (self.telefono and self.telefono.strip()):
            raise ValueError("Indique al menos un correo o un WhatsApp de la empresa.")
        return self


class PeticionEditarEmpresa(BaseModel):
    razon_social: str | None = Field(default=None, min_length=1, max_length=200)
    nit: str | None = Field(default=None, max_length=30)
    rubro_id: uuid.UUID | None = None
    correo: EmailStr | None = None
    whatsapp: str | None = Field(default=None, max_length=30)
    telefono: str | None = Field(default=None, max_length=30)
    pais: str | None = Field(default=None, min_length=1, max_length=80)
    departamento: str | None = Field(default=None, max_length=80)
    ciudad: str | None = Field(default=None, max_length=120)
    estado: EstadoEmpresa | None = None  # solo el Admin (docs/03 «Empresas»)

    @field_validator("whatsapp")
    @classmethod
    def _whatsapp(cls, v: str | None) -> str | None:
        return normalizar_whatsapp(v) if v and v.strip() else None


class PeticionDescartarEmpresa(BaseModel):
    motivo: str = Field(min_length=1, max_length=400)


class PeticionReasignarEmpresa(BaseModel):
    # None = dejar sin asignar, facultad del Admin (docs/07).
    ejecutivo_id: uuid.UUID | None = None


class PeticionSeguimiento(BaseModel):
    tipo: TipoSeguimiento
    resultado: str | None = Field(default=None, max_length=300)


class RespuestaContacto(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nombre: str
    cargo: str | None = None
    correo: str | None = None
    whatsapp: str | None = None
    principal: bool


class RespuestaEmpresa(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    razon_social: str
    nit: str | None = None
    rubro_id: uuid.UUID | None = None
    correo: str | None = None
    whatsapp: str | None = None
    telefono: str | None = None
    pais: str
    departamento: str | None = None
    ciudad: str | None = None
    propietario_id: uuid.UUID | None = None
    origen: Origen
    estado: EstadoEmpresa
    motivo_descarte: str | None = None
    creado_en: datetime
    contactos: list[RespuestaContacto] = []
    sin_seguimiento: bool = False  # «Nuevo» = sin seguimiento (docs/07)


class RespuestaSeguimiento(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tipo: TipoSeguimiento
    resultado: str | None = None
    actor_id: uuid.UUID | None = None
    fecha: str
    oculto: bool


class PeticionImportarCsv(BaseModel):
    """Importación en dos pasos: vista previa y confirmación (docs/03 «Importar»)."""

    contenido: str = Field(min_length=1)  # CSV en texto, máximo 5 MB validado en el servicio
    modo_asignacion: str = Field(default="equitativa", pattern="^(equitativa|fija|sin_asignar)$")
    ejecutivo_id: uuid.UUID | None = None  # solo con modo «fija» y solo Admin
    confirmar: bool = False  # False = vista previa, no guarda nada


class FilaInvalida(BaseModel):
    linea: int
    motivo: str
    datos: dict


class RespuestaImportacion(BaseModel):
    validas: int
    duplicadas: int
    errores: list[FilaInvalida]
    creadas: int = 0
    modo_asignacion: str
    confirmada: bool
