"""Correos salientes, exclusiones y cuenta de envío (docs/09, RF-07, RF-30, RF-57, RF-59)."""

import pytest
from sqlalchemy import func, select

from app.core.errors import APIError
from app.models.documentos import Envio
from app.modules.companies import schemas as empresas_schemas
from app.modules.companies import service as empresas_service
from app.modules.documents import schemas as documentos_schemas
from app.modules.documents import service as documentos_service
from app.modules.outbound import schemas, service
from app.modules.templates import schemas as plantillas_schemas
from app.modules.templates import service as plantillas_service


async def _empresa(db, evento, admin, ejecutivo, n=1, correo=None):
    return await empresas_service.crear_empresa(
        db,
        datos=empresas_schemas.PeticionCrearEmpresa(
            razon_social=f"Constructora Correo {n} S.R.L.",
            correo=correo or f"correo{n}@empresa.com",
            whatsapp=f"+591{71000000 + n}",
            pais="Bolivia",
            ejecutivo_id=ejecutivo.id,
        ),
        evento=evento,
        actor=admin,
    )


async def _plantilla_correo_publicada(db, evento, admin, tipo="invitacion_correo"):
    plantilla = await plantillas_service.crear_plantilla(
        db,
        datos=plantillas_schemas.PeticionCrearPlantilla(
            nombre=f"Correo {tipo}",
            tipo=tipo,
            layout="texto_plano",
            bloques=[
                plantillas_schemas.BloquePlantilla(
                    tipo="texto",
                    contenido="Estimados {{empresa.razon_social}}: visite {{sitio.url}}.",
                )
            ],
            asunto="Invitación a EXPOINCO {{evento.anio}}",
        ),
        actor=admin,
        evento_id=evento.id,
    )
    version = plantilla.versiones[0]
    await plantillas_service.publicar_version(db, version_id=version.id, actor=admin)
    return plantilla, version


async def _documento_emitido(db, evento, admin, ejecutivo, stands, empresa):
    plantilla = await plantillas_service.crear_plantilla(
        db,
        datos=plantillas_schemas.PeticionCrearPlantilla(
            nombre="Constancia para envío",
            tipo="constancia",
            layout="membrete",
            bloques=[
                plantillas_schemas.BloquePlantilla(
                    tipo="texto", contenido="Constancia de {{empresa.razon_social}}."
                )
            ],
        ),
        actor=admin,
        evento_id=evento.id,
    )
    version = plantilla.versiones[0]
    await plantillas_service.publicar_version(db, version_id=version.id, actor=admin)
    documento, _ = await documentos_service.generar_documento(
        db,
        datos=documentos_schemas.PeticionGenerarDocumento(
            plantilla_version_id=version.id,
            empresa_id=empresa.id,
            stands=[documentos_schemas.LineaDocumento(stand_id=stands[0].id)],
        ),
        actor=ejecutivo,
        evento=evento,
    )
    return documento


async def test_el_envio_de_documento_queda_registrado_con_su_resultado(
    db, evento, admin, ejecutivo, stands
):
    """RF-30: registro de éxito o error. En pruebas el envío es simulado (docs/14 T4)."""
    empresa = await _empresa(db, evento, admin, ejecutivo, 1)
    documento = await _documento_emitido(db, evento, admin, ejecutivo, stands, empresa)

    envio = await service.enviar_documento_por_correo(
        db,
        documento_id=documento.id,
        destinatario=None,
        asunto=None,
        actor=ejecutivo,
        evento=evento,
    )
    assert envio.estado.value == "enviado", envio.error
    assert envio.intentos >= 1
    assert envio.destinatario == "correo1@empresa.com"
    assert envio.empresa_id == empresa.id

    # Se avisó al ejecutivo con una notificación (docs/09).
    from app.models.usuarios import Notificacion

    aviso = await db.scalar(select(Notificacion).where(Notificacion.usuario_id == ejecutivo.id))
    assert aviso is not None and "enviado" in (aviso.detalle or "")


async def test_la_exclusion_bloquea_el_envio(db, evento, admin, ejecutivo, stands):
    """RF-07: correos, dominios o teléfonos que no reciben nada."""
    empresa = await _empresa(db, evento, admin, ejecutivo, 2, correo="excluida@dominio.com")
    documento = await _documento_emitido(db, evento, admin, ejecutivo, stands, empresa)

    # Exclusión por dominio.
    await service.crear_exclusion(
        db,
        datos=schemas.PeticionExclusion(
            tipo="dominio", valor="dominio.com", motivo="Pidió no recibir"
        ),
        actor=admin,
    )
    with pytest.raises(APIError) as e:
        await service.enviar_documento_por_correo(
            db,
            documento_id=documento.id,
            destinatario=None,
            asunto=None,
            actor=ejecutivo,
            evento=evento,
        )
    assert e.value.codigo == "destinatario_excluido"

    # El envío rechazado no deja registro de envío.
    assert await db.scalar(select(func.count()).select_from(Envio)) == 0


