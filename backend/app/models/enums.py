"""Enumeraciones del dominio. Los valores son estables y viajan por la API."""

import enum


class Rol(enum.StrEnum):
    ADMIN = "admin"
    EJECUTIVO = "ejecutivo"


class EstadoUsuario(enum.StrEnum):
    ACTIVO = "activo"
    BLOQUEADO = "bloqueado"
    DESACTIVADO = "desactivado"


class EstadoStand(enum.StrEnum):
    """docs/07 «Estados del stand»."""

    DISPONIBLE = "disponible"
    BLOQUEADO = "bloqueado"
    NEGOCIACION = "negociacion"
    RESERVADO = "reservado"
    VENDIDO = "vendido"


class FaseOperacion(enum.StrEnum):
    """docs/04 «operacion.fase»."""

    BLOQUEO = "bloqueo"
    NEGOCIACION = "negociacion"
    RESERVA = "reserva"
    VENTA = "venta"
    EXPIRADA = "expirada"
    CANCELADA = "cancelada"


class Origen(enum.StrEnum):
    """docs/07 «Origen»: web, whatsapp_web, whatsapp, chat, local."""

    WEB = "web"
    WHATSAPP_WEB = "whatsapp_web"
    WHATSAPP = "whatsapp"
    CHAT = "chat"
    LOCAL = "local"


class EstadoEmpresa(enum.StrEnum):
    ACTIVA = "activa"
    DESCARTADA = "descartada"


class TipoSeguimiento(enum.StrEnum):
    INVITACION = "invitacion"
    CONSTANCIA = "constancia"
    PROPUESTA = "propuesta"
    CONTRATO = "contrato"
    NUTRICION = "nutricion"
    LLAMADA = "llamada"
    REUNION = "reunion"
    WHATSAPP = "whatsapp"


class Conciliacion(enum.StrEnum):
    PENDIENTE = "pendiente"
    CONCILIADO = "conciliado"
    OBSERVADO = "observado"


class TipoPlantilla(enum.StrEnum):
    CONSTANCIA = "constancia"
    INVITACION_CORREO = "invitacion_correo"
    INVITACION = "invitacion"
    PROPUESTA = "propuesta"
    CONTRATO = "contrato"
    NUTRICION = "nutricion"


class EstadoPlantilla(enum.StrEnum):
    BORRADOR = "borrador"
    PUBLICADA = "publicada"
    ARCHIVADA = "archivada"


class TipoEnlace(enum.StrEnum):
    QR = "qr"
    CONTRATO_MODELO = "contrato_modelo"
    PROPUESTA = "propuesta"
    CONSTANCIA = "constancia"


class EstadoEnvio(enum.StrEnum):
    EN_COLA = "en_cola"
    ENVIADO = "enviado"
    FALLIDO = "fallido"
    CANCELADO = "cancelado"
