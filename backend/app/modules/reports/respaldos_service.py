"""Respaldos en Excel y restauración (RF-23, docs/03 «Respaldos», docs/11 §2.11).

El respaldo genera un Excel con las hojas empresas, seguimiento, ventas y ejecutivos. Se
guarda como archivo privado. La tarea diaria crea uno y conserva 14 días (retención).

La restauración es conservadora e idempotente: reincorpora SOLO las empresas que falten
(por correo o WhatsApp normalizados) y nunca pisa datos existentes ni toca ventas. El
procedimiento completo queda probado en las pruebas de B5.
"""

import io
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.almacenamiento import guardar_archivo, leer_archivo
from app.core.errors import APIError, error_no_encontrado, error_prohibido
from app.core.telefonos import normalizar_whatsapp
from app.models.documentos import Archivo
from app.models.empresas import Empresa, Seguimiento
from app.models.enums import EstadoEmpresa, Origen, Rol
from app.models.evento import Evento
from app.models.operaciones import Operacion
from app.models.usuarios import Usuario
from app.modules.audit import service as auditoria

#: Retención de los respaldos automáticos (docs/11 §2.11).
RETENCION_DIAS = 14
CLAVE_CONFIG_RESPALDOS = "respaldos"


async def generar_respaldo(db: AsyncSession, *, actor: Usuario | None, evento: Evento) -> dict:
    """Genera el Excel de respaldo y lo guarda como archivo privado (RF-23)."""
    import openpyxl

    libro = openpyxl.Workbook()
    hojas = {
        "empresas": [
            "razon_social",
            "nit",
            "correo",
            "whatsapp",
            "telefono",
            "pais",
            "ciudad",
            "estado",
            "origen",
            "propietario",
            "creado_en",
        ],
        "seguimiento": ["empresa", "tipo", "resultado", "fecha", "oculto"],
        "ventas": [
            "codigo",
            "empresa",
            "fase",
            "origen",
            "subtotal",
            "descuento_pct",
            "total",
            "forma_pago",
            "fecha",
        ],
        "ejecutivos": ["correo", "nombre", "whatsapp", "estado", "meta_ventas", "meta_monto"],
    }
    empresas = (await db.scalars(select(Empresa).where(Empresa.evento_id == evento.id))).all()
    usuarios = {u.id: u for u in (await db.scalars(select(Usuario))).all()}

    fila_empresas = [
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
            usuarios[e.propietario_id].correo if e.propietario_id in usuarios else "",
            e.creado_en.isoformat(),
        ]
        for e in empresas
    ]
    fila_seguimiento = []
    for s in (await db.scalars(select(Seguimiento))).all():
        empresa = next((e for e in empresas if e.id == s.empresa_id), None)
        fila_seguimiento.append(
            [
                empresa.razon_social if empresa else "",
                s.tipo.value,
                s.resultado or "",
                s.fecha,
                s.oculto,
            ]
        )
    fila_ventas = []
    for o in (await db.scalars(select(Operacion).where(Operacion.evento_id == evento.id))).all():
        empresa = next((e for e in empresas if e.id == o.empresa_id), None)
        fila_ventas.append(
            [
                o.codigo,
                empresa.razon_social if empresa else "",
                o.fase.value,
                o.origen.value,
                str(o.subtotal),
                str(o.descuento_pct),
                str(o.total),
                o.forma_pago or "",
                o.creado_en.isoformat(),
            ]
        )
    fila_ejecutivos = [
        [
            u.correo,
            u.nombre or "",
            u.whatsapp or "",
            u.estado.value,
            u.meta_ventas or "",
            str(u.meta_monto) if u.meta_monto is not None else "",
        ]
        for u in usuarios.values()
        if u.rol == Rol.EJECUTIVO
    ]

    contenido: dict[str, list[list]] = {
        "empresas": fila_empresas,
        "seguimiento": fila_seguimiento,
        "ventas": fila_ventas,
        "ejecutivos": fila_ejecutivos,
    }
    primera = True
    for nombre, encabezados in hojas.items():
        hoja = libro.active if primera else libro.create_sheet()
        primera = False
        hoja.title = nombre
        hoja.append(encabezados)
        for fila in contenido[nombre]:
            hoja.append(fila)

    buffer = io.BytesIO()
    libro.save(buffer)
    datos = buffer.getvalue()
    sello = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    archivo = await guardar_archivo(
        db,
        nombre=f"respaldo-expoinco-{sello}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        contenido=datos,
        permitir_xlsx=True,  # lo genera el sistema; RNF-10 aplica a subidas de usuarios
    )

    # Registro del respaldo en la configuración, con retención de 14 días.
    from app.models.evento import Configuracion

    registro = await db.scalar(
        select(Configuracion).where(Configuracion.clave == CLAVE_CONFIG_RESPALDOS)
    )
    lista = (
        registro.valor.get("archivos", []) if registro and isinstance(registro.valor, dict) else []
    )
    lista.append(
        {
            "archivo_id": str(archivo.id),
            "nombre": archivo.nombre,
            "creado_en": datetime.now(UTC).isoformat(),
            "empresas": len(fila_empresas),
            "ventas": len(fila_ventas),
        }
    )
    if registro is None:
        db.add(
            Configuracion(
                clave=CLAVE_CONFIG_RESPALDOS,
                valor={"archivos": lista},
                version=1,
                evento_id=evento.id,
            )
        )
    else:
        registro.valor = {"archivos": lista}
        registro.version += 1
    if actor is not None:
        auditoria.anotar(
            db,
            actor=actor,
            accion="generar_respaldo",
            entidad="archivo",
            entidad_id=archivo.id,
            despues={"empresas": len(fila_empresas), "ventas": len(fila_ventas)},
            evento_id=evento.id,
        )
    await db.commit()
    return {
        "archivo_id": str(archivo.id),
        "nombre": archivo.nombre,
        "tamano": archivo.tamano,
        "hojas": {nombre: len(filas) for nombre, filas in contenido.items()},
    }


