"""Enumeraciones del dominio. Los valores son estables y viajan por la API."""
import enum


class Rol(str, enum.Enum):
    ADMIN = "admin"
    EJECUTIVO = "ejecutivo"


class EstadoUsuario(str, enum.Enum):
    ACTIVO = "activo"
    BLOQUEADO = "bloqueado"
    DESACTIVADO = "desactivado"


class EstadoStand(str, enum.Enum):
    """docs/07 «Estados del stand»."""

    DISPONIBLE = "disponible"
    BLOQUEADO = "bloqueado"
    NEGOCIACION = "negociacion"
    RESERVADO = "reservado"
    VENDIDO = "vendido"


class FaseOperacion(str, enum.Enum):
    """docs/04 «operacion.fase»."""

    BLOQUEO = "bloqueo"
    NEGOCIACION = "negociacion"
    RESERVA = "reserva"
    VENTA = "venta"
    EXPIRADA = "expirada"
    CANCELADA = "cancelada"


class Origen(str, enum.Enum):
    """docs/07 «Origen»: web, whatsapp_web, whatsapp, chat, local."""

    WEB = "web"
    WHATSAPP_WEB = "whatsapp_web"
    WHATSAPP = "whatsapp"
    CHAT = "chat"
    LOCAL = "local"


class EstadoEmpresa(str, enum.Enum):
    ACTIVA = "activa"
    DESCARTADA = "descartada"


class TipoSeguimiento(str, enum.Enum):
    INVITACION = "invitacion"
    CONSTANCIA = "constancia"
    PROPUESTA = "propuesta"
    CONTRATO = "contrato"
    NUTRICION = "nutricion"
    LLAMADA = "llamada"
    REUNION = "reunion"
    WHATSAPP = "whatsapp"


class Conciliacion(str, enum.Enum):
    PENDIENTE = "pendiente"
    CONCILIADO = "conciliado"
    OBSERVADO = "observado"


class TipoPlantilla(str, enum.Enum):
    CONSTANCIA = "constancia"
    INVITACION_CORREO = "invitacion_correo"
    INVITACION = "invitacion"
    PROPUESTA = "propuesta"
    CONTRATO = "contrato"
    NUTRICION = "nutricion"


class EstadoPlantilla(str, enum.Enum):
    BORRADOR = "borrador"
    PUBLICADA = "publicada"
    ARCHIVADA = "archivada"


class TipoEnlace(str, enum.Enum):
    QR = "qr"
    CONTRATO_MODELO = "contrato_modelo"
    PROPUESTA = "propuesta"
    CONSTANCIA = "constancia"


class EstadoEnvio(str, enum.Enum):
    EN_COLA = "en_cola"
    ENVIADO = "enviado"
    FALLIDO = "fallido"
    CANCELADO = "cancelado"
