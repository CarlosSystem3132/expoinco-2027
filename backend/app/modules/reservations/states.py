"""Máquina de estados del stand, transcrita de docs/07 «Estados del stand».

La tabla de docs/07 se declara aquí como datos, de modo que cada fila del documento
corresponde a una regla comprobable. Si docs/07 cambia, cambia esta tabla y sus pruebas.

| Desde | Disparador | Actor | Hacia |
|---|---|---|---|
| Disponible | Confirmar reserva web o ChatBot | Empresa, ChatBot | Bloqueado |
| Disponible | Iniciar venta | Ejecutivo, Admin | En negociación |
| Bloqueado | Elegir pago en el ChatBot o inicio manual | ChatBot, Ejecutivo, Admin | En negociación |
| Bloqueado | Liberación o cancelación | Ejecutivo, Admin | Disponible |
| En negociación | Primera cuota | Ejecutivo, Admin | Reservado |
| En negociación | Pago completo | Ejecutivo, Admin | Vendido |
| En negociación | Vence | Sistema | Bloqueado |
| En negociación | Cancela | Ejecutivo, Admin | Disponible |
| Reservado | Pago del saldo | Ejecutivo, Admin | Vendido |
| Reservado, Vendido | Cancelación con motivo y devolución | Admin | Disponible |
"""

import enum
from dataclasses import dataclass

from app.core.errors import APIError, error_prohibido
from app.models.enums import EstadoStand


class Actor(enum.StrEnum):
    """Quién provoca el cambio. «Sistema» es la tarea programada de vencimientos."""

    EMPRESA = "empresa"
    CHATBOT = "chatbot"
    EJECUTIVO = "ejecutivo"
    ADMIN = "admin"
    SISTEMA = "sistema"


class Disparador(enum.StrEnum):
    CONFIRMAR_RESERVA = "confirmar_reserva"
    INICIAR_VENTA = "iniciar_venta"
    ELEGIR_PAGO_CHATBOT = "elegir_pago_chatbot"
    INICIO_MANUAL = "inicio_manual"
    LIBERACION = "liberacion"
    CANCELACION = "cancelacion"
    PRIMERA_CUOTA = "primera_cuota"
    PAGO_COMPLETO = "pago_completo"
    VENCIMIENTO = "vencimiento"
    PAGO_SALDO = "pago_saldo"
    CANCELACION_CON_DEVOLUCION = "cancelacion_con_devolucion"


@dataclass(frozen=True)
class ReglaTransicion:
    desde: EstadoStand
    hacia: EstadoStand
    disparador: Disparador
    actores: frozenset[Actor]
    requiere_motivo: bool = False
    descripcion: str = ""


def _r(desde, hacia, disparador, actores, requiere_motivo=False, descripcion=""):
    return ReglaTransicion(
        desde, hacia, disparador, frozenset(actores), requiere_motivo, descripcion
    )


D, B, N, R, V = (
    EstadoStand.DISPONIBLE,
    EstadoStand.BLOQUEADO,
    EstadoStand.NEGOCIACION,
    EstadoStand.RESERVADO,
    EstadoStand.VENDIDO,
)

#: Las diez filas de docs/07, sin añadir ni quitar ninguna.
TRANSICIONES: tuple[ReglaTransicion, ...] = (
    _r(
        D,
        B,
        Disparador.CONFIRMAR_RESERVA,
        {Actor.EMPRESA, Actor.CHATBOT},
        descripcion="Confirmar reserva web o ChatBot",
    ),
    _r(D, N, Disparador.INICIAR_VENTA, {Actor.EJECUTIVO, Actor.ADMIN}, descripcion="Iniciar venta"),
    _r(
        B,
        N,
        Disparador.ELEGIR_PAGO_CHATBOT,
        {Actor.CHATBOT, Actor.EJECUTIVO, Actor.ADMIN},
        descripcion="Elegir pago en el ChatBot",
    ),
    _r(
        B,
        N,
        Disparador.INICIO_MANUAL,
        {Actor.EJECUTIVO, Actor.ADMIN},
        descripcion="Inicio manual de la venta",
    ),
    _r(
        B,
        D,
        Disparador.LIBERACION,
        {Actor.EJECUTIVO, Actor.ADMIN},
        descripcion="Liberación del bloqueo",
    ),
    _r(
        B,
        D,
        Disparador.CANCELACION,
        {Actor.EJECUTIVO, Actor.ADMIN},
        descripcion="Cancelación del bloqueo",
    ),
    _r(
        N,
        R,
        Disparador.PRIMERA_CUOTA,
        {Actor.EJECUTIVO, Actor.ADMIN},
        descripcion="Primera cuota pagada",
    ),
    _r(N, V, Disparador.PAGO_COMPLETO, {Actor.EJECUTIVO, Actor.ADMIN}, descripcion="Pago completo"),
    _r(
        N,
        B,
        Disparador.VENCIMIENTO,
        {Actor.SISTEMA},
        descripcion="La negociación venció y vuelve a Bloqueado",
    ),
    _r(
        N,
        D,
        Disparador.CANCELACION,
        {Actor.EJECUTIVO, Actor.ADMIN},
        descripcion="Cancelación de la negociación",
    ),
    _r(R, V, Disparador.PAGO_SALDO, {Actor.EJECUTIVO, Actor.ADMIN}, descripcion="Pago del saldo"),
    _r(
        R,
        D,
        Disparador.CANCELACION_CON_DEVOLUCION,
        {Actor.ADMIN},
        requiere_motivo=True,
        descripcion="Cancelación con motivo y devolución",
    ),
    _r(
        V,
        D,
        Disparador.CANCELACION_CON_DEVOLUCION,
        {Actor.ADMIN},
        requiere_motivo=True,
        descripcion="Cancelación con motivo y devolución",
    ),
)


def buscar_regla(
    desde: EstadoStand, hacia: EstadoStand, disparador: Disparador
) -> ReglaTransicion | None:
    for regla in TRANSICIONES:
        if regla.desde == desde and regla.hacia == hacia and regla.disparador == disparador:
            return regla
    return None


def transiciones_desde(desde: EstadoStand) -> list[ReglaTransicion]:
    return [r for r in TRANSICIONES if r.desde == desde]


def validar_transicion(
    *,
    desde: EstadoStand,
    hacia: EstadoStand,
    disparador: Disparador,
    actor: Actor,
    motivo: str | None = None,
) -> ReglaTransicion:
    """Comprueba que el cambio esté permitido por docs/07. Devuelve la regla aplicada.

    - 409 si la transición no existe para ese estado de origen.
    - 403 si existe pero el actor no está autorizado.
    - 422 si falta el motivo obligatorio.
    """
    regla = buscar_regla(desde, hacia, disparador)

    if regla is None:
        permitidas = [f"{r.disparador.value} -> {r.hacia.value}" for r in transiciones_desde(desde)]
        raise APIError(
            "transicion_no_permitida",
            f"Un stand en «{desde.value}» no puede pasar a «{hacia.value}» por "
            f"«{disparador.value}».",
            409,
            {"estado_actual": desde.value, "transiciones_posibles": permitidas},
        )

    if actor not in regla.actores:
        raise error_prohibido(
            f"El actor «{actor.value}» no puede ejecutar «{disparador.value}». "
            f"Permitidos: {', '.join(sorted(a.value for a in regla.actores))}."
        )

    if regla.requiere_motivo and not (motivo or "").strip():
        raise APIError(
            "motivo_obligatorio",
            "Esta operación exige un motivo.",
            422,
            {"disparador": disparador.value},
        )

    return regla
