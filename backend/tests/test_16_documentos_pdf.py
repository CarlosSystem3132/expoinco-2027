"""Documentos PDF de una hoja, archivos privados y enlaces temporales (docs/09, RF-21, RF-56)."""

import json
import uuid

import pytest

from app.core.errors import APIError
from app.models.enums import Origen
from app.modules.companies import schemas as empresas_schemas
from app.modules.companies import service as empresas_service
from app.modules.documents import schemas, service
from app.modules.templates import schemas as plantillas_schemas
from app.modules.templates import service as plantillas_service


async def _empresa(db, evento, admin, ejecutivo, n=1):
    return await empresas_service.crear_empresa(
        db,
        datos=empresas_schemas.PeticionCrearEmpresa(
            razon_social=f"Constructora Documento {n} S.R.L.",
            correo=f"documento{n}@empresa.com",
            whatsapp=f"+591{70000000 + n}",
            pais="Bolivia",
            ciudad="El Alto",
            sin_asignar=False,
            ejecutivo_id=ejecutivo.id,
        ),
        evento=evento,
        actor=admin,
    )


async def _plantilla_publicada(db, evento, admin, tipo="constancia", bloques=None):
    plantilla = await plantillas_service.crear_plantilla(
        db,
        datos=plantillas_schemas.PeticionCrearPlantilla(
            nombre=f"Plantilla {tipo} {uuid.uuid4().hex[:6]}",
            tipo=tipo,
            layout="membrete",
            bloques=bloques
            or [
                plantillas_schemas.BloquePlantilla(
                    tipo="texto",
                    contenido=(
                        "Estimados {{empresa.razon_social}}: su stand {{stand.codigo}} en "
                        "{{stand.zona}} tiene un precio referencial de {{total.final}} {{moneda}}."
                    ),
                )
            ],
            asunto=f"{tipo.capitalize()} · {{{{evento.anio}}}}",
        ),
        actor=admin,
        evento_id=evento.id,
    )
    version = plantilla.versiones[0]
    await plantillas_service.publicar_version(db, version_id=version.id, actor=admin)
    return plantilla, version


async def test_generar_documento_produce_pdf_de_una_hoja_y_registro(
    db, evento, admin, ejecutivo, stands
):
    empresa = await _empresa(db, evento, admin, ejecutivo, 1)
    _, version = await _plantilla_publicada(db, evento, admin)

    documento, pdf = await service.generar_documento(
        db,
        datos=schemas.PeticionGenerarDocumento(
            plantilla_version_id=version.id,
            empresa_id=empresa.id,
            stands=[schemas.LineaDocumento(stand_id=stands[0].id)],
            pagina="letter",
        ),
        actor=ejecutivo,
        evento=evento,
    )
    assert pdf.startswith(b"%PDF")
    assert documento.archivo_id is not None
    assert documento.plantilla_version_id == version.id
    contexto = json.loads(documento.datos)
    assert contexto["empresa"]["razon_social"] == "Constructora Documento 1 S.R.L."
    assert contexto["stand"]["codigo"] == stands[0].codigo


async def test_documento_desde_plantilla_no_publicada_se_rechaza(db, evento, admin, ejecutivo):
    empresa = await _empresa(db, evento, admin, ejecutivo, 2)
    plantilla = await plantillas_service.crear_plantilla(
        db,
        datos=plantillas_schemas.PeticionCrearPlantilla(
            nombre="Borrador puro",
            tipo="constancia",
            layout="membrete",
            bloques=[plantillas_schemas.BloquePlantilla(tipo="texto", contenido="Hola")],
        ),
        actor=admin,
        evento_id=evento.id,
    )
    with pytest.raises(APIError) as e:
        await service.generar_documento(
            db,
            datos=schemas.PeticionGenerarDocumento(
                plantilla_version_id=plantilla.versiones[0].id,
                empresa_id=empresa.id,
                stands=[],
            ),
            actor=admin,
            evento=evento,
        )
    assert e.value.codigo == "plantilla_no_publicada"


