"""Plantillas versionadas y tema de marca (RF-06, RF-22, docs/09).

Reglas:

- Cuerpo en bloques `texto`, `texto_formato` o `clausula`; los bloqueados no se editan.
- Se rechaza sintaxis de plantilla y variables fuera de la lista de docs/09.
- El Admin crea, duplica, archiva, edita por bloques, publica, restaura y predetermina.
- El ejecutivo usa solo versiones publicadas; puede duplicarlas y editar el cuerpo
  permitido de su copia (RF-22).
- `marca.*` tiene los valores por defecto de EXPOINCO y el Admin los edita.
"""

import json
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import error_conflicto, error_no_encontrado, error_prohibido
from app.models.documentos import Plantilla, PlantillaVersion
from app.models.enums import EstadoPlantilla, Rol
from app.models.evento import Configuracion
from app.models.usuarios import Usuario
from app.modules.audit import service as auditoria
from app.modules.templates import repository
from app.modules.templates.variables import aplicar_edicion, validar_bloques

#: Valores por defecto de marca de EXPOINCO (docs/09); el Admin los edita.
MARCA_POR_DEFECTO = {
    "nombre": "EXPOINCO",
    "subtitulo": "Expo Inmobiliaria y Construcción · EMC El Alto 2027",
    "firma_pie": "EXPOINCO Internacional",
    "color_primario": "#F5B301",
    "color_secundario": "#3A3A3A",
    "color_oscuro": "#0D0D0D",
}


def bloques_a_json(bloques) -> str:
    return json.dumps(
        [b.model_dump() if hasattr(b, "model_dump") else b for b in bloques], ensure_ascii=False
    )


def bloques_de_json(texto: str) -> list[dict]:
    try:
        datos = json.loads(texto)
        return datos if isinstance(datos, list) else []
    except json.JSONDecodeError:
        return []


async def crear_plantilla(
    db: AsyncSession, *, datos, actor: Usuario, evento_id: uuid.UUID
) -> Plantilla:
    if actor.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin crea plantillas oficiales.")
    existentes = await repository.listar(db, evento_id=evento_id)
    if any(p.nombre == datos.nombre.strip() for p in existentes):
        raise error_conflicto("plantilla_duplicada", f"Ya existe la plantilla {datos.nombre}.")
    validar_bloques([b.model_dump() for b in datos.bloques])

    plantilla = Plantilla(
        evento_id=evento_id,
        tipo=datos.tipo,
        nombre=datos.nombre.strip(),
        layout=datos.layout,
        predeterminada=False,
    )
    plantilla.versiones.append(
        PlantillaVersion(
            numero=1,
            asunto=datos.asunto,
            bloques=bloques_a_json(datos.bloques),
            bloqueos="[]",
            estado=EstadoPlantilla.BORRADOR,
            propietario_id=None,
        )
    )
    await repository.crear_plantilla(db, plantilla)
    await db.flush()
    auditoria.anotar(
        db,
        actor=actor,
        accion="crear_plantilla",
        entidad="plantilla",
        entidad_id=plantilla.id,
        despues=plantilla,
        evento_id=evento_id,
    )
    await db.commit()
    return plantilla


async def nueva_version(
    db: AsyncSession, *, plantilla_id: uuid.UUID, datos, actor: Usuario
) -> PlantillaVersion:
    """Nueva versión en borrador de una plantilla oficial (Admin)."""
    if actor.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin crea versiones de plantillas oficiales.")
    plantilla = await repository.buscar(db, plantilla_id)
    if plantilla is None:
        raise error_no_encontrado("Plantilla")
    validar_bloques([b.model_dump() for b in datos.bloques])
    numero = max((v.numero for v in plantilla.versiones), default=0) + 1
    version = PlantillaVersion(
        plantilla_id=plantilla.id,
        numero=numero,
        asunto=datos.asunto,
        bloques=bloques_a_json(datos.bloques),
        bloqueos="[]",
        estado=EstadoPlantilla.BORRADOR,
        propietario_id=None,
    )
    await repository.crear_version(db, version)
    auditoria.anotar(
        db,
        actor=actor,
        accion="nueva_version_plantilla",
        entidad="plantilla",
        entidad_id=plantilla.id,
        despues={"numero": numero},
    )
    await db.commit()
    return version


