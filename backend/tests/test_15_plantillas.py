"""Plantillas versionadas y tema de marca (docs/09, RF-06, RF-22)."""

import pytest

from app.core.errors import APIError
from app.models.enums import EstadoPlantilla
from app.modules.templates import schemas, service
from app.modules.templates.variables import validar_contenido


def _bloque(texto, tipo="texto", bloqueado=False):
    return schemas.BloquePlantilla(tipo=tipo, contenido=texto, bloqueado=bloqueado)


async def _crear(db, evento, admin, nombre="Constancia de prueba", bloques=None):
    datos = schemas.PeticionCrearPlantilla(
        nombre=nombre,
        tipo="constancia",
        layout="membrete",
        bloques=bloques or [_bloque("Estimados {{empresa.razon_social}}:")],
        asunto="Constancia · {{evento.anio}}",
    )
    return await service.crear_plantilla(db, datos=datos, actor=admin, evento_id=evento.id)


async def test_variables_fuera_de_la_lista_se_rechazan(db, evento, admin):
    """docs/09: se rechaza toda variable fuera de la lista."""
    with pytest.raises(APIError) as e:
        await _crear(db, evento, admin, bloques=[_bloque("Hola {{empresa.password}}")])
    assert e.value.codigo == "variable_no_permitida"

    with pytest.raises(APIError) as e:
        await _crear(db, evento, admin, nombre="Otra", bloques=[_bloque("{{secreto}}")])
    assert e.value.codigo == "variable_no_permitida"


async def test_filtros_no_permitidos_se_rechazan():
    """Solo se admiten capitalizar, default y replace (docs/09)."""
    validar_contenido("{{ empresa.razon_social | capitalizar }}")
    validar_contenido("{{ contacto.nombre | default('cliente') }}")
    validar_contenido("{{ sitio.url | replace('https://', '') }}")
    with pytest.raises(APIError) as e:
        validar_contenido("{{ empresa.razon_social | upper }}")
    assert e.value.codigo == "filtro_no_permitido"


async def test_sintaxis_de_plantilla_invalida_se_rechaza(db, evento, admin):
    with pytest.raises(APIError) as e:
        validar_contenido("{% if empresa.nit %}x{% endif %}")
    assert e.value.codigo == "sintaxis_plantilla_invalida"
    with pytest.raises(APIError):
        validar_contenido("{% for s in stands %} {{s.codigo}}")  # falta endfor


async def test_los_bucles_de_stands_y_paquetes_se_admiten():
    validar_contenido("{% for s in stands %}{{ s.codigo }} · {{ s.precio }}{% endfor %}")
    validar_contenido("{% for p in paquetes %}{{ p.nombre }} {{ p.precio_fmt }}{% endfor %}")
    with pytest.raises(APIError):
        validar_contenido("{% for x in ejecutivo %}{{ x.nombre }}{% endfor %}")


async def test_clausula_bloqueada_no_se_edita(db, evento, admin):
    plantilla = await _crear(
        db,
        evento,
        admin,
        bloques=[
            _bloque("Texto editable"),
            _bloque("Cláusula legal fija", tipo="clausula", bloqueado=True),
        ],
    )
    version = plantilla.versiones[0]

    # Editar el bloque editable conservando el bloqueado: permitido.
    editada = await service.editar_cuerpo(
        db,
        version_id=version.id,
        datos=schemas.PeticionEditarCuerpo(
            bloques=[
                _bloque("Texto editable nuevo"),
                _bloque("Cláusula legal fija", tipo="clausula", bloqueado=True),
            ]
        ),
        actor=admin,
    )
    assert "nuevo" in editada.bloques

    # Intentar cambiar la cláusula bloqueada: rechazado.
    with pytest.raises(APIError) as e:
        await service.editar_cuerpo(
            db,
            version_id=version.id,
            datos=schemas.PeticionEditarCuerpo(
                bloques=[
                    _bloque("Texto editable nuevo"),
                    _bloque("Cláusula cambiada", tipo="clausula", bloqueado=True),
                ]
            ),
            actor=admin,
        )
    assert e.value.codigo == "clausula_bloqueada"