async def test_exclusion_por_correo_y_telefono(db, evento, admin):
    await service.crear_exclusion(
        db, datos=schemas.PeticionExclusion(tipo="correo", valor="Alguien@Empresa.com"), actor=admin
    )
    assert await service.esta_excluido(db, correo="alguien@empresa.com") is True

    await service.crear_exclusion(
        db, datos=schemas.PeticionExclusion(tipo="telefono", valor="+591 700 11 223"), actor=admin
    )
    assert await service.esta_excluido(db, correo=None, whatsapp="+59170011223") is True
    assert await service.esta_excluido(db, correo="otro@otra.com") is False


async def test_baja_por_enlace_excluye_el_correo(db, evento, admin):
    exclusion = await service.registrar_baja(db, correo="Baja@Empresa.com")
    await db.commit()
    assert exclusion.valor == "baja@empresa.com"
    assert await service.esta_excluido(db, correo="baja@empresa.com") is True


async def test_crear_o_importar_empresas_no_envia_correos(db, evento, admin, ejecutivo):
    """RF-57: no hay envío automático de invitaciones."""
    await _empresa(db, evento, admin, ejecutivo, 3)
    from app.modules.imports import service as importacion

    contenido = (
        "empresa,rubro,nombre del contacto,cargo,correo,whatsapp,telefono,ciudad,pais\n"
        "Importada Correo,,,Ana,,impcorreo@empresa.com,+59170111333,,El Alto,Bolivia"
    )
    await importacion.importar_csv(
        db,
        datos=empresas_schemas.PeticionImportarCsv(
            contenido=contenido, modo_asignacion="equitativa", confirmar=True
        ),
        evento=evento,
        actor=admin,
    )
    assert await db.scalar(select(func.count()).select_from(Envio)) == 0, "ningún correo sale solo"


async def test_correo_manual_desde_plantilla_publicada(db, evento, admin, ejecutivo):
    empresa = await _empresa(db, evento, admin, ejecutivo, 4)
    _, version = await _plantilla_correo_publicada(db, evento, admin)

    envio = await service.enviar_correo_manual(
        db,
        empresa_id=empresa.id,
        plantilla_version_id=version.id,
        destinatario=None,
        actor=ejecutivo,
        evento=evento,
    )
    assert envio.estado.value == "enviado"
    assert envio.tipo == "invitacion_correo"


async def test_correo_con_plantilla_no_publicada_se_rechaza(db, evento, admin, ejecutivo):
    empresa = await _empresa(db, evento, admin, ejecutivo, 5)
    plantilla = await plantillas_service.crear_plantilla(
        db,
        datos=plantillas_schemas.PeticionCrearPlantilla(
            nombre="Borrador correo",
            tipo="invitacion_correo",
            layout="texto_plano",
            bloques=[plantillas_schemas.BloquePlantilla(tipo="texto", contenido="Hola")],
        ),
        actor=admin,
        evento_id=evento.id,
    )
    with pytest.raises(APIError) as e:
        await service.enviar_correo_manual(
            db,
            empresa_id=empresa.id,
            plantilla_version_id=plantilla.versiones[0].id,
            destinatario=None,
            actor=admin,
            evento=evento,
        )
    assert e.value.codigo == "plantilla_no_publicada"


async def test_contrasena_del_buzon_se_guarda_cifrada_y_nunca_se_devuelve(
    db, evento, admin, ejecutivo, monkeypatch
):
    """docs/09: se escriben y no se vuelven a mostrar."""
    monkeypatch.setenv("CLAVE_MAESTRA_IA", "clave-maestra-de-prueba-b3")
    from app.core import config as ajustes_config

    ajustes_config.get_settings.cache_clear()

    estado = await service.guardar_cuenta_correo(
        db,
        datos=schemas.PeticionCuentaCorreo(
            password_buzon="clave-secreta-del-buzon",
            tope_diario=50,
            calentamiento_diario=10,
            calentamiento_activo=True,
        ),
        actor=admin,
        evento_id=evento.id,
    )
    assert estado["password_definida"] is True
    import json as _json

    assert "clave-secreta-del-buzon" not in _json.dumps(estado), "la contraseña nunca se devuelve"

    # En la base queda cifrada, no en claro.
    from app.models.evento import Configuracion

    registro = await db.scalar(select(Configuracion).where(Configuracion.clave == "correo"))
    assert "clave-secreta-del-buzon" not in _json.dumps(registro.valor)

    # El correo de prueba funciona y registra el envío.
    envio = await service.enviar_prueba(db, actor=admin, evento=evento)
    assert envio.estado.value == "enviado"
    assert envio.destinatario == admin.correo