async def editar_cuerpo(
    db: AsyncSession, *, version_id: uuid.UUID, datos, actor: Usuario
) -> PlantillaVersion:
    """Edita el cuerpo permitido; los bloques bloqueados no cambian (docs/09, RF-22)."""
    version = await db.get(PlantillaVersion, version_id)
    if version is None:
        raise error_no_encontrado("Versión de plantilla")
    if (
        version.propietario_id is not None
        and version.propietario_id != actor.id
        and actor.rol != Rol.ADMIN
    ):
        raise error_prohibido("Esta plantilla pertenece a otro ejecutivo.")
    if version.propietario_id is None and actor.rol != Rol.ADMIN:
        raise error_prohibido("El ejecutivo solo edita el cuerpo de sus propias copias.")

    actuales = bloques_de_json(version.bloques)
    nuevos = aplicar_edicion(actuales, [b.model_dump() for b in datos.bloques])
    antes = version.bloques
    version.bloques = json.dumps(nuevos, ensure_ascii=False)
    auditoria.anotar(
        db,
        actor=actor,
        accion="editar_cuerpo_plantilla",
        entidad="plantilla_version",
        entidad_id=version.id,
        antes={"bloques": antes},
        despues={"bloques": version.bloques},
    )
    await db.commit()
    return version


async def publicar_version(
    db: AsyncSession, *, version_id: uuid.UUID, actor: Usuario
) -> PlantillaVersion:
    """Publica una versión y archiva la publicada anterior (Admin)."""
    if actor.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin publica plantillas.")
    version = await db.get(PlantillaVersion, version_id)
    if version is None:
        raise error_no_encontrado("Versión de plantilla")
    plantilla = await repository.buscar(db, version.plantilla_id)
    assert plantilla is not None
    for otra in plantilla.versiones:
        if otra.id != version.id and otra.estado == EstadoPlantilla.PUBLICADA:
            otra.estado = EstadoPlantilla.ARCHIVADA
    version.estado = EstadoPlantilla.PUBLICADA
    auditoria.anotar(
        db,
        actor=actor,
        accion="publicar_plantilla",
        entidad="plantilla_version",
        entidad_id=version.id,
        despues={"numero": version.numero},
    )
    await db.commit()
    return version


async def archivar_plantilla(
    db: AsyncSession, *, plantilla_id: uuid.UUID, actor: Usuario
) -> Plantilla:
    if actor.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin archiva plantillas.")
    plantilla = await repository.buscar(db, plantilla_id)
    if plantilla is None:
        raise error_no_encontrado("Plantilla")
    for version in plantilla.versiones:
        if version.estado == EstadoPlantilla.PUBLICADA:
            version.estado = EstadoPlantilla.ARCHIVADA
    auditoria.anotar(
        db,
        actor=actor,
        accion="archivar_plantilla",
        entidad="plantilla",
        entidad_id=plantilla.id,
    )
    await db.commit()
    return plantilla


async def restaurar_version(
    db: AsyncSession, *, version_id: uuid.UUID, actor: Usuario
) -> PlantillaVersion:
    """Restaura una versión antigua creando una versión nueva en borrador (Admin)."""
    if actor.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin restaura versiones.")
    antigua = await db.get(PlantillaVersion, version_id)
    if antigua is None:
        raise error_no_encontrado("Versión de plantilla")
    plantilla = await repository.buscar(db, antigua.plantilla_id)
    assert plantilla is not None
    numero = max((v.numero for v in plantilla.versiones), default=0) + 1
    restaurada = PlantillaVersion(
        plantilla_id=plantilla.id,
        numero=numero,
        asunto=antigua.asunto,
        bloques=antigua.bloques,
        bloqueos=antigua.bloqueos,
        estado=EstadoPlantilla.BORRADOR,
        propietario_id=None,
    )
    await repository.crear_version(db, restaurada)
    auditoria.anotar(
        db,
        actor=actor,
        accion="restaurar_version_plantilla",
        entidad="plantilla_version",
        entidad_id=restaurada.id,
        motivo=f"restaurada desde la versión {antigua.numero}",
    )
    await db.commit()
    return restaurada