async def test_el_documento_emitido_no_cambia_aunque_cambie_la_plantilla(
    db, evento, admin, ejecutivo, stands
):
    """docs/09: el archivo emitido no cambia aunque cambie la plantilla."""
    empresa = await _empresa(db, evento, admin, ejecutivo, 3)
    plantilla, version = await _plantilla_publicada(
        db,
        evento,
        admin,
        bloques=[
            plantillas_schemas.BloquePlantilla(
                tipo="texto", contenido="Texto original para {{empresa.razon_social}}"
            )
        ],
    )
    documento, pdf_original = await service.generar_documento(
        db,
        datos=schemas.PeticionGenerarDocumento(
            plantilla_version_id=version.id,
            empresa_id=empresa.id,
            stands=[schemas.LineaDocumento(stand_id=stands[1].id)],
        ),
        actor=ejecutivo,
        evento=evento,
    )

    # El Admin publica una versión con otro texto.
    v2 = await plantillas_service.nueva_version(
        db,
        plantilla_id=plantilla.id,
        datos=plantillas_schemas.PeticionNuevaVersion(
            bloques=[
                plantillas_schemas.BloquePlantilla(tipo="texto", contenido="Texto NUEVO distinto")
            ]
        ),
        actor=admin,
    )
    await plantillas_service.publicar_version(db, version_id=v2.id, actor=admin)

    # El PDF ya emitido se descarga idéntico a como se generó.
    _nombre, descargado = await service.descargar_documento(
        db, documento_id=documento.id, actor=ejecutivo
    )
    assert descargado == pdf_original
    contexto = json.loads(documento.datos)
    assert (
        "Texto original" in contexto["cuerpo_html"] or "original" in contexto["cuerpo_html"].lower()
    )


async def test_desborde_de_una_hoja_se_rechaza_sin_recortar(db, evento, admin, ejecutivo, stands):
    """Si el contenido no cabe, `document_overflow`: nunca se recorta (docs/09)."""
    empresa = await _empresa(db, evento, admin, ejecutivo, 4)
    relleno = "Texto de relleno para forzar el desborde de la hoja. " * 130  # ~7.800 caracteres
    _, version = await _plantilla_publicada(
        db,
        evento,
        admin,
        bloques=[
            plantillas_schemas.BloquePlantilla(tipo="texto", contenido=relleno) for _ in range(4)
        ],
    )
    with pytest.raises(APIError) as e:
        await service.generar_documento(
            db,
            datos=schemas.PeticionGenerarDocumento(
                plantilla_version_id=version.id,
                empresa_id=empresa.id,
                stands=[schemas.LineaDocumento(stand_id=stands[2].id)],
            ),
            actor=admin,
            evento=evento,
        )
    assert e.value.codigo == "document_overflow"


async def test_documento_con_varios_stands_usa_la_lista_stands(
    db, evento, admin, ejecutivo, stands
):
    """`stands[]` para documentos con varios stands; sigue siendo una hoja (docs/09)."""
    empresa = await _empresa(db, evento, admin, ejecutivo, 5)
    _, version = await _plantilla_publicada(
        db,
        evento,
        admin,
        bloques=[
            plantillas_schemas.BloquePlantilla(
                tipo="texto",
                contenido=(
                    "Stands reservados: {% for s in stands %}{{ s.codigo }} ({{ s.paquete }}) "
                    "{% endfor %}. Total {{ total.final }} {{ moneda }}."
                ),
            )
        ],
    )
    documento, pdf = await service.generar_documento(
        db,
        datos=schemas.PeticionGenerarDocumento(
            plantilla_version_id=version.id,
            empresa_id=empresa.id,
            stands=[
                schemas.LineaDocumento(stand_id=stands[3].id),
                schemas.LineaDocumento(stand_id=stands[4].id),
            ],
        ),
        actor=ejecutivo,
        evento=evento,
    )
    contexto = json.loads(documento.datos)
    assert len(contexto["stands"]) == 2
    assert pdf.startswith(b"%PDF")


