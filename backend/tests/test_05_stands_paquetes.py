"""Inventario, paquetes y configuración (RF-03, RF-05, RF-11, RF-13)."""

import uuid
from decimal import Decimal

from app.models.enums import EstadoStand, Origen
from tests.conftest import cabeceras


def _stand(codigo="S99", numero=99):
    return {
        "codigo": codigo,
        "numero": numero,
        "sector": "Sector nuevo",
        "area": "9.00",
        "precio_m2": "98.00",
    }


async def test_el_admin_crea_un_stand_y_el_codigo_no_se_repite(cliente, admin, evento):
    token = await cabeceras(cliente, "admin@pruebas.com")
    creado = await cliente.post("/v1/admin/stands", json=_stand(), headers=token)
    assert creado.status_code == 201
    repetido = await cliente.post("/v1/admin/stands", json=_stand(), headers=token)
    assert repetido.status_code == 409
    assert repetido.json()["codigo"] == "codigo_duplicado"


async def test_carga_de_52_stands_es_idempotente(cliente, admin, evento):
    token = await cabeceras(cliente, "admin@pruebas.com")
    lote = {
        "precio_m2": "98.00",
        "area": "9.00",
        "stands": [
            {
                "codigo": f"S{n:02d}",
                "numero": n,
                "sector": f"Sector {n}",
                "area": "9.00",
                "precio_m2": "98.00",
            }
            for n in range(1, 53)
        ],
    }
    primera = await cliente.post("/v1/admin/stands/lote", json=lote, headers=token)
    assert primera.status_code == 201
    assert primera.json()["creados"] == 52

    segunda = await cliente.post("/v1/admin/stands/lote", json=lote, headers=token)
    assert segunda.json()["creados"] == 0
    assert segunda.json()["omitidos"] == 52, "repetir la carga no duplica stands"


async def test_el_precio_del_stand_es_area_por_precio_m2(db, evento, stands):
    from app.modules.stands.service import precio_vigente

    assert precio_vigente(stands[0]) == Decimal("882.00")


async def test_el_plano_publico_no_muestra_datos_del_cliente(cliente, db, evento, stands):
    respuesta = await cliente.get("/v1/public/stands")
    assert respuesta.status_code == 200
    primero = respuesta.json()[0]
    assert set(primero) == {
        "id",
        "codigo",
        "numero",
        "sector",
        "ubicacion",
        "area",
        "precio_m2",
        "precio_fijo",
        "mapref",
        "estado_web",
        "habilitado",
    }
    assert primero["estado_web"] == "disponible"


async def test_la_web_solo_conoce_tres_estados(db, evento, stands):
    from app.modules.stands.service import estado_web

    stands[0].estado = EstadoStand.DISPONIBLE
    stands[1].estado = EstadoStand.BLOQUEADO
    stands[2].estado = EstadoStand.NEGOCIACION
    stands[3].estado = EstadoStand.RESERVADO
    stands[4].estado = EstadoStand.VENDIDO
    assert [estado_web(s) for s in stands[:5]] == [
        "disponible",
        "reservado",
        "reservado",
        "reservado",
        "vendido",
    ]


async def test_inhabilitar_un_stand_ocupado_se_rechaza(cliente, db, admin, evento, stands):
    token = await cabeceras(cliente, "admin@pruebas.com")
    stands[0].estado = EstadoStand.VENDIDO
    await db.commit()
    respuesta = await cliente.patch(
        f"/v1/admin/stands/{stands[0].id}/habilitacion",
        json={"habilitado": False, "motivo": "Prueba"},
        headers=token,
    )
    assert respuesta.status_code == 409
    assert respuesta.json()["codigo"] == "stand_ocupado"


async def test_no_se_edita_el_precio_de_un_stand_vendido(cliente, db, admin, evento, stands):
    token = await cabeceras(cliente, "admin@pruebas.com")
    stands[0].estado = EstadoStand.VENDIDO
    await db.commit()
    respuesta = await cliente.patch(
        f"/v1/admin/stands/{stands[0].id}", json={"precio_m2": "120.00"}, headers=token
    )
    assert respuesta.status_code == 409


async def test_version_desactualizada_da_conflicto(cliente, admin, evento, stands):
    """Bloqueo optimista: si otro cambió el stand, gana el primero."""
    token = await cabeceras(cliente, "admin@pruebas.com")
    respuesta = await cliente.patch(
        f"/v1/admin/stands/{stands[0].id}", json={"sector": "Otro", "version": 99}, headers=token
    )
    assert respuesta.status_code == 409
    assert respuesta.json()["codigo"] == "version_desactualizada"


