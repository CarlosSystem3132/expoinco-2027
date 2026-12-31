"""Importación y exportación CSV de empresas (RF-02, RF-19, docs/03 «Importar»).

Cuatro pasos en el panel: modelo y carga `.csv` de máximo 5 MB, reparto (por menor cartera,
a un ejecutivo o sin asignar), vista previa con válidas, errores y duplicadas, y
confirmación con resumen. Crear o importar empresas no envía ningún correo.
"""

import csv
import io
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import APIError, error_prohibido
from app.models.empresas import Contacto, Empresa
from app.models.enums import EstadoEmpresa, EstadoUsuario, Origen, Rol
from app.models.evento import Evento, Rubro
from app.models.usuarios import Usuario
from app.modules.assignment import service as asignacion
from app.modules.audit import service as auditoria
from app.modules.companies import repository
from app.modules.companies.schemas import FilaInvalida, RespuestaImportacion
from app.modules.duplicates import service as duplicados

MAX_BYTES = 5 * 1024 * 1024

COLUMNAS_MODELO = [
    "empresa",
    "rubro",
    "nombre del contacto",
    "cargo",
    "correo",
    "whatsapp",
    "telefono",
    "ciudad",
    "pais",
]

#: Cabeceras admitidas (normalizadas sin acentos y en minúsculas) -> campo.
_ALIAS = {
    "empresa": "razon_social",
    "razon social": "razon_social",
    "razon_social": "razon_social",
    "rubro": "rubro",
    "nombre del contacto": "contacto_nombre",
    "contacto": "contacto_nombre",
    "nombre_contacto": "contacto_nombre",
    "cargo": "contacto_cargo",
    "correo": "correo",
    "email": "correo",
    "whatsapp": "whatsapp",
    "telefono": "telefono",
    "ciudad": "ciudad",
    "pais": "pais",
    "país": "pais",
}


def _normalizar_cabecera(texto: str) -> str:
    limpio = texto.strip().lstrip("\ufeff").lower()
    reemplazos = {"á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u"}
    for con, sin in reemplazos.items():
        limpio = limpio.replace(con, sin)
    return _ALIAS.get(limpio, _ALIAS.get(texto.strip().lower(), ""))


def modelo_csv() -> str:
    """Plantilla descargable con las columnas oficiales y una fila de ejemplo borrable."""
    salida = io.StringIO()
    escritor = csv.writer(salida)
    escritor.writerow(COLUMNAS_MODELO)
    escritor.writerow(
        [
            "Empresa Ejemplo S.R.L.",
            "Constructoras",
            "Juan Pérez",
            "Gerente",
            "contacto@empresa-ejemplo.com",
            "+59170000000",
            "",
            "El Alto",
            "Bolivia",
        ]
    )
    return salida.getvalue()


async def _rubros_por_nombre(db: AsyncSession) -> dict[str, uuid.UUID]:
    rubros = (await db.scalars(select(Rubro))).all()
    return {r.nombre.strip().lower(): r.id for r in rubros}


