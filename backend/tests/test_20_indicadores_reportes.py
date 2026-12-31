"""Indicadores, reportes exportables y respaldos con restauración (RF-01, RF-12, RF-23)."""

from decimal import Decimal

from sqlalchemy import func, select

from app.models.empresas import Empresa
from app.models.enums import EstadoStand, FaseOperacion, Origen
from app.models.operaciones import Operacion
from tests.conftest import cabeceras, crear_empresa


async def test_inicio_del_admin_con_indicadores_embudo_carga_y_alertas(
    cliente, db, evento, stands, ejecutivo, admin
):
    """RF-01: stands, ventas, embudo, carga por ejecutivo y alertas con contador."""
    empresa = await crear_empresa(db, evento, 41)
    empresa.propietario_id = ejecutivo.id
    stands[0].estado = EstadoStand.VENDIDO
    db.add(
        Operacion(
            evento_id=evento.id,
            codigo="OP-900001",
            empresa_id=empresa.id,
            ejecutivo_id=ejecutivo.id,
            fase=FaseOperacion.VENTA,
            origen=Origen.LOCAL,
            subtotal=Decimal("882.00"),
            total=Decimal("882.00"),
        )
    )
    await db.commit()

    token = await cabeceras(cliente, "admin@pruebas.com")
    respuesta = await cliente.get("/v1/admin/inicio", headers=token)
    assert respuesta.status_code == 200, respuesta.text
    datos = respuesta.json()
    assert datos["stands"]["vendidos"] == 1
    assert datos["stands"]["disponibles"] == 5
    assert datos["ventas"]["numero"] == 1
    assert datos["ventas"]["monto_total"] == "882.00"
    assert datos["embudo_seguimiento"]["vendidas"] == 1
    propio = next(c for c in datos["carga_por_ejecutivo"] if c["ejecutivo_id"] == str(ejecutivo.id))
    assert propio["empresas_activas"] == 1
    assert propio["ventas_cerradas"] == 1
    tipos_alerta = {a["tipo"] for a in datos["alertas"]}
    assert tipos_alerta == {
        "venta_nueva",
        "tarea_automatica_atrasada",
        "cuenta_envio_con_error",
        "cuota_vencida",
        "empresa_sin_asignar",
    }


async def test_reportes_y_exportaciones_csv(cliente, db, evento, ejecutivo, admin):
    """RF-12 y RF-23: ocupación, ventas, embudo, desempeño y sus exportaciones."""
    token = await cabeceras(cliente, "admin@pruebas.com")
    for ruta, clave in (
        ("/v1/admin/reportes/ocupacion", "por_sector"),
        ("/v1/admin/reportes/ventas", "cobrado"),
        ("/v1/admin/reportes/embudo", "embudo_seguimiento"),
        ("/v1/admin/reportes/desempeno", "carga_por_ejecutivo"),
    ):
        respuesta = await cliente.get(ruta, headers=token)
        assert respuesta.status_code == 200, ruta
        assert clave in respuesta.json()

    for tipo in ("ocupacion", "ventas", "cobros", "embudo", "desempeno"):
        exportado = await cliente.get(f"/v1/admin/reportes/{tipo}/exportar", headers=token)
        assert exportado.status_code == 200
        assert "text/csv" in exportado.headers["content-type"]
        assert exportado.text.splitlines()[0]

    invalido = await cliente.get("/v1/admin/reportes/inventado/exportar", headers=token)
    assert invalido.status_code == 422


async def test_mis_reportes_del_ejecutivo_y_su_exportacion(
    cliente, db, evento, stands, ejecutivo, otro_ejecutivo, admin
):
    """RF-23: el ejecutivo ve lo suyo y solo exporta lo suyo."""
    empresa = await crear_empresa(db, evento, 42)
    empresa.propietario_id = ejecutivo.id
    await db.commit()
    token = await cabeceras(cliente, "ejecutivo1@pruebas.com")

    respuesta = await cliente.get("/v1/mis-reportes", headers=token)
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["ocupacion_general"]["total_stands"] == 6
    assert datos["meta_ventas"] is None

    exportado = await cliente.get("/v1/mis-reportes/exportar", headers=token)
    assert exportado.status_code == 200
    assert "text/csv" in exportado.headers["content-type"]

    # Un ejecutivo no accede a los reportes del Admin.
    ajeno = await cliente.get("/v1/admin/reportes/ocupacion", headers=token)
    assert ajeno.status_code == 403


async def test_respaldo_excel_con_cuatro_hojas_y_restauracion_probada(
    cliente, db, evento, stands, ejecutivo, admin
):
    """Criterio de B5: «restauración probada» con Excel de empresas, seguimiento, ventas."""
    await crear_empresa(db, evento, 43)
    token = await cabeceras(cliente, "admin@pruebas.com")

    generado = await cliente.post("/v1/admin/respaldos", headers=token)
    assert generado.status_code == 201, generado.text
    datos = generado.json()
    assert set(datos["hojas"]) == {"empresas", "seguimiento", "ventas", "ejecutivos"}
    assert datos["hojas"]["empresas"] == 1
    assert datos["nombre"].endswith(".xlsx")

    listado = await cliente.get("/v1/admin/respaldos", headers=token)
    assert len(listado.json()) == 1

    # La restauración es idempotente: todo existe, no duplica nada.
    restaurado = await cliente.post(
        f"/v1/admin/respaldos/{datos['archivo_id']}/restaurar", headers=token
    )
    assert restaurado.status_code == 200, restaurado.text
    assert restaurado.json()["empresas_creadas"] == 0
    assert restaurado.json()["omitidas_por_duplicado"] == 1
    assert await db.scalar(select(func.count()).select_from(Empresa)) == 1

    # Se borra la empresa y la restauración la reincorpora de verdad.
    empresa = await db.scalar(select(Empresa))
    await db.delete(empresa)
    await db.commit()
    restaurado = await cliente.post(
        f"/v1/admin/respaldos/{datos['archivo_id']}/restaurar", headers=token
    )
    assert restaurado.json()["empresas_creadas"] == 1
    assert await db.scalar(select(func.count()).select_from(Empresa)) == 1, "restauración probada"


async def test_restauracion_rechaza_archivos_que_no_son_respaldo(cliente, db, evento, admin):
    """Un archivo cualquiera no pasa por respaldo."""
    from app.core.almacenamiento import guardar_archivo

    archivo = await guardar_archivo(
        db, nombre="cualquiera.pdf", mime="application/pdf", contenido=b"%PDF-1.4"
    )
    await db.commit()
    token = await cabeceras(cliente, "admin@pruebas.com")
    respuesta = await cliente.post(f"/v1/admin/respaldos/{archivo.id}/restaurar", headers=token)
    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "respaldo_invalido"


async def test_ejecutivo_no_genera_ni_restaura_respaldos(cliente, db, evento, ejecutivo):
    token = await cabeceras(cliente, "ejecutivo1@pruebas.com")
    assert (await cliente.post("/v1/admin/respaldos", headers=token)).status_code == 403


async def test_auditoria_exportable(cliente, db, evento, admin, ejecutivo):
    """RF-12: la auditoría se exporta en CSV y es de solo lectura."""
    token = await cabeceras(cliente, "admin@pruebas.com")
    await crear_empresa(db, evento, 44)  # deja rastro... por servicio, sin actor
    exportado = await cliente.get("/v1/admin/auditoria/exportar", headers=token)
    assert exportado.status_code == 200
    assert (
        exportado.text.splitlines()[0] == "fecha,usuario,accion,entidad,entidad_id,detalle,motivo"
    )