async def test_contrato_incluye_datos_de_pago_de_cuentas_activas(
    db, evento, admin, ejecutivo, stands
):
    """RF-35: el contrato incluye las cuentas activas (docs/09 «Pago para cerrar la venta»)."""
    from app.modules.settings import cuentas_schemas, cuentas_service

    await cuentas_service.crear(
        db,
        datos=cuentas_schemas.PeticionCuentaPago(
            banco="Banco Unión",
            titular="EMC Producciones",
            numero="1000-2000",
            tipo_cuenta="Corriente",
            moneda="USD",
        ),
        actor=admin,
        evento_id=evento.id,
    )
    empresa = await _empresa(db, evento, admin, ejecutivo, 6)
    _, version = await _plantilla_publicada(
        db,
        evento,
        admin,
        tipo="contrato",
        bloques=[
            plantillas_schemas.BloquePlantilla(
                tipo="texto", contenido="Contrato con {{empresa.razon_social}}."
            )
        ],
    )
    documento, _ = await service.generar_documento(
        db,
        datos=schemas.PeticionGenerarDocumento(
            plantilla_version_id=version.id,
            empresa_id=empresa.id,
            stands=[schemas.LineaDocumento(stand_id=stands[5].id)],
        ),
        actor=ejecutivo,
        evento=evento,
    )
    contexto = json.loads(documento.datos)
    assert "Datos de pago" in contexto["cuerpo_html"]
    assert "Banco Unión" in contexto["cuerpo_html"]


async def test_la_invitacion_genera_qr_y_usa_su_layout(db, evento, admin, ejecutivo, stands):
    empresa = await _empresa(db, evento, admin, ejecutivo, 7)
    plantilla = await plantillas_service.crear_plantilla(
        db,
        datos=plantillas_schemas.PeticionCrearPlantilla(
            nombre="Invitación de prueba",
            tipo="invitacion",
            layout="invitacion",
            bloques=[plantillas_schemas.BloquePlantilla(tipo="texto", contenido="Bienvenidos")],
        ),
        actor=admin,
        evento_id=evento.id,
    )
    version = plantilla.versiones[0]
    await plantillas_service.publicar_version(db, version_id=version.id, actor=admin)
    documento, pdf = await service.generar_documento(
        db,
        datos=schemas.PeticionGenerarDocumento(
            plantilla_version_id=version.id,
            empresa_id=empresa.id,
            stands=[schemas.LineaDocumento(stand_id=stands[0].id)],
        ),
        actor=ejecutivo,
        evento=evento,
    )
    contexto = json.loads(documento.datos)
    assert "<svg" in contexto["qr_svg"], "el QR lo genera la API, nunca el usuario"
    assert pdf.startswith(b"%PDF")


async def test_previsualizar_no_registra_documento(db, evento, admin, ejecutivo, stands):
    empresa = await _empresa(db, evento, admin, ejecutivo, 8)
    _, version = await _plantilla_publicada(db, evento, admin)
    pdf = await service.previsualizar_documento(
        db,
        datos=schemas.PeticionGenerarDocumento(
            plantilla_version_id=version.id,
            empresa_id=empresa.id,
            stands=[schemas.LineaDocumento(stand_id=stands[1].id)],
        ),
        actor=ejecutivo,
        evento=evento,
    )
    assert pdf.startswith(b"%PDF")
    from sqlalchemy import func, select

    from app.models.documentos import Documento

    assert await db.scalar(select(func.count()).select_from(Documento)) == 0


