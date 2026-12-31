"""Importación y exportación CSV de empresas (RF-02, RF-19, docs/03 «Importar»)."""

import pytest
from sqlalchemy import func, select

from app.core.errors import APIError
from app.models.empresas import Empresa
from app.models.enums import Origen
from app.modules.companies import schemas
from app.modules.imports import service


def _csv(filas: list[list[str]]) -> str:
    import csv
    import io

    salida = io.StringIO()
    escritor = csv.writer(salida)
    escritor.writerow(service.COLUMNAS_MODELO)
    for fila in filas:
        escritor.writerow(fila)
    return salida.getvalue()


async def test_el_modelo_csv_tiene_las_columnas_de_docs_03():
    modelo = service.modelo_csv()
    primera_linea = modelo.splitlines()[0]
    for columna in (
        "empresa",
        "rubro",
        "nombre del contacto",
        "cargo",
        "correo",
        "whatsapp",
        "telefono",
        "ciudad",
        "pais",
    ):
        assert columna in primera_linea.lower()


async def test_la_vista_previa_no_guarda_nada(db, evento, admin):
    contenido = _csv(
        [
            [
                "Constructora Uno",
                "",
                "Ana",
                "Gerente",
                "uno@csv.com",
                "+59171000001",
                "",
                "El Alto",
                "Bolivia",
            ],
            [
                "Constructora Dos",
                "",
                "Beto",
                "",
                "dos@csv.com",
                "+59171000002",
                "",
                "La Paz",
                "Bolivia",
            ],
        ]
    )
    datos = schemas.PeticionImportarCsv(contenido=contenido, modo_asignacion="equitativa")
    resultado = await service.importar_csv(db, datos=datos, evento=evento, actor=admin)
    assert resultado.validas == 2
    assert resultado.duplicadas == 0
    assert resultado.creadas == 0
    assert resultado.confirmada is False
    assert await db.scalar(select(func.count()).select_from(Empresa)) == 0


async def test_la_confirmacion_guarda_y_repetir_no_duplica(db, evento, admin, ejecutivo):
    contenido = _csv(
        [
            [
                "Constructora Uno",
                "",
                "Ana",
                "Gerente",
                "uno@csv.com",
                "+59171000001",
                "",
                "El Alto",
                "Bolivia",
            ],
            [
                "Constructora Dos",
                "",
                "Beto",
                "",
                "dos@csv.com",
                "+59171000002",
                "",
                "La Paz",
                "Bolivia",
            ],
        ]
    )
    datos = schemas.PeticionImportarCsv(
        contenido=contenido, modo_asignacion="equitativa", confirmar=True
    )
    resultado = await service.importar_csv(db, datos=datos, evento=evento, actor=admin)
    assert resultado.creadas == 2
    assert resultado.confirmada is True

    # El reparto equitativo asigna al único ejecutivo activo.
    empresas = (await db.scalars(select(Empresa))).all()
    assert all(e.propietario_id == ejecutivo.id for e in empresas)
    assert all(e.origen == Origen.LOCAL for e in empresas)

    # Repetir la misma carga no duplica: ahora son duplicadas.
    repetida = await service.importar_csv(db, datos=datos, evento=evento, actor=admin)
    assert repetida.creadas == 0
    assert repetida.duplicadas == 2
    assert await db.scalar(select(func.count()).select_from(Empresa)) == 2


async def test_filas_invalidas_se_informan_una_a_una(db, evento, admin):
    contenido = _csv(
        [
            ["", "", "", "", "sin-razon@csv.com", "", "", "", "Bolivia"],  # sin empresa
            ["Sin Pais", "", "", "", "sp@csv.com", "", "", "", ""],  # sin país
            ["Sin Contacto", "", "", "", "", "", "", "", "Bolivia"],  # sin contacto
            [
                "Whatsapp Malo",
                "",
                "",
                "",
                "wm@csv.com",
                "123",
                "",
                "",
                "Bolivia",
            ],  # WhatsApp inválido
            [
                "Rubro Inexistente",
                "No Existe",
                "",
                "",
                "ri@csv.com",
                "+59171000003",
                "",
                "",
                "Bolivia",
            ],
            ["Buena", "", "", "", "buena@csv.com", "+59171000004", "", "", "Bolivia"],
        ]
    )
    datos = schemas.PeticionImportarCsv(contenido=contenido, confirmar=True)
    resultado = await service.importar_csv(db, datos=datos, evento=evento, actor=admin)
    assert resultado.validas == 1
    assert resultado.creadas == 1
    assert len(resultado.errores) == 5
    motivos = " | ".join(e.motivo for e in resultado.errores)
    assert "empresa" in motivos and "pais" in motivos and "correo" in motivos
    assert "WhatsApp" in motivos and "rubro" in motivos


