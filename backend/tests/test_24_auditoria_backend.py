"""Pruebas de regresión para las correcciones de la auditoría de backend.

Cubre:
- Resolución de `rubro` (por nombre o UUID) en reserva web y contacto web.
- Idempotencia de `registrar_baja` (no crea filas duplicadas en `exclusion`).
- Agrupación correcta en `chat_web_service.historial` sin N+1.
- `ia.llamadas_de_hoy` con conteo SQL y persistencia de `error` en `EjecucionAgente`.
- Comparación en tiempo constante en `secreto_tareas_valido`.
- `_obtener_admin_activo` ignora admins bloqueados o desactivados.
- `leer_archivo` rechaza rutas fuera del directorio privado.
"""

import pytest
from sqlalchemy import func, select

from app.core import ia
from app.core.almacenamiento import leer_archivo
from app.core.deps import secreto_tareas_valido
from app.core.errors import APIError
from app.models.agente import EjecucionAgente
from app.models.documentos import Archivo, Exclusion
from app.models.empresas import Empresa
from app.models.enums import EstadoUsuario, Rol
from app.models.evento import Rubro
from app.models.usuarios import Usuario
from app.modules.chat import chat_web_service
from app.modules.companies import service as empresas_service
from app.modules.internal import tareas_service
from app.modules.leads import router as leads_router
from app.modules.leads import service as leads_service
from app.modules.outbound import service as outbound_service
from app.modules.reservations import schemas as reservas_schemas
from app.modules.reservations import web_service


async def test_resolver_rubro_por_nombre_y_uuid(db):
    rubro = Rubro(nombre="Constructora", orden=1, activo=True)
    db.add(rubro)
    await db.commit()

    assert await empresas_service.resolver_rubro_id(db, rubro="constructora") == rubro.id
    assert await empresas_service.resolver_rubro_id(db, rubro=str(rubro.id)) == rubro.id
    assert await empresas_service.resolver_rubro_id(db, rubro="Inexistente") is None
    assert await empresas_service.resolver_rubro_id(db, rubro=None) is None


async def test_reserva_y_contacto_web_guardan_rubro(db, evento, ejecutivo, stands):
    rubro = Rubro(nombre="Inmobiliaria", orden=1, activo=True)
    db.add(rubro)
    await db.commit()

    datos_reserva = reservas_schemas.PeticionReservaWeb(
        empresa="Torres Altas SA",
        contacto_nombre="Ana Perez",
        correo="ana@torresaltas.bo",
        rubro="Inmobiliaria",
        pais="Bolivia",
        whatsapp="+59171234561",
        stands=[reservas_schemas.LineaStandPublica(stand_id=stands[0].id)],
    )
    res_reserva = await web_service.confirmar_reserva_web(
        db, datos=datos_reserva, evento=evento, ip="127.0.0.1"
    )
    empresa_reserva = await db.get(Empresa, __import__("uuid").UUID(res_reserva["empresa_id"]))
    assert empresa_reserva is not None
    assert empresa_reserva.rubro_id == rubro.id

    datos_contacto = leads_router.PeticionContactoWeb(
        empresa="Cemento Norte",
        contacto_nombre="Luis Gomez",
        correo="luis@cementonorte.bo",
        rubro=str(rubro.id),
        pais="Bolivia",
        whatsapp="+59171234562",
        consulta="Quiero precios",
        origen="whatsapp_web",
    )
    res_contacto = await leads_service.registrar_contacto_web(
        db, datos=datos_contacto, evento=evento
    )
    empresa_contacto = await db.get(Empresa, __import__("uuid").UUID(res_contacto["empresa_id"]))
    assert empresa_contacto is not None
    assert empresa_contacto.rubro_id == rubro.id


async def test_registrar_baja_es_idempotente(db):
    primera = await outbound_service.registrar_baja(db, correo="Baja@Empresa.BO ")
    segunda = await outbound_service.registrar_baja(db, correo="baja@empresa.bo")
    await db.commit()

    assert primera.id == segunda.id
    total = await db.scalar(
        select(func.count())
        .select_from(Exclusion)
        .where(Exclusion.tipo == "correo", Exclusion.valor == "baja@empresa.bo")
    )
    assert total == 1


async def test_chat_web_historial_agrupa_mensajes(db, evento):
    r1 = await chat_web_service.responder(
        db, mensaje="¿Cuál es el precio?", chat_id=None, ip="10.0.0.1", evento=evento
    )
    r2 = await chat_web_service.responder(
        db, mensaje="¿Dónde es la feria?", chat_id=None, ip="10.0.0.2", evento=evento
    )
    await chat_web_service.responder(
        db,
        mensaje="¿Cómo reservo?",
        chat_id=__import__("uuid").UUID(r1["chat_id"]),
        ip="10.0.0.1",
        evento=evento,
    )

    items = await chat_web_service.historial(db, evento_id=evento.id, limite=10)
    por_id = {item["id"]: item for item in items}
    assert r1["chat_id"] in por_id and r2["chat_id"] in por_id
    assert len(por_id[r1["chat_id"]]["mensajes"]) == 4  # 2 preguntas + 2 respuestas
    assert len(por_id[r2["chat_id"]]["mensajes"]) == 2  # 1 pregunta + 1 respuesta


async def test_ia_llamadas_de_hoy_cuenta_en_sql(db):
    inicial = await ia.llamadas_de_hoy(db)
    db.add(EjecucionAgente(disparador="manual", proveedor="groq", resultado="ok"))
    db.add(
        EjecucionAgente(
            disparador="manual", proveedor="gemini", resultado="error", error="TimeoutError"
        )
    )
    await db.commit()
    assert await ia.llamadas_de_hoy(db) == inicial + 2


def test_secreto_tareas_valido_compara_exacto(monkeypatch):
    from app.core import config

    ajuste = config.get_settings()
    monkeypatch.setattr(ajuste, "secreto_tareas", "secreto-largo-prueba")
    secreto_tareas_valido("secreto-largo-prueba")
    with pytest.raises(APIError) as exc:
        secreto_tareas_valido("otro-secreto")
    assert exc.value.status_code == 403


async def test_obtener_admin_activo_ignora_bloqueados(db):
    bloqueado = Usuario(
        rol=Rol.ADMIN,
        correo="admin-bloqueado@emc.com",
        hash="x",
        whatsapp="+59170000091",
        estado=EstadoUsuario.BLOQUEADO,
    )
    activo = Usuario(
        rol=Rol.ADMIN,
        correo="admin-activo@emc.com",
        hash="x",
        whatsapp="+59170000092",
        estado=EstadoUsuario.ACTIVO,
    )
    db.add_all([bloqueado, activo])
    await db.commit()

    encontrado = await tareas_service._obtener_admin_activo(db)
    assert encontrado is not None
    assert encontrado.estado == EstadoUsuario.ACTIVO
    assert encontrado.id != bloqueado.id


async def test_leer_archivo_bloquea_path_traversal():
    archivo = Archivo(
        nombre="malo.pdf",
        mime="application/pdf",
        tamano=10,
        ruta_privada="../../pyproject.toml",
    )
    with pytest.raises(APIError) as exc:
        await leer_archivo(archivo)
    assert exc.value.codigo == "archivo_no_encontrado"