async def test_tope_diario_bloquea_nuevos_envios(db, evento, admin, ejecutivo, monkeypatch):
    monkeypatch.setenv("CLAVE_MAESTRA_IA", "clave-maestra-de-prueba-b3")
    from app.core import config as ajustes_config

    ajustes_config.get_settings.cache_clear()
    await service.guardar_cuenta_correo(
        db,
        datos=schemas.PeticionCuentaCorreo(password_buzon="x", tope_diario=1),
        actor=admin,
        evento_id=evento.id,
    )
    empresa = await _empresa(db, evento, admin, ejecutivo, 6)
    _, version = await _plantilla_correo_publicada(db, evento, admin)

    await service.enviar_correo_manual(
        db,
        empresa_id=empresa.id,
        plantilla_version_id=version.id,
        destinatario=None,
        actor=admin,
        evento=evento,
    )
    with pytest.raises(APIError) as e:
        await service.enviar_correo_manual(
            db,
            empresa_id=empresa.id,
            plantilla_version_id=version.id,
            destinatario=None,
            actor=admin,
            evento=evento,
        )
    assert e.value.codigo == "tope_diario_alcanzado"
    assert e.value.status_code == 429


async def test_el_ejecutivo_no_configura_la_cuenta_de_envio(db, evento, ejecutivo):
    with pytest.raises(APIError) as e:
        await service.guardar_cuenta_correo(
            db,
            datos=schemas.PeticionCuentaCorreo(password_buzon="x"),
            actor=ejecutivo,
            evento_id=evento.id,
        )
    assert e.value.status_code == 403


async def test_el_envio_sale_del_buzon_de_emc(db, evento, admin, ejecutivo, stands, monkeypatch):
    """RF-59: todo correo sale del buzón de EMC, nunca del correo del ejecutivo."""
    capturado = {}

    async def relay_falso(**kwargs):
        from app.core.correo import ResultadoEnvio

        capturado.update(kwargs)
        return ResultadoEnvio(True, "ok")

    monkeypatch.setattr("app.modules.outbound.service.enviar_por_relay", relay_falso)
    empresa = await _empresa(db, evento, admin, ejecutivo, 7)
    documento = await _documento_emitido(db, evento, admin, ejecutivo, stands, empresa)
    await service.enviar_documento_por_correo(
        db,
        documento_id=documento.id,
        destinatario=None,
        asunto=None,
        actor=ejecutivo,
        evento=evento,
    )
    # El remitente lo fija el relay con REMITENTE_EMC; nunca el correo del ejecutivo.
    from app.core.correo import REMITENTE_EMC

    assert REMITENTE_EMC == "ventas@expoinmobiliariayconstruccion.com"
    assert capturado["destinatario"] == "correo7@empresa.com"


async def test_el_fallo_del_relay_queda_registrado(db, evento, admin, ejecutivo, monkeypatch):
    async def relay_caido(**kwargs):
        from app.core.correo import ResultadoEnvio

        return ResultadoEnvio(False, "error_de_relay: ConnectError")

    monkeypatch.setattr("app.modules.outbound.service.enviar_por_relay", relay_caido)
    empresa = await _empresa(db, evento, admin, ejecutivo, 8)
    _, version = await _plantilla_correo_publicada(db, evento, admin)
    envio = await service.enviar_correo_manual(
        db,
        empresa_id=empresa.id,
        plantilla_version_id=version.id,
        destinatario=None,
        actor=admin,
        evento=evento,
    )
    assert envio.estado.value == "fallido"
    assert envio.intentos == 3, "hasta 3 intentos (docs/09)"
    assert "relay" in (envio.error or "")
    # El ejecutivo recibe el aviso del fallo.
    from app.models.usuarios import Notificacion

    avisos = (await db.scalars(select(Notificacion))).all()
    assert any("fallido" in (a.detalle or "") for a in avisos)
