"""Empresas: duplicados, asignación equitativa, cartera y seguimiento (docs/07, RF-02, 29, 50)."""

import pytest

from app.core.errors import APIError
from app.models.enums import EstadoEmpresa, Origen, TipoSeguimiento
from app.modules.companies import schemas, service
from app.modules.duplicates import service as duplicados
from tests.conftest import crear_empresa


async def _peticion(**extra):
    base = {
        "razon_social": "Constructora Andina S.R.L.",
        "correo": "contacto@andina.com",
        "whatsapp": "+591 700 12 345",
        "pais": "Bolivia",
    }
    base.update(extra)
    return schemas.PeticionCrearEmpresa(**base)


async def test_el_ejecutivo_crea_empresas_en_su_propia_cartera(db, evento, ejecutivo):
    empresa = await service.crear_empresa(
        db, datos=await _peticion(), evento=evento, actor=ejecutivo
    )
    assert empresa.propietario_id == ejecutivo.id
    assert empresa.origen == Origen.LOCAL
    assert empresa.correo_normalizado == "contacto@andina.com"
    assert empresa.whatsapp_normalizado == "+59170012345"


async def test_duplicado_por_correo_no_se_guarda(db, evento, admin):
    await service.crear_empresa(db, datos=await _peticion(), evento=evento, actor=admin)
    with pytest.raises(APIError) as e:
        await service.crear_empresa(
            db,
            datos=await _peticion(razon_social="Otra razón", whatsapp="+59170099999"),
            evento=evento,
            actor=admin,
        )
    assert e.value.status_code == 409
    assert e.value.codigo == "empresa_duplicada"
    assert e.value.detalles["coincide_correo"] is True


async def test_duplicado_por_whatsapp_no_se_guarda(db, evento, admin):
    await service.crear_empresa(db, datos=await _peticion(), evento=evento, actor=admin)
    with pytest.raises(APIError) as e:
        await service.crear_empresa(
            db,
            datos=await _peticion(razon_social="Otra razón", correo="otro@andina.com"),
            evento=evento,
            actor=admin,
        )
    assert e.value.codigo == "empresa_duplicada"
    assert e.value.detalles["coincide_whatsapp"] is True


async def test_editar_hasta_duplicar_el_correo_de_otra_se_rechaza(db, evento, admin):
    primera = await service.crear_empresa(db, datos=await _peticion(), evento=evento, actor=admin)
    segunda = await service.crear_empresa(
        db,
        datos=await _peticion(
            razon_social="Segunda", correo="segunda@andina.com", whatsapp="+59170056789"
        ),
        evento=evento,
        actor=admin,
    )
    with pytest.raises(APIError) as e:
        await service.editar_empresa(
            db,
            empresa_id=segunda.id,
            datos=schemas.PeticionEditarEmpresa(correo=primera.correo),
            actor=admin,
        )
    assert e.value.codigo == "empresa_duplicada"


async def test_asignacion_equitativa_al_ejecutivo_con_menos_cartera(
    db, evento, admin, ejecutivo, otro_ejecutivo
):
    """Al ejecutivo activo con menos empresas activas; desempate rotativo (docs/07, RF-29)."""
    # ejecutivo ya tiene una empresa; otro_ejecutivo, ninguna.
    await crear_empresa(db, evento, 1)  # sin propietario
    existente = await service.crear_empresa(
        db,
        datos=await _peticion(
            razon_social="De ejecutivo",
            correo="de1@andina.com",
            whatsapp="+59170011111",
            sin_asignar=False,
            ejecutivo_id=ejecutivo.id,
        ),
        evento=evento,
        actor=admin,
    )
    assert existente.propietario_id == ejecutivo.id

    nueva = await service.crear_empresa(
        db,
        datos=await _peticion(
            razon_social="Nueva equitativa", correo="eq@andina.com", whatsapp="+59170022222"
        ),
        evento=evento,
        actor=admin,
    )
    assert nueva.propietario_id == otro_ejecutivo.id, "tiene menos empresas activas"

    # Con cargas empatadas, el desempate es rotativo: la siguiente vuelve al otro.
    otra = await service.crear_empresa(
        db,
        datos=await _peticion(
            razon_social="Otra equitativa", correo="eq2@andina.com", whatsapp="+59170033333"
        ),
        evento=evento,
        actor=admin,
    )
    assert otra.propietario_id == ejecutivo.id


async def test_el_admin_puede_dejar_sin_asignar(db, evento, admin):
    empresa = await service.crear_empresa(
        db, datos=await _peticion(sin_asignar=True), evento=evento, actor=admin
    )
    assert empresa.propietario_id is None


async def test_reserva_web_vincula_la_empresa_existente(db, evento, admin, ejecutivo):
    existente = await service.crear_empresa(
        db,
        datos=await _peticion(ejecutivo_id=ejecutivo.id),
        evento=evento,
        actor=admin,
    )
    datos = await _peticion(
        razon_social="Distinta razón pero mismo correo", whatsapp="+59170088888"
    )
    empresa, creada = await service.vincular_o_crear_para_reserva(
        db, evento=evento, datos=datos, origen=Origen.WEB
    )
    assert creada is False
    assert empresa.id == existente.id
    assert empresa.propietario_id == ejecutivo.id, "conserva su propietario"