async def test_publicar_archiva_la_version_anterior_y_restaurar_crea_una_nueva(db, evento, admin):
    plantilla = await _crear(db, evento, admin)
    v1 = plantilla.versiones[0]
    await service.publicar_version(db, version_id=v1.id, actor=admin)
    assert v1.estado == EstadoPlantilla.PUBLICADA

    v2 = await service.nueva_version(
        db,
        plantilla_id=plantilla.id,
        datos=schemas.PeticionNuevaVersion(bloques=[_bloque("Versión dos")]),
        actor=admin,
    )
    await service.publicar_version(db, version_id=v2.id, actor=admin)
    from app.modules.templates import repository

    recargada = await repository.buscar(db, plantilla.id)
    estados = {v.numero: v.estado for v in recargada.versiones}
    assert estados[1] == EstadoPlantilla.ARCHIVADA
    assert estados[2] == EstadoPlantilla.PUBLICADA

    # Restaurar la versión 1 crea una versión 3 en borrador con su contenido.
    restaurada = await service.restaurar_version(db, version_id=v1.id, actor=admin)
    assert restaurada.numero == 3
    assert restaurada.estado == EstadoPlantilla.BORRADOR
    assert restaurada.bloques == v1.bloques


async def test_predeterminar_una_por_tipo(db, evento, admin):
    una = await _crear(db, evento, admin, nombre="Constancia A")
    otra = await _crear(db, evento, admin, nombre="Constancia B")
    await service.predeterminar(db, plantilla_id=una.id, actor=admin)
    await service.predeterminar(db, plantilla_id=otra.id, actor=admin)
    from app.modules.templates import repository

    recargada_una = await repository.buscar(db, una.id)
    recargada_otra = await repository.buscar(db, otra.id)
    assert recargada_una.predeterminada is False
    assert recargada_otra.predeterminada is True


async def test_el_ejecutivo_duplica_publicadas_y_solo_edita_su_copia(
    db, evento, admin, ejecutivo, otro_ejecutivo
):
    plantilla = await _crear(db, evento, admin)
    version = plantilla.versiones[0]
    await service.publicar_version(db, version_id=version.id, actor=admin)

    copia = await service.duplicar_publicada(
        db, version_id=version.id, nombre="Mi constancia", actor=ejecutivo, evento_id=evento.id
    )
    version_copia = copia.versiones[0]
    assert version_copia.estado == EstadoPlantilla.PUBLICADA
    assert version_copia.propietario_id == ejecutivo.id

    # El ejecutivo edita el cuerpo de SU copia.
    editada = await service.editar_cuerpo(
        db,
        version_id=version_copia.id,
        datos=schemas.PeticionEditarCuerpo(bloques=[_bloque("Mi cuerpo")]),
        actor=ejecutivo,
    )
    assert "Mi cuerpo" in editada.bloques

    # Otro ejecutivo no puede editarla.
    with pytest.raises(APIError) as e:
        await service.editar_cuerpo(
            db,
            version_id=version_copia.id,
            datos=schemas.PeticionEditarCuerpo(bloques=[_bloque("Intruso")]),
            actor=otro_ejecutivo,
        )
    assert e.value.status_code == 403

    # El ejecutivo no edita plantillas oficiales.
    with pytest.raises(APIError):
        await service.editar_cuerpo(
            db,
            version_id=version.id,
            datos=schemas.PeticionEditarCuerpo(bloques=[_bloque("Oficial hackeada")]),
            actor=ejecutivo,
        )


async def test_solo_el_ejecutivo_usa_versiones_publicadas(db, evento, admin, ejecutivo):
    plantilla = await _crear(db, evento, admin)  # nace en borrador
    from app.modules.templates import repository

    publicadas = await repository.listar(db, evento_id=evento.id, solo_publicadas=True)
    assert all(p.id != plantilla.id for p in publicadas), "un borrador no se ofrece"


async def test_tema_de_marca_valores_por_defecto_y_edicion_del_admin(db, evento, admin, ejecutivo):
    marca = await service.marca_vigente(db)
    assert marca["nombre"] == "EXPOINCO"
    assert marca["color_primario"] == "#F5B301"

    with pytest.raises(APIError) as e:
        await service.guardar_marca(
            db, datos=schemas.PeticionMarca(nombre="Otra"), actor=ejecutivo, evento_id=evento.id
        )
    assert e.value.status_code == 403

    valores = await service.guardar_marca(
        db,
        datos=schemas.PeticionMarca(nombre="EXPOINCO Internacional", color_primario="#AA3300"),
        actor=admin,
        evento_id=evento.id,
    )
    assert valores["nombre"] == "EXPOINCO Internacional"
    assert valores["color_primario"] == "#AA3300"
    vigente = await service.marca_vigente(db)
    assert vigente["nombre"] == "EXPOINCO Internacional"