async def depurar_respaldos_antiguos(db: AsyncSession, *, evento_id: uuid.UUID) -> dict:
    """Retención de 14 días: los respaldos automáticos más antiguos se retiran (docs/11 §2.11)."""
    from app.models.evento import Configuracion

    registro = await db.scalar(
        select(Configuracion).where(Configuracion.clave == CLAVE_CONFIG_RESPALDOS)
    )
    if registro is None or not isinstance(registro.valor, dict):
        return {"depurados": 0, "conservados": 0}
    limite = datetime.now(UTC) - timedelta(days=RETENCION_DIAS)
    conservados, retirados = [], 0
    for item in registro.valor.get("archivos", []):
        creado = datetime.fromisoformat(item["creado_en"])
        if creado.tzinfo is None:
            creado = creado.replace(tzinfo=UTC)
        if creado < limite:
            archivo = await db.get(Archivo, uuid.UUID(item["archivo_id"]))
            if archivo is not None:
                await db.delete(archivo)
            retirados += 1
        else:
            conservados.append(item)
    registro.valor = {"archivos": conservados}
    registro.version += 1
    await db.commit()
    return {"depurados": retirados, "conservados": len(conservados)}


async def listar_respaldos(db: AsyncSession) -> list[dict]:
    from app.models.evento import Configuracion

    registro = await db.scalar(
        select(Configuracion).where(Configuracion.clave == CLAVE_CONFIG_RESPALDOS)
    )
    if registro is None or not isinstance(registro.valor, dict):
        return []
    return list(registro.valor.get("archivos", []))


async def restaurar_respaldo(
    db: AsyncSession, *, archivo_id: uuid.UUID, actor: Usuario, evento: Evento
) -> dict:
    """Restauración conservadora y probada: reincorpora solo empresas que falten (RF-23).

    Nunca pisa datos existentes ni toca ventas: las empresas cuyo correo o WhatsApp ya
    existen se omiten; el resto se inserta con origen local y estado activa.
    """
    if actor.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin restaura respaldos.")
    archivo = await db.get(Archivo, archivo_id)
    if archivo is None:
        raise error_no_encontrado("Respaldo")

    import openpyxl

    contenido = await leer_archivo(archivo)
    try:
        libro = openpyxl.load_workbook(io.BytesIO(contenido), read_only=True)
    except Exception as error:
        raise APIError(
            "respaldo_invalido", "El archivo no es un respaldo Excel válido.", 422
        ) from error
    if "empresas" not in libro.sheetnames:
        raise APIError("respaldo_invalido", "El archivo no tiene la hoja «empresas».", 422)
    hoja = libro["empresas"]
    filas = list(hoja.iter_rows(values_only=True))
    if not filas or list(filas[0])[:4] != ["razon_social", "nit", "correo", "whatsapp"]:
        raise APIError("respaldo_invalido", "La hoja «empresas» no tiene el formato esperado.", 422)

    from app.modules.duplicates.service import normalizar_correo

    creadas, omitidas, invalidas = 0, 0, []
    for numero, fila in enumerate(filas[1:], start=2):
        razon_social, nit, correo, whatsapp = (list(fila) + [None] * 4)[:4]
        pais = fila[5] if len(fila) > 5 and fila[5] else "Bolivia"
        if not razon_social:
            invalidas.append({"fila": numero, "motivo": "sin razón social"})
            continue
        correo_norm = normalizar_correo(str(correo)) if correo else None
        whatsapp_norm = None
        if whatsapp:
            try:
                whatsapp_norm = normalizar_whatsapp(str(whatsapp))
            except Exception:
                invalidas.append({"fila": numero, "motivo": "WhatsApp no válido"})
                continue
        # Duplicado = coincide correo O WhatsApp (docs/07): si existe, se omite.
        from app.modules.duplicates.service import es_duplicado

        if await es_duplicado(db, evento_id=evento.id, correo=correo_norm, whatsapp=whatsapp_norm):
            omitidas += 1
            continue
        db.add(
            Empresa(
                evento_id=evento.id,
                razon_social=str(razon_social),
                nit=str(nit) if nit else None,
                correo=str(correo) if correo else None,
                correo_normalizado=correo_norm,
                whatsapp=whatsapp_norm,
                whatsapp_normalizado=whatsapp_norm,
                pais=str(pais),
                origen=Origen.LOCAL,
                estado=EstadoEmpresa.ACTIVA,
            )
        )
        creadas += 1
    auditoria.anotar(
        db,
        actor=actor,
        accion="restaurar_respaldo",
        entidad="archivo",
        entidad_id=archivo_id,
        despues={
            "empresas_creadas": creadas,
            "omitidas_por_duplicado": omitidas,
            "invalidas": len(invalidas),
        },
        evento_id=evento.id,
    )
    await db.commit()
    return {
        "empresas_creadas": creadas,
        "omitidas_por_duplicado": omitidas,
        "invalidas": invalidas,
        "nota": "Restauración conservadora: no se pisó ningún dato existente ni se tocaron ventas.",
    }