async def importar_csv(
    db: AsyncSession, *, datos, evento: Evento, actor: Usuario
) -> RespuestaImportacion:
    """Vista previa (confirmar=False) o importación real (confirmar=True). Idempotente por
    duplicados: repetir la carga no duplica empresas (RF-50)."""
    contenido = datos.contenido
    if len(contenido.encode("utf-8")) > MAX_BYTES:
        raise APIError("csv_demasiado_grande", "El archivo supera el máximo de 5 MB.", 422)

    # El ejecutivo importa a su propia cartera, sin aprobación (docs/05 §5).
    es_admin = actor.rol == Rol.ADMIN
    modo = datos.modo_asignacion if es_admin else "fija"
    ejecutivo_fijo: uuid.UUID | None = None
    if not es_admin:
        ejecutivo_fijo = actor.id
    elif modo == "fija":
        if datos.ejecutivo_id is None:
            raise APIError("ejecutivo_requerido", "El modo «fija» exige indicar el ejecutivo.", 422)
        elegido = await db.get(Usuario, datos.ejecutivo_id)
        if (
            elegido is None
            or elegido.rol != Rol.EJECUTIVO
            or elegido.estado != EstadoUsuario.ACTIVO
        ):
            raise APIError("no_encontrado", "Ejecutivo activo no encontrado.", 404)
        ejecutivo_fijo = elegido.id

    lector = csv.reader(io.StringIO(contenido.strip()))
    filas = [f for f in lector if any(c.strip() for c in f)]
    if not filas:
        raise APIError("csv_vacio", "El archivo no tiene filas de datos.", 422)

    cabeceras = [_normalizar_cabecera(c) for c in filas[0]]
    if "razon_social" not in cabeceras or "pais" not in cabeceras:
        raise APIError(
            "csv_cabeceras",
            "El archivo debe tener al menos las columnas «empresa» y «pais». "
            "Descargue el modelo CSV.",
            422,
        )

    rubros = await _rubros_por_nombre(db)
    validas = 0
    duplicadas = 0
    creadas = 0
    errores: list[FilaInvalida] = []
    vistas_en_archivo: set[str] = set()

    for numero, fila in enumerate(filas[1:], start=2):
        registro = {
            campo: (fila[i].strip() if i < len(fila) else "")
            for i, campo in enumerate(cabeceras)
            if campo
        }
        razon_social = registro.get("razon_social", "")
        pais = registro.get("pais", "")
        correo = registro.get("correo", "") or None
        whatsapp_crudo = registro.get("whatsapp", "") or None
        telefono = registro.get("telefono", "") or None

        if not razon_social or not pais:
            errores.append(
                FilaInvalida(linea=numero, motivo="Faltan «empresa» o «pais».", datos=registro)
            )
            continue
        if not correo and not whatsapp_crudo and not telefono:
            errores.append(
                FilaInvalida(
                    linea=numero,
                    motivo="Hace falta al menos un correo, un WhatsApp o un teléfono.",
                    datos=registro,
                )
            )
            continue
        try:
            whatsapp = duplicados.normalizar_whatsapp_o_error(whatsapp_crudo)
        except APIError:
            errores.append(FilaInvalida(linea=numero, motivo="WhatsApp no válido.", datos=registro))
            continue
        correo_norm = duplicados.normalizar_correo(correo)

        rubro_id = None
        if registro.get("rubro"):
            rubro_id = rubros.get(registro["rubro"].strip().lower())
            if rubro_id is None:
                errores.append(
                    FilaInvalida(
                        linea=numero,
                        motivo=f"El rubro «{registro['rubro']}» no existe en el catálogo.",
                        datos=registro,
                    )
                )
                continue

        # Duplicado dentro del propio archivo.
        clave_archivo = correo_norm or whatsapp or f"tel:{telefono}"
        if clave_archivo in vistas_en_archivo:
            duplicadas += 1
            continue

        # Duplicado contra la base: si coincide correo O WhatsApp, no se guarda (RF-50).
        if await duplicados.es_duplicado(db, evento_id=evento.id, correo=correo, whatsapp=whatsapp):
            duplicadas += 1
            continue

        vistas_en_archivo.add(clave_archivo)
        validas += 1

        if not datos.confirmar:
            continue

        if modo == "equitativa":
            elegido = await asignacion.elegir_ejecutivo(db, evento_id=evento.id)
            propietario_id = elegido.id if elegido else None
        elif modo == "fija":
            propietario_id = ejecutivo_fijo
        else:  # sin_asignar, solo Admin
            propietario_id = None

        empresa = Empresa(
            evento_id=evento.id,
            razon_social=razon_social,
            rubro_id=rubro_id,
            correo=correo,
            whatsapp=whatsapp,
            correo_normalizado=correo_norm,
            whatsapp_normalizado=whatsapp,
            telefono=telefono,
            ciudad=registro.get("ciudad") or None,
            pais=pais,
            propietario_id=propietario_id,
            origen=Origen.LOCAL,
            estado=EstadoEmpresa.ACTIVA,
        )
        await repository.crear(db, empresa)
        await db.flush()  # para que el reparto equitativo cuente esta carga nueva
        if registro.get("contacto_nombre"):
            await repository.crear_contacto(
                db,
                Contacto(
                    empresa_id=empresa.id,
                    nombre=registro["contacto_nombre"],
                    cargo=registro.get("contacto_cargo") or None,
                    correo=correo,
                    whatsapp=whatsapp,
                    principal=True,
                ),
            )
        creadas += 1

    if datos.confirmar:
        auditoria.anotar(
            db,
            actor=actor,
            accion="importar_empresas_csv",
            entidad="empresa",
            despues={"creadas": creadas, "duplicadas": duplicadas, "errores": len(errores)},
            evento_id=evento.id,
        )
        await db.commit()

    return RespuestaImportacion(
        validas=validas,
        duplicadas=duplicadas,
        errores=errores,
        creadas=creadas,
        modo_asignacion=modo,
        confirmada=datos.confirmar,
    )


async def exportar_csv(db: AsyncSession, *, evento_id: uuid.UUID, usuario: Usuario) -> str:
    """Exportación de la cartera: el Admin, todas; el ejecutivo, la suya (RF-02, RF-23)."""
    propietario_id = None if usuario.rol == Rol.ADMIN else usuario.id
    empresas = await repository.listar(
        db, evento_id=evento_id, propietario_id=propietario_id, limite=500
    )
    salida = io.StringIO()
    escritor = csv.writer(salida)
    escritor.writerow(
        ["empresa", "nit", "correo", "whatsapp", "telefono", "pais", "ciudad", "estado", "origen"]
    )
    for e in empresas:
        escritor.writerow(
            [
                e.razon_social,
                e.nit or "",
                e.correo or "",
                e.whatsapp or "",
                e.telefono or "",
                e.pais,
                e.ciudad or "",
                e.estado.value,
                e.origen.value,
            ]
        )
    return salida.getvalue()


def exigir_puede_importar(usuario: Usuario) -> None:
    """Ejecutivo y Admin importan sin aprobación; no hay más actores (docs/05 §5)."""
    if usuario.rol not in (Rol.ADMIN, Rol.EJECUTIVO):
        raise error_prohibido("No tiene permiso para importar empresas.")