async def test_duplicado_dentro_del_propio_archivo(db, evento, admin):
    contenido = _csv(
        [
            ["Repetida Uno", "", "", "", "rep@csv.com", "+59171000005", "", "", "Bolivia"],
            ["Repetida Dos", "", "", "", "rep@csv.com", "+59171000006", "", "", "Bolivia"],
        ]
    )
    datos = schemas.PeticionImportarCsv(contenido=contenido, confirmar=True)
    resultado = await service.importar_csv(db, datos=datos, evento=evento, actor=admin)
    assert resultado.creadas == 1
    assert resultado.duplicadas == 1


async def test_el_ejecutivo_importa_a_su_cartera_sin_aprobacion(db, evento, ejecutivo, admin):
    contenido = _csv(
        [
            ["Del Ejecutivo", "", "", "", "de@csv.com", "+59171000007", "", "", "Bolivia"],
        ]
    )
    datos = schemas.PeticionImportarCsv(contenido=contenido, confirmar=True)
    resultado = await service.importar_csv(db, datos=datos, evento=evento, actor=ejecutivo)
    assert resultado.creadas == 1
    empresa = await db.scalar(select(Empresa).where(Empresa.correo == "de@csv.com"))
    assert empresa.propietario_id == ejecutivo.id
    assert resultado.modo_asignacion == "fija"


async def test_el_admin_asigna_a_un_ejecutivo_o_deja_sin_asignar(db, evento, admin, ejecutivo):
    contenido = _csv(
        [
            ["Fija Uno", "", "", "", "f1@csv.com", "+59171000008", "", "", "Bolivia"],
        ]
    )
    datos = schemas.PeticionImportarCsv(
        contenido=contenido, modo_asignacion="fija", ejecutivo_id=ejecutivo.id, confirmar=True
    )
    resultado = await service.importar_csv(db, datos=datos, evento=evento, actor=admin)
    assert resultado.creadas == 1
    empresa = await db.scalar(select(Empresa).where(Empresa.correo == "f1@csv.com"))
    assert empresa.propietario_id == ejecutivo.id

    contenido2 = _csv(
        [
            ["Suelta", "", "", "", "suelta@csv.com", "+59171000009", "", "", "Bolivia"],
        ]
    )
    datos2 = schemas.PeticionImportarCsv(
        contenido=contenido2, modo_asignacion="sin_asignar", confirmar=True
    )
    await service.importar_csv(db, datos=datos2, evento=evento, actor=admin)
    suelta = await db.scalar(select(Empresa).where(Empresa.correo == "suelta@csv.com"))
    assert suelta.propietario_id is None


async def test_csv_sin_cabeceras_minimas_se_rechaza(db, evento, admin):
    datos = schemas.PeticionImportarCsv(contenido="columna;rara\nsin;nada")
    with pytest.raises(APIError) as e:
        await service.importar_csv(db, datos=datos, evento=evento, actor=admin)
    assert e.value.codigo == "csv_cabeceras"


async def test_exportar_csv_respeta_la_cartera(db, evento, admin, ejecutivo):
    contenido = _csv(
        [
            ["Exportada", "", "", "", "exp@csv.com", "+59171000010", "", "", "Bolivia"],
        ]
    )
    await service.importar_csv(
        db,
        datos=schemas.PeticionImportarCsv(
            contenido=contenido, modo_asignacion="fija", ejecutivo_id=ejecutivo.id, confirmar=True
        ),
        evento=evento,
        actor=admin,
    )
    propio = await service.exportar_csv(db, evento_id=evento.id, usuario=ejecutivo)
    assert "exp@csv.com" in propio
    vacio = await service.exportar_csv(db, evento_id=evento.id, usuario=admin)
    assert "exp@csv.com" in vacio  # el Admin exporta todas