async def test_reserva_web_con_dos_coincidencias_se_rechaza(db, evento, admin):
    await service.crear_empresa(db, datos=await _peticion(), evento=evento, actor=admin)
    await service.crear_empresa(
        db,
        datos=await _peticion(
            razon_social="Segunda", correo="segunda@andina.com", whatsapp="+59170056789"
        ),
        evento=evento,
        actor=admin,
    )
    # Los datos apuntan a la primera por correo y a la segunda por WhatsApp.
    datos = await _peticion(correo="contacto@andina.com", whatsapp="+59170056789")
    with pytest.raises(APIError) as e:
        await service.vincular_o_crear_para_reserva(
            db, evento=evento, datos=datos, origen=Origen.WEB
        )
    assert e.value.status_code == 409
    assert e.value.codigo == "empresa_duplicada_multiple"
    assert "WhatsApp" in e.value.mensaje


async def test_reserva_web_sin_coincidencias_crea_y_asigna(db, evento, ejecutivo):
    datos = await _peticion()
    empresa, creada = await service.vincular_o_crear_para_reserva(
        db, evento=evento, datos=datos, origen=Origen.WEB
    )
    assert creada is True
    assert empresa.propietario_id == ejecutivo.id
    assert empresa.origen == Origen.WEB


async def test_el_ejecutivo_solo_opera_su_cartera(db, evento, ejecutivo, otro_ejecutivo):
    ajena = await crear_empresa(db, evento, 7)  # sin propietario -> no es de nadie
    propia = await service.crear_empresa(
        db,
        datos=await _peticion(razon_social="Mía", correo="mia@propia.com", whatsapp="+59170044444"),
        evento=evento,
        actor=ejecutivo,
    )
    from app.core.errors import APIError as Err

    with pytest.raises(Err) as e:
        await service.editar_empresa(
            db,
            empresa_id=ajena.id,
            datos=schemas.PeticionEditarEmpresa(ciudad="La Paz"),
            actor=otro_ejecutivo,
        )
    assert e.value.status_code == 403

    editada = await service.editar_empresa(
        db,
        empresa_id=propia.id,
        datos=schemas.PeticionEditarEmpresa(ciudad="El Alto"),
        actor=ejecutivo,
    )
    assert editada.ciudad == "El Alto"


async def test_descartar_solo_admin_y_con_motivo(db, evento, admin, ejecutivo):
    empresa = await service.crear_empresa(
        db, datos=await _peticion(), evento=evento, actor=ejecutivo
    )
    with pytest.raises(APIError) as e:
        await service.descartar_empresa(
            db, empresa_id=empresa.id, motivo="No interesa", actor=ejecutivo
        )
    assert e.value.status_code == 403

    descartada = await service.descartar_empresa(
        db, empresa_id=empresa.id, motivo="No interesa", actor=admin
    )
    assert descartada.estado == EstadoEmpresa.DESCARTADA
    assert descartada.motivo_descarte == "No interesa"


async def test_solo_el_admin_reasigna_y_cambia_estado(db, evento, admin, ejecutivo, otro_ejecutivo):
    empresa = await service.crear_empresa(
        db, datos=await _peticion(), evento=evento, actor=ejecutivo
    )
    with pytest.raises(APIError):
        await service.reasignar_empresa(
            db, empresa_id=empresa.id, ejecutivo_id=otro_ejecutivo.id, actor=ejecutivo
        )
    reasignada = await service.reasignar_empresa(
        db, empresa_id=empresa.id, ejecutivo_id=otro_ejecutivo.id, actor=admin
    )
    assert reasignada.propietario_id == otro_ejecutivo.id

    with pytest.raises(APIError) as e:
        await service.editar_empresa(
            db,
            empresa_id=empresa.id,
            datos=schemas.PeticionEditarEmpresa(estado=EstadoEmpresa.DESCARTADA),
            actor=otro_ejecutivo,
        )
    assert e.value.status_code == 403


async def test_nuevo_es_sin_seguimiento_y_limpiar_oculta_sin_borrar(db, evento, admin, ejecutivo):
    empresa = await service.crear_empresa(
        db, datos=await _peticion(), evento=evento, actor=ejecutivo
    )
    from app.modules.companies import repository

    assert await repository.tiene_seguimiento_visible(db, empresa.id) is False, "es «Nuevo»"

    await service.registrar_seguimiento(
        db,
        empresa_id=empresa.id,
        datos=schemas.PeticionSeguimiento(tipo=TipoSeguimiento.LLAMADA, resultado="Interesada"),
        actor=ejecutivo,
    )
    assert await repository.tiene_seguimiento_visible(db, empresa.id) is True

    ocultos = await service.limpiar_seguimiento(db, empresa_id=empresa.id, actor=ejecutivo)
    assert ocultos == 1
    assert await repository.tiene_seguimiento_visible(db, empresa.id) is False, "vuelve a «Nuevo»"

    # No se borra nada: el registro sigue en la base, oculto.
    todos = await repository.listar_seguimiento(db, empresa_id=empresa.id, incluir_ocultos=True)
    assert len(todos) == 1 and todos[0].oculto is True


async def test_normalizacion_de_duplicados(db, evento):
    assert duplicados.normalizar_correo("  Data@Empresa.COM ") == "data@empresa.com"
    assert duplicados.normalizar_whatsapp_o_error("+591 700 12 345") == "+59170012345"
    assert duplicados.normalizar_whatsapp_o_error(None) is None