async def test_el_ejecutivo_no_genera_documentos_de_cartera_ajena(
    db, evento, admin, ejecutivo, otro_ejecutivo, stands
):
    empresa = await _empresa(db, evento, admin, ejecutivo, 9)
    _, version = await _plantilla_publicada(db, evento, admin)
    with pytest.raises(APIError) as e:
        await service.generar_documento(
            db,
            datos=schemas.PeticionGenerarDocumento(
                plantilla_version_id=version.id,
                empresa_id=empresa.id,
                stands=[schemas.LineaDocumento(stand_id=stands[2].id)],
            ),
            actor=otro_ejecutivo,
            evento=evento,
        )
    assert e.value.status_code == 403


async def test_enlaces_temporales_vencen_y_se_resuelven(db, evento, admin):
    from datetime import timedelta

    from app.core.security import ahora
    from app.models.documentos import EnlacePublico

    enlace = await service.crear_enlace_temporal(
        db,
        datos=schemas.PeticionCrearEnlace(
            tipo="constancia", recurso="documento:abc", validez_horas=24
        ),
        actor=admin,
        evento=evento,
    )
    assert len(enlace.token) > 20
    resuelto = await service.resolver_enlace(db, token=enlace.token)
    assert resuelto.recurso == "documento:abc"

    # Vencido: 410.
    fila = await db.get(EnlacePublico, enlace.id)
    fila.vence_en = ahora() - timedelta(hours=1)
    await db.commit()
    with pytest.raises(APIError) as e:
        await service.resolver_enlace(db, token=enlace.token)
    assert e.value.codigo == "enlace_vencido"

    # Token inexistente: 404.
    with pytest.raises(APIError) as e:
        await service.resolver_enlace(db, token="token-que-no-existe")
    assert e.value.status_code == 404


async def test_archivos_privados_validan_tipo_y_tamano(db, evento, admin):
    from app.core.almacenamiento import guardar_archivo, leer_archivo

    with pytest.raises(APIError) as e:
        await guardar_archivo(
            db, nombre="malo.exe", mime="application/x-msdownload", contenido=b"x"
        )
    assert e.value.codigo == "tipo_archivo_no_permitido"

    with pytest.raises(APIError) as e:
        await guardar_archivo(
            db, nombre="grande.pdf", mime="application/pdf", contenido=b"x" * (5 * 1024 * 1024 + 1)
        )
    assert e.value.codigo == "archivo_demasiado_grande"

    archivo = await guardar_archivo(
        db, nombre="comprobante.pdf", mime="application/pdf", contenido=b"%PDF-1.4 falso"
    )
    await db.commit()
    assert await leer_archivo(archivo) == b"%PDF-1.4 falso"


async def test_pago_admite_comprobante_archivo_ya_subido(db, evento, admin, ejecutivo, stands):
    """RNF-10 + RF-36: con la subida de archivos, el comprobante del pago ya es posible."""
    from decimal import Decimal

    from app.core.almacenamiento import guardar_archivo
    from app.modules.reservations import pagos_schemas, pagos_service
    from app.modules.reservations import schemas as reservas_schemas
    from app.modules.reservations import service as reservas_service

    archivo = await guardar_archivo(
        db, nombre="comprobante.jpg", mime="image/jpeg", contenido=b"\xff\xd8\xff falso jpg"
    )
    await db.commit()
    empresa = await _empresa(db, evento, admin, ejecutivo, 10)
    operacion = await reservas_service.iniciar_negociacion(
        db,
        datos=reservas_schemas.PeticionIniciarNegociacion(
            empresa_id=empresa.id,
            stands=[reservas_schemas.LineaStand(stand_id=stands[0].id)],
            origen=Origen.LOCAL,
            forma_pago="contado",
        ),
        evento=evento,
        usuario=ejecutivo,
    )
    pago = await pagos_service.registrar_pago(
        db,
        operacion_id=operacion.id,
        datos=pagos_schemas.PeticionRegistrarPago(
            monto=Decimal("882.00"), numero_transaccion="TX-COMP-1", comprobante_id=archivo.id
        ),
        actor=ejecutivo,
        evento=evento,
    )
    assert pago.comprobante == archivo.id
