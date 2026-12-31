"""Tareas programadas: repetibles sin duplicar, bloqueos que no vencen (RF-28, docs/06)."""

from datetime import timedelta
from decimal import Decimal

from sqlalchemy import func, select

from app.core.security import ahora
from app.models.documentos import Envio
from app.models.enums import EstadoEnvio, EstadoStand, Origen
from app.models.usuarios import Notificacion
from app.modules.companies import schemas as empresas_schemas
from app.modules.companies import service as empresas_service
from app.modules.reservations import schemas, service
from app.modules.reservations.states import Actor
from tests.conftest import crear_empresa


async def _negociacion_por_vencer(db, evento, stands, admin, ejecutivo, n=1):
    empresa = await empresas_service.crear_empresa(
        db,
        datos=empresas_schemas.PeticionCrearEmpresa(
            razon_social=f"Constructora Tarea {n}",
            correo=f"tarea{n}@empresa.com",
            whatsapp=f"+591{74000000 + n}",
            pais="Bolivia",
            ejecutivo_id=ejecutivo.id,
        ),
        evento=evento,
        actor=admin,
    )
    operacion = await service.iniciar_negociacion(
        db,
        datos=schemas.PeticionIniciarNegociacion(
            empresa_id=empresa.id,
            stands=[schemas.LineaStand(stand_id=stands[n - 1].id)],
            origen=Origen.LOCAL,
            forma_pago="2_cuotas",
        ),
        evento=evento,
        usuario=ejecutivo,
    )
    return empresa, operacion


async def test_tareas_del_minuto_son_repetibles_sin_duplicar(
    cliente, db, evento, stands, ejecutivo, admin
):
    """Criterio de B5: «tareas repetibles sin duplicar»."""
    from app.modules.internal import tareas_service

    _, operacion = await _negociacion_por_vencer(db, evento, stands, admin, ejecutivo, 1)
    # Vence en 12 horas: entra en la ventana del aviso de 24 h.
    operacion.vence_en = ahora() + timedelta(hours=12)
    await db.commit()

    primera = await tareas_service.tareas_del_minuto(db, evento=evento)
    assert primera["negociaciones_avisadas"] == 1
    assert primera["negociaciones_vencidas"] == 0

    # Repetir la tarea no duplica el aviso ni los vencimientos.
    segunda = await tareas_service.tareas_del_minuto(db, evento=evento)
    assert segunda["negociaciones_avisadas"] == 0, "el aviso no se duplica"
    avisos = await db.scalar(
        select(func.count())
        .select_from(Notificacion)
        .where(Notificacion.tipo == "aviso_vencimiento")
    )
    assert avisos == 1


async def test_vencimiento_de_negociacion_vuelve_a_bloqueado_y_repetible(
    db, evento, stands, ejecutivo, admin
):
    _, operacion = await _negociacion_por_vencer(db, evento, stands, admin, ejecutivo, 2)
    operacion.vence_en = ahora() - timedelta(hours=1)
    await db.commit()

    assert await service.vencer_negociaciones(db) == 1
    await db.refresh(stands[1])
    assert stands[1].estado == EstadoStand.BLOQUEADO, "vuelve a Bloqueado, no a Disponible"
    assert await service.vencer_negociaciones(db) == 0, "repetible sin duplicar"


async def test_los_bloqueos_no_vencen_nunca(db, evento, stands, ejecutivo, admin):
    """RF-28: vencimientos automáticos de negociaciones; los bloqueos no vencen."""
    empresa = await crear_empresa(db, evento, 50)
    operacion = await service.confirmar_reserva(
        db,
        datos=schemas.PeticionConfirmarReserva(
            empresa_id=empresa.id,
            stands=[schemas.LineaStand(stand_id=stands[2].id)],
            origen=Origen.WEB,
        ),
        evento=evento,
        actor=Actor.EMPRESA,
    )
    operacion.creado_en = ahora() - timedelta(days=300)
    await db.commit()
    assert await service.vencer_negociaciones(db) == 0
    await db.refresh(stands[2])
    assert stands[2].estado == EstadoStand.BLOQUEADO


async def test_cola_de_correo_procesada_y_aviso_de_error(db, evento, admin, monkeypatch):
    """La tarea del minuto reintenta la cola y avisa al Admin si hay errores (docs/06)."""
    from app.modules.internal import tareas_service

    envio = Envio(
        evento_id=evento.id,
        empresa_id=None,
        tipo="documento",
        destinatario="alguien@empresa.com",
        estado=EstadoEnvio.EN_COLA,
        intentos=0,
    )
    db.add(envio)
    fallido = Envio(
        evento_id=evento.id,
        empresa_id=None,
        tipo="documento",
        destinatario="otro@empresa.com",
        estado=EstadoEnvio.FALLIDO,
        intentos=3,
        error="relay_caido",
    )
    db.add(fallido)
    await db.commit()

    resultado = await tareas_service.procesar_cola_de_correo(db)
    assert resultado["procesados"] == 1
    assert resultado["enviados"] == 1, "en pruebas el envío es simulado y con éxito"
    assert resultado["aviso_cuenta"] is True, "hay un fallido: se avisa al Admin"

    # Repetir: el aviso no se duplica en el mismo día.
    otra_vez = await tareas_service.procesar_cola_de_correo(db)
    assert otra_vez["aviso_cuenta"] is False


async def test_tareas_diarias_cuotas_sin_asignar_y_respaldo(db, evento, stands, ejecutivo, admin):
    """Cuotas vencidas, empresas sin asignar, respaldo con retención y agente (docs/06)."""
    from app.modules.internal import tareas_service

    # Empresa sin asignar y una reserva con saldo vencido.
    await crear_empresa(db, evento, 51)
    _, operacion = await _negociacion_por_vencer(db, evento, stands, admin, ejecutivo, 3)
    from app.modules.reservations import pagos_schemas, pagos_service

    await pagos_service.registrar_pago(
        db,
        operacion_id=operacion.id,
        datos=pagos_schemas.PeticionRegistrarPago(
            monto=Decimal("441.00"), numero_transaccion="TX-DIARIA-1"
        ),
        actor=ejecutivo,
        evento=evento,
    )
    # El evento pasa a estar a menos de 15 días: el saldo queda vencido.
    evento.fecha_inicio = (ahora() + timedelta(days=5)).date()
    await db.commit()

    resultado = await tareas_service.tareas_diarias(db, evento=evento)
    assert resultado["sin_asignar"] == 1
    assert resultado["alerta_creada"] is True
    assert resultado["alertas_de_cuota"] >= 1, "saldo vencido: alerta al Admin y al ejecutivo"
    assert resultado["respaldo"]["nombre"].endswith(".xlsx")
    assert "propuestas_generadas" in resultado["agente_admin"]

    # Repetir la tarea diaria no duplica las alertas del día.
    repetida = await tareas_service.tareas_diarias(db, evento=evento)
    assert repetida["alerta_creada"] is False
    assert repetida["alertas_de_cuota"] == 0


async def test_las_tareas_internas_exigen_secreto(cliente, db, evento):
    sin = await cliente.post("/v1/internal/minuto")
    assert sin.status_code == 403
    con = await cliente.post(
        "/v1/internal/minuto", headers={"X-Secreto-Tareas": "secreto-tareas-de-pruebas"}
    )
    assert con.status_code == 200
    assert "negociaciones_vencidas" in con.json()
    diario = await cliente.post(
        "/v1/internal/diario", headers={"X-Secreto-Tareas": "secreto-tareas-de-pruebas"}
    )
    assert diario.status_code == 200
    assert "respaldo" in diario.json()
