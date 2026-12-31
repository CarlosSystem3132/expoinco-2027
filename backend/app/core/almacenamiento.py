"""Archivos privados: PDF, JPG o PNG, máximo 5 MB (RNF-10, docs/04 «archivo»).

Con R2 configurado se guardan en Cloudflare R2; en desarrollo y pruebas, en el directorio
local `archivos_privados/` (docs/14 T4). El acceso es siempre por la API, nunca público.
"""

import re
import uuid
from pathlib import Path

from app.core.config import get_settings
from app.core.errors import APIError
from app.models.documentos import Archivo

MAX_BYTES = 5 * 1024 * 1024
#: RNF-10: los archivos SUBIDOS por usuarios son PDF, JPG o PNG. Los respaldos en Excel
#: que genera el propio sistema (docs/03 «Respaldos») se permiten solo internamente.
MIMES_PERMITIDOS = {"application/pdf", "image/jpeg", "image/png"}
MIME_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

_DIRECTORIO_LOCAL = Path(__file__).resolve().parents[2] / "archivos_privados"


def _nombre_seguro(nombre: str) -> str:
    base = re.sub(r"[^A-Za-z0-9._-]", "_", nombre.strip()) or "archivo"
    return base[:120]


def validar_archivo(nombre: str, mime: str, tamano: int, *, permitir_xlsx: bool = False) -> None:
    permitidos = MIMES_PERMITIDOS | ({MIME_XLSX} if permitir_xlsx else set())
    if mime not in permitidos:
        raise APIError(
            "tipo_archivo_no_permitido",
            "Solo se admiten archivos PDF, JPG o PNG.",
            422,
            {"mime_recibido": mime},
        )
    if tamano <= 0:
        raise APIError("archivo_vacio", "El archivo está vacío.", 422)
    if tamano > MAX_BYTES:
        raise APIError(
            "archivo_demasiado_grande",
            "El archivo supera el máximo de 5 MB (RNF-10).",
            422,
            {"maximo_bytes": MAX_BYTES},
        )


async def guardar_archivo(
    db, *, nombre: str, mime: str, contenido: bytes, permitir_xlsx: bool = False
) -> Archivo:
    """Valida, almacena y registra el archivo. Devuelve la fila `archivo`."""
    validar_archivo(nombre, mime, len(contenido), permitir_xlsx=permitir_xlsx)
    nombre_limpio = _nombre_seguro(nombre)
    ruta = f"evento/{uuid.uuid4().hex}/{nombre_limpio}"

    ajuste = get_settings()
    if ajuste.r2_endpoint and ajuste.r2_bucket:
        import boto3

        cliente = boto3.client(
            "s3",
            endpoint_url=ajuste.r2_endpoint,
            aws_access_key_id=ajuste.r2_access_key_id,
            aws_secret_access_key=ajuste.r2_secret_access_key,
        )
        cliente.put_object(Bucket=ajuste.r2_bucket, Key=ruta, Body=contenido, ContentType=mime)
    else:
        destino = _DIRECTORIO_LOCAL / ruta
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(contenido)

    archivo = Archivo(nombre=nombre_limpio, mime=mime, tamano=len(contenido), ruta_privada=ruta)
    db.add(archivo)
    await db.flush()
    return archivo


async def leer_archivo(archivo: Archivo) -> bytes:
    ajuste = get_settings()
    if ajuste.r2_endpoint and ajuste.r2_bucket:
        import boto3

        cliente = boto3.client(
            "s3",
            endpoint_url=ajuste.r2_endpoint,
            aws_access_key_id=ajuste.r2_access_key_id,
            aws_secret_access_key=ajuste.r2_secret_access_key,
        )
        respuesta = cliente.get_object(Bucket=ajuste.r2_bucket, Key=archivo.ruta_privada)
        return respuesta["Body"].read()
    origen = _DIRECTORIO_LOCAL / archivo.ruta_privada
    if not origen.exists():
        raise APIError("archivo_no_encontrado", "El archivo no está disponible.", 404)
    return origen.read_bytes()