async def test_paquetes_iniciales_respetan_docs_07(cliente, db, admin, evento, paquetes):
    assert paquetes["Básico"].precio == Decimal("882.00")
    assert paquetes["Oro"].precio == Decimal("1800.00")
    assert paquetes["Platino"].precio == Decimal("2850.00")
    assert paquetes["Diamante"].precio == Decimal("3800.00")
    assert paquetes["Oro"].stands_incluidos == 1
    assert paquetes["Platino"].stands_incluidos == 2
    assert paquetes["Diamante"].stands_incluidos == 3


async def test_la_web_no_anuncia_el_paquete_basico(cliente, evento, paquetes):
    """docs/11 §11.3: el Básico no se muestra en la sección comercial del sitio."""
    respuesta = await cliente.get("/v1/public/paquetes")
    nombres = [p["nombre"] for p in respuesta.json()]
    assert "Básico" not in nombres
    assert nombres == ["Oro", "Platino", "Diamante"]


async def test_un_paquete_con_ventas_no_se_elimina_se_desactiva(
    cliente, db, admin, evento, paquetes
):
    from app.models.empresas import Empresa
    from app.models.operaciones import Operacion, OperacionStand

    empresa = Empresa(
        evento_id=evento.id,
        razon_social="X",
        correo="x@x.bo",
        correo_normalizado="x@x.bo",
        whatsapp="+59173000001",
        whatsapp_normalizado="+59173000001",
        pais="Bolivia",
        origen=Origen.LOCAL,
    )
    db.add(empresa)
    await db.flush()
    operacion = Operacion(
        evento_id=evento.id,
        codigo="OP-1",
        empresa_id=empresa.id,
        ejecutivo_id=admin.id,
        fase="venta",
        origen=Origen.LOCAL,
    )
    db.add(operacion)
    await db.flush()
    db.add(
        OperacionStand(
            operacion_id=operacion.id,
            stand_id=uuid.uuid4(),
            paquete_id=paquetes["Oro"].id,
            precio_aplicado=Decimal("1800.00"),
            activo=False,
        )
    )
    await db.commit()

    token = await cabeceras(cliente, "admin@pruebas.com")
    respuesta = await cliente.delete(f"/v1/admin/paquetes/{paquetes['Oro'].id}", headers=token)
    assert respuesta.status_code == 409
    assert respuesta.json()["codigo"] == "paquete_con_ventas"


async def test_configuracion_sube_de_version_y_queda_auditada(cliente, admin, evento):
    token = await cabeceras(cliente, "admin@pruebas.com")
    primera = await cliente.put(
        "/v1/admin/configuracion",
        json={"clave": "pagos", "valor": {"tipo_cambio": "6.96"}},
        headers=token,
    )
    assert primera.status_code == 200
    assert primera.json()["version"] == 1
    segunda = await cliente.put(
        "/v1/admin/configuracion",
        json={"clave": "pagos", "valor": {"tipo_cambio": "6.97"}},
        headers=token,
    )
    assert segunda.json()["version"] == 2

    auditoria = await cliente.get("/v1/admin/auditoria?entidad=configuracion", headers=token)
    assert auditoria.status_code == 200
    assert len(auditoria.json()) >= 2


async def test_los_parametros_vigentes_son_los_de_docs_07(cliente, admin):
    token = await cabeceras(cliente, "admin@pruebas.com")
    respuesta = await cliente.get("/v1/parametros", headers=token)
    datos = respuesta.json()
    assert datos["retencion_minutos"] == 10
    assert datos["negociacion_dias"] == 3
    assert datos["aviso_vencimiento_horas"] == 24
    assert datos["zona_horaria"] == "America/La_Paz"


async def test_las_tareas_internas_exigen_secreto(cliente, db, evento):
    sin_secreto = await cliente.post("/v1/internal/vencimientos")
    assert sin_secreto.status_code == 403
    con_secreto = await cliente.post(
        "/v1/internal/vencimientos", headers={"X-Secreto-Tareas": "secreto-tareas-de-pruebas"}
    )
    assert con_secreto.status_code == 200
    assert con_secreto.json() == {"negociaciones_vencidas": 0, "retenciones_expiradas": 0}