async def predeterminar(db: AsyncSession, *, plantilla_id: uuid.UUID, actor: Usuario) -> Plantilla:
    """Marca la plantilla como predeterminada de su tipo (una por tipo, Admin)."""
    if actor.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin predetermina plantillas.")
    plantilla = await repository.buscar(db, plantilla_id)
    if plantilla is None:
        raise error_no_encontrado("Plantilla")
    mismas = (
        await db.scalars(
            select(Plantilla).where(
                Plantilla.evento_id == plantilla.evento_id, Plantilla.tipo == plantilla.tipo
            )
        )
    ).all()
    for otra in mismas:
        otra.predeterminada = otra.id == plantilla.id
    auditoria.anotar(
        db,
        actor=actor,
        accion="predeterminar_plantilla",
        entidad="plantilla",
        entidad_id=plantilla.id,
    )
    await db.commit()
    return plantilla


async def duplicar_publicada(
    db: AsyncSession,
    *,
    version_id: uuid.UUID,
    nombre: str | None,
    actor: Usuario,
    evento_id: uuid.UUID,
) -> Plantilla:
    """El ejecutivo duplica una plantilla publicada y edita el cuerpo de su copia (RF-22)."""
    version = await db.get(PlantillaVersion, version_id)
    if version is None or version.estado != EstadoPlantilla.PUBLICADA:
        raise error_no_encontrado("Versión publicada")
    original = await repository.buscar(db, version.plantilla_id)
    assert original is not None

    copia = Plantilla(
        evento_id=evento_id,
        tipo=original.tipo,
        nombre=(nombre or f"{original.nombre} (copia)").strip(),
        layout=original.layout,
        predeterminada=False,
    )
    copia.versiones.append(
        PlantillaVersion(
            numero=1,
            asunto=version.asunto,
            bloques=version.bloques,
            bloqueos=version.bloqueos,
            # La copia nace publicada para uso de su propietario: «el ejecutivo usa solo
            # versiones publicadas» (docs/09) y «duplicar plantillas publicadas y editar el
            # cuerpo permitido» (RF-22).
            estado=EstadoPlantilla.PUBLICADA,
            propietario_id=actor.id,
        )
    )
    await repository.crear_plantilla(db, copia)
    await db.flush()
    auditoria.anotar(
        db,
        actor=actor,
        accion="duplicar_plantilla",
        entidad="plantilla",
        entidad_id=copia.id,
        motivo=f"copia de {original.nombre} v{version.numero}",
    )
    await db.commit()
    return copia


# --------------------------------------------------------------------- tema de marca


async def marca_vigente(db: AsyncSession) -> dict:
    registro = await db.scalar(select(Configuracion).where(Configuracion.clave == "marca"))
    valores = dict(MARCA_POR_DEFECTO)
    if registro is not None and isinstance(registro.valor, dict):
        valores.update({k: v for k, v in registro.valor.items() if v})
    return valores


async def guardar_marca(db: AsyncSession, *, datos, actor: Usuario, evento_id: uuid.UUID) -> dict:
    if actor.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin edita el tema de marca.")
    registro = await db.scalar(select(Configuracion).where(Configuracion.clave == "marca"))
    valores = (
        dict(registro.valor)
        if registro and isinstance(registro.valor, dict)
        else dict(MARCA_POR_DEFECTO)
    )
    cambios = datos.model_dump(exclude_unset=True)
    valores.update({k: v for k, v in cambios.items() if v})
    if registro is None:
        db.add(Configuracion(clave="marca", valor=valores, version=1, evento_id=evento_id))
    else:
        registro.valor = valores
        registro.version += 1
    auditoria.anotar(
        db,
        actor=actor,
        accion="guardar_tema_marca",
        entidad="configuracion",
        despues={k: str(v) for k, v in cambios.items()},
        evento_id=evento_id,
    )
    await db.commit()
    return valores
