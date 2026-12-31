"""Una prueba por cada fila de la tabla de estados de docs/07.

Criterio de aceptación de B1: «todas las transiciones de 07 probadas».
"""

import pytest

from app.core.errors import APIError
from app.models.enums import EstadoStand
from app.modules.reservations.states import (
    TRANSICIONES,
    Actor,
    Disparador,
    buscar_regla,
    validar_transicion,
)

D, B, N, R, V = (
    EstadoStand.DISPONIBLE,
    EstadoStand.BLOQUEADO,
    EstadoStand.NEGOCIACION,
    EstadoStand.RESERVADO,
    EstadoStand.VENDIDO,
)


async def test_la_tabla_cubre_las_diez_filas_del_documento():
    """docs/07 tiene 10 filas; aquí se declaran 13 reglas porque hay dos disparadores dobles."""
    assert len(TRANSICIONES) == 13
    pares = {(r.desde, r.hacia) for r in TRANSICIONES}
    assert pares == {
        (D, B),
        (D, N),
        (B, N),
        (B, D),
        (N, R),
        (N, V),
        (N, B),
        (N, D),
        (R, V),
        (R, D),
        (V, D),
    }


# --- Disponible -------------------------------------------------------------


async def test_disponible_a_bloqueado_por_reserva_web():
    validar_transicion(
        desde=D, hacia=B, disparador=Disparador.CONFIRMAR_RESERVA, actor=Actor.EMPRESA
    )
    validar_transicion(
        desde=D, hacia=B, disparador=Disparador.CONFIRMAR_RESERVA, actor=Actor.CHATBOT
    )


async def test_disponible_a_negociacion_por_venta_del_ejecutivo_y_del_admin():
    validar_transicion(desde=D, hacia=N, disparador=Disparador.INICIAR_VENTA, actor=Actor.EJECUTIVO)
    validar_transicion(desde=D, hacia=N, disparador=Disparador.INICIAR_VENTA, actor=Actor.ADMIN)


async def test_la_empresa_no_puede_iniciar_una_venta():
    with pytest.raises(APIError) as e:
        validar_transicion(
            desde=D, hacia=N, disparador=Disparador.INICIAR_VENTA, actor=Actor.EMPRESA
        )
    assert e.value.status_code == 403


# --- Bloqueado --------------------------------------------------------------


async def test_bloqueado_a_negociacion_por_chatbot_ejecutivo_y_admin():
    for actor in (Actor.CHATBOT, Actor.EJECUTIVO, Actor.ADMIN):
        validar_transicion(desde=B, hacia=N, disparador=Disparador.ELEGIR_PAGO_CHATBOT, actor=actor)
    for actor in (Actor.EJECUTIVO, Actor.ADMIN):
        validar_transicion(desde=B, hacia=N, disparador=Disparador.INICIO_MANUAL, actor=actor)


async def test_bloqueado_a_disponible_por_liberacion_o_cancelacion():
    for disparador in (Disparador.LIBERACION, Disparador.CANCELACION):
        for actor in (Actor.EJECUTIVO, Actor.ADMIN):
            validar_transicion(desde=B, hacia=D, disparador=disparador, actor=actor)


async def test_el_bloqueo_no_vence_por_si_solo():
    """docs/07 y RF-42: no existe ninguna regla de vencimiento desde Bloqueado."""
    assert buscar_regla(B, D, Disparador.VENCIMIENTO) is None
    with pytest.raises(APIError) as e:
        validar_transicion(desde=B, hacia=D, disparador=Disparador.VENCIMIENTO, actor=Actor.SISTEMA)
    assert e.value.status_code == 409


# --- En negociación ---------------------------------------------------------


async def test_negociacion_a_reservado_con_primera_cuota():
    for actor in (Actor.EJECUTIVO, Actor.ADMIN):
        validar_transicion(desde=N, hacia=R, disparador=Disparador.PRIMERA_CUOTA, actor=actor)


async def test_negociacion_a_vendido_con_pago_completo():
    for actor in (Actor.EJECUTIVO, Actor.ADMIN):
        validar_transicion(desde=N, hacia=V, disparador=Disparador.PAGO_COMPLETO, actor=actor)


async def test_negociacion_vencida_vuelve_a_bloqueado_y_solo_lo_hace_el_sistema():
    validar_transicion(desde=N, hacia=B, disparador=Disparador.VENCIMIENTO, actor=Actor.SISTEMA)
    for actor in (Actor.EJECUTIVO, Actor.ADMIN, Actor.EMPRESA):
        with pytest.raises(APIError) as e:
            validar_transicion(desde=N, hacia=B, disparador=Disparador.VENCIMIENTO, actor=actor)
        assert e.value.status_code == 403


async def test_negociacion_cancelada_vuelve_a_disponible():
    for actor in (Actor.EJECUTIVO, Actor.ADMIN):
        validar_transicion(desde=N, hacia=D, disparador=Disparador.CANCELACION, actor=actor)


# --- Reservado y Vendido ----------------------------------------------------


async def test_reservado_a_vendido_con_pago_del_saldo():
    for actor in (Actor.EJECUTIVO, Actor.ADMIN):
        validar_transicion(desde=R, hacia=V, disparador=Disparador.PAGO_SALDO, actor=actor)


async def test_reservado_y_vendido_a_disponible_solo_el_admin_y_con_motivo():
    for desde in (R, V):
        validar_transicion(
            desde=desde,
            hacia=D,
            disparador=Disparador.CANCELACION_CON_DEVOLUCION,
            actor=Actor.ADMIN,
            motivo="Devolución acordada con la empresa",
        )
        # Sin motivo no se permite
        with pytest.raises(APIError) as e:
            validar_transicion(
                desde=desde,
                hacia=D,
                disparador=Disparador.CANCELACION_CON_DEVOLUCION,
                actor=Actor.ADMIN,
            )
        assert e.value.status_code == 422
        # El ejecutivo nunca cancela una venta con pagos
        with pytest.raises(APIError) as e:
            validar_transicion(
                desde=desde,
                hacia=D,
                disparador=Disparador.CANCELACION_CON_DEVOLUCION,
                actor=Actor.EJECUTIVO,
                motivo="motivo",
            )
        assert e.value.status_code == 403


# --- Transiciones que el documento prohíbe ----------------------------------


@pytest.mark.parametrize(
    "desde,hacia",
    [
        (D, R),
        (D, V),
        (B, R),
        (B, V),
        (R, N),
        (V, N),
        (V, B),
        (R, B),
    ],
)
async def test_transiciones_inexistentes_se_rechazan_con_409(desde, hacia):
    with pytest.raises(APIError) as e:
        validar_transicion(
            desde=desde, hacia=hacia, disparador=Disparador.INICIO_MANUAL, actor=Actor.ADMIN
        )
    assert e.value.status_code == 409
    assert e.value.codigo == "transicion_no_permitida"


async def test_el_error_indica_las_transiciones_posibles():
    with pytest.raises(APIError) as e:
        validar_transicion(desde=V, hacia=D, disparador=Disparador.LIBERACION, actor=Actor.ADMIN)
    assert "transiciones_posibles" in e.value.detalles
