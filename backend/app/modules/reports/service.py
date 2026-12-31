"""Indicadores del inicio y reportes exportables (RF-01, RF-12, RF-23).

docs/03 «Inicio»: stands disponibles, % vendidos, número de ventas, anticipos, monto
total, embudo de seguimiento, carga por ejecutivo y alertas con contador.

docs/03 «Reportes»: ocupación, ventas y cobros, embudo, desempeño; exportar. El ejecutivo
tiene «Mis reportes»: ocupación general, oportunidades por etapa, ventas, progreso y
exportación CSV.
"""

import csv
import io
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import error_prohibido
from app.models.catalogo import Stand
from app.models.documentos import Envio
from app.models.empresas import Empresa, Seguimiento
from app.models.enums import (
    EstadoEmpresa,
    EstadoEnvio,
    EstadoStand,
    EstadoUsuario,
    FaseOperacion,
    Rol,
)
from app.models.evento import Evento
from app.models.operaciones import Operacion, Pago
from app.models.usuarios import Usuario


async def indicadores_inicio(db: AsyncSession, *, evento: Evento) -> dict:
    """RF-01: indicadores, embudo, carga por ejecutivo y alertas con contador."""
    stands = (
        await db.scalars(
            select(Stand).where(Stand.evento_id == evento.id, Stand.habilitado.is_(True))
        )
    ).all()
    total_stands = len(stands)
    disponibles = sum(1 for s in stands if s.estado == EstadoStand.DISPONIBLE)
    vendidos = sum(1 for s in stands if s.estado == EstadoStand.VENDIDO)
    reservados = sum(1 for s in stands if s.estado == EstadoStand.RESERVADO)
    ocupados = sum(
        1
        for s in stands
        if s.estado
        in (
            EstadoStand.BLOQUEADO,
            EstadoStand.NEGOCIACION,
            EstadoStand.RESERVADO,
            EstadoStand.VENDIDO,
        )
    )

    operaciones = (
        await db.scalars(select(Operacion).where(Operacion.evento_id == evento.id))
    ).all()
    ventas = [o for o in operaciones if o.fase == FaseOperacion.VENTA]
    monto_total = sum((Decimal(o.total) for o in ventas), Decimal("0.00"))
    pagos = (await db.scalars(select(Pago).where(Pago.anulado.is_(False)))).all()
    anticipos = sum((Decimal(p.monto_usd) for p in pagos), Decimal("0.00"))

    # Embudo de seguimiento: cada empresa activa cuenta en su etapa más avanzada.
    empresas = (
        await db.scalars(
            select(Empresa).where(
                Empresa.evento_id == evento.id, Empresa.estado == EstadoEmpresa.ACTIVA
            )
        )
    ).all()
    operaciones_por_empresa: dict[uuid.UUID, set] = {}
    for o in operaciones:
        operaciones_por_empresa.setdefault(o.empresa_id, set()).add(o.fase)
    con_seguimiento = set(
        (
            await db.scalars(
                select(Seguimiento.empresa_id).where(Seguimiento.oculto.is_(False)).distinct()
            )
        ).all()
    )
    embudo = {
        "sin_seguimiento": 0,
        "con_seguimiento": 0,
        "en_negociacion": 0,
        "reservadas": 0,
        "vendidas": 0,
    }
    for empresa in empresas:
        fases = operaciones_por_empresa.get(empresa.id, set())
        if FaseOperacion.VENTA in fases:
            embudo["vendidas"] += 1
        elif FaseOperacion.RESERVA in fases:
            embudo["reservadas"] += 1
        elif FaseOperacion.NEGOCIACION in fases:
            embudo["en_negociacion"] += 1
        elif empresa.id in con_seguimiento:
            embudo["con_seguimiento"] += 1
        else:
            embudo["sin_seguimiento"] += 1

    # Carga por ejecutivo: empresas activas y ventas cerradas.
    ejecutivos = (
        await db.scalars(
            select(Usuario).where(
                Usuario.rol == Rol.EJECUTIVO, Usuario.estado == EstadoUsuario.ACTIVO
            )
        )
    ).all()
    carga = []
    for ejecutivo in ejecutivos:
        cuantas = sum(1 for e in empresas if e.propietario_id == ejecutivo.id)
        ventas_suyas = [o for o in ventas if o.ejecutivo_id == ejecutivo.id]
        monto = sum((Decimal(o.total) for o in ventas_suyas), Decimal("0.00"))
        carga.append(
            {
                "ejecutivo_id": str(ejecutivo.id),
                "nombre": ejecutivo.nombre or ejecutivo.correo,
                "empresas_activas": cuantas,
                "ventas_cerradas": len(ventas_suyas),
                "monto_vendido": str(monto),
                "meta_ventas": ejecutivo.meta_ventas,
                "meta_monto": str(ejecutivo.meta_monto)
                if ejecutivo.meta_monto is not None
                else None,
            }
        )

    alertas = await alertas_inicio(db, evento=evento)
    return {
        "stands": {
            "total": total_stands,
            "disponibles": disponibles,
            "bloqueados": sum(1 for s in stands if s.estado == EstadoStand.BLOQUEADO),
            "en_negociacion": sum(1 for s in stands if s.estado == EstadoStand.NEGOCIACION),
            "reservados": reservados,
            "vendidos": vendidos,
            "ocupacion_pct": round(ocupados * 100 / total_stands, 1) if total_stands else 0.0,
            "porcentaje_vendidos": round(vendidos * 100 / total_stands, 1) if total_stands else 0.0,
        },
        "ventas": {
            "numero": len(ventas),
            "monto_total": str(monto_total),
            "anticipos_cobrados": str(anticipos),
        },
        "embudo_seguimiento": embudo,
        "carga_por_ejecutivo": carga,
        "alertas": alertas,
    }


async def alertas_inicio(db: AsyncSession, *, evento: Evento) -> list[dict]:
    """Alertas con contador; el clic abre el recurso (docs/03 «Inicio»)."""
    from app.modules.reservations.pagos_service import saldo_de_operacion

    hace_24h = datetime.now(UTC) - timedelta(hours=24)
    ventas_nuevas = int(
        await db.scalar(
            select(func.count())
            .select_from(Operacion)
            .where(Operacion.evento_id == evento.id, Operacion.creado_en >= hace_24h)
        )
        or 0
    )
    tareas_atrasadas = int(
        await db.scalar(
            select(func.count()).select_from(Envio).where(Envio.estado == EstadoEnvio.FALLIDO)
        )
        or 0
    )
    cuenta_con_error = tareas_atrasadas > 0
    sin_asignar = int(
        await db.scalar(
            select(func.count())
            .select_from(Empresa)
            .where(
                Empresa.evento_id == evento.id,
                Empresa.estado == EstadoEmpresa.ACTIVA,
                Empresa.propietario_id.is_(None),
            )
        )
        or 0
    )
    cuotas_vencidas = 0
    for operacion in (
        await db.scalars(
            select(Operacion).where(
                Operacion.evento_id == evento.id, Operacion.fase == FaseOperacion.RESERVA
            )
        )
    ).all():
        saldo = await saldo_de_operacion(db, operacion=operacion, evento=evento)
        if saldo["saldo_vencido"]:
            cuotas_vencidas += 1

    return [
        {"tipo": "venta_nueva", "contador": ventas_nuevas, "recurso": "operaciones"},
        {"tipo": "tarea_automatica_atrasada", "contador": tareas_atrasadas, "recurso": "envios"},
        {
            "tipo": "cuenta_envio_con_error",
            "contador": 1 if cuenta_con_error else 0,
            "recurso": "cuenta-correo",
        },
        {"tipo": "cuota_vencida", "contador": cuotas_vencidas, "recurso": "operaciones"},
        {
            "tipo": "empresa_sin_asignar",
            "contador": sin_asignar,
            "recurso": "empresas?sin_asignar=true",
        },
    ]


# ----------------------------------------------------------------------- reportes


async def reporte_ocupacion(db: AsyncSession, *, evento: Evento) -> dict:
    stands = (
        await db.scalars(
            select(Stand).where(Stand.evento_id == evento.id, Stand.habilitado.is_(True))
        )
    ).all()
    por_sector: dict[str, dict] = {}
    for stand in stands:
        sector = por_sector.setdefault(
            stand.sector, {"sector": stand.sector, "total": 0, "ocupados": 0, "vendidos": 0}
        )
        sector["total"] += 1
        if stand.estado != EstadoStand.DISPONIBLE:
            sector["ocupados"] += 1
        if stand.estado == EstadoStand.VENDIDO:
            sector["vendidos"] += 1
    total = len(stands)
    ocupados = sum(1 for s in stands if s.estado != EstadoStand.DISPONIBLE)
    return {
        "total_stands": total,
        "ocupados": ocupados,
        "disponibles": total - ocupados,
        "ocupacion_pct": round(ocupados * 100 / total, 1) if total else 0.0,
        "por_sector": sorted(por_sector.values(), key=lambda s: s["sector"]),
    }


async def reporte_ventas_cobros(db: AsyncSession, *, evento: Evento) -> dict:
    operaciones = (
        await db.scalars(select(Operacion).where(Operacion.evento_id == evento.id))
    ).all()
    ventas = [o for o in operaciones if o.fase == FaseOperacion.VENTA]
    por_mes: dict[str, dict] = {}
    for venta in ventas:
        clave = venta.creado_en.strftime("%Y-%m")
        mes = por_mes.setdefault(clave, {"mes": clave, "ventas": 0, "monto": Decimal("0.00")})
        mes["ventas"] += 1
        mes["monto"] += Decimal(venta.total)
    pagos = (await db.scalars(select(Pago).where(Pago.anulado.is_(False)))).all()
    conciliados = sum(
        (Decimal(p.monto_usd) for p in pagos if p.conciliacion.value == "conciliado"),
        Decimal("0.00"),
    )
    pendientes = sum(
        (Decimal(p.monto_usd) for p in pagos if p.conciliacion.value == "pendiente"),
        Decimal("0.00"),
    )
    observados = sum(
        (Decimal(p.monto_usd) for p in pagos if p.conciliacion.value == "observado"),
        Decimal("0.00"),
    )
    saldos = Decimal("0.00")
    from app.modules.reservations.pagos_service import total_pagado

    for operacion in operaciones:
        if operacion.fase in (
            FaseOperacion.RESERVA,
            FaseOperacion.VENTA,
            FaseOperacion.NEGOCIACION,
        ):
            pagado = await total_pagado(db, operacion_id=operacion.id)
            saldos += max(Decimal(operacion.total) - pagado, Decimal("0.00"))
    return {
        "ventas_por_mes": [
            {"mes": m["mes"], "ventas": m["ventas"], "monto": str(m["monto"])}
            for m in sorted(por_mes.values(), key=lambda m: m["mes"])
        ],
        "cobrado": {
            "conciliado": str(conciliados),
            "pendiente_conciliar": str(pendientes),
            "observado": str(observados),
        },
        "saldos_por_cobrar": str(saldos),
    }


async def reporte_embudo(db: AsyncSession, *, evento: Evento) -> dict:
    datos = await indicadores_inicio(db, evento=evento)
    return {"embudo_seguimiento": datos["embudo_seguimiento"]}


async def reporte_desempeno(db: AsyncSession, *, evento: Evento) -> dict:
    datos = await indicadores_inicio(db, evento=evento)
    return {"carga_por_ejecutivo": datos["carga_por_ejecutivo"]}


async def mis_reportes(db: AsyncSession, *, usuario: Usuario, evento: Evento) -> dict:
    """RF-23 «Mis reportes»: ocupación general, oportunidades, ventas y progreso del ejecutivo."""
    ocupacion = await reporte_ocupacion(db, evento=evento)
    datos = await indicadores_inicio(db, evento=evento)
    propio = next(
        (c for c in datos["carga_por_ejecutivo"] if c["ejecutivo_id"] == str(usuario.id)), None
    )
    ventas = (
        await db.scalars(
            select(Operacion).where(
                Operacion.evento_id == evento.id,
                Operacion.ejecutivo_id == usuario.id,
                Operacion.fase == FaseOperacion.VENTA,
            )
        )
    ).all()
    oportunidades = {}
    for fase in (FaseOperacion.BLOQUEO, FaseOperacion.NEGOCIACION, FaseOperacion.RESERVA):
        cuantas = int(
            await db.scalar(
                select(func.count())
                .select_from(Operacion)
                .where(
                    Operacion.evento_id == evento.id,
                    Operacion.ejecutivo_id == usuario.id,
                    Operacion.fase == fase,
                )
            )
            or 0
        )
        oportunidades[fase.value] = cuantas
    return {
        "ocupacion_general": {
            "ocupacion_pct": ocupacion["ocupacion_pct"],
            "disponibles": ocupacion["disponibles"],
            "total_stands": ocupacion["total_stands"],
        },
        "oportunidades_por_etapa": oportunidades,
        "ventas": {
            "numero": len(ventas),
            "monto_total": str(sum((Decimal(o.total) for o in ventas), Decimal("0.00"))),
        },
        "progreso": propio,
        "meta_ventas": usuario.meta_ventas,
        "meta_monto": str(usuario.meta_monto) if usuario.meta_monto is not None else None,
    }


# ------------------------------------------------------------------- exportaciones


def _csv_de(encabezados: list[str], filas: list[list]) -> str:
    salida = io.StringIO()
    escritor = csv.writer(salida)
    escritor.writerow(encabezados)
    escritor.writerows(filas)
    return salida.getvalue()


async def exportar_reporte(db: AsyncSession, *, evento: Evento, tipo: str, usuario: Usuario) -> str:
    """Exportación CSV de los reportes; el ejecutivo solo exporta lo suyo (RF-12, RF-23)."""
    if tipo == "ocupacion":
        datos = await reporte_ocupacion(db, evento=evento)
        return _csv_de(
            ["sector", "total", "ocupados", "vendidos"],
            [[s["sector"], s["total"], s["ocupados"], s["vendidos"]] for s in datos["por_sector"]],
        )
    if tipo == "ventas":
        datos = await reporte_ventas_cobros(db, evento=evento)
        return _csv_de(
            ["mes", "ventas", "monto"],
            [[m["mes"], m["ventas"], m["monto"]] for m in datos["ventas_por_mes"]],
        )
    if tipo == "cobros":
        datos = await reporte_ventas_cobros(db, evento=evento)
        return _csv_de(
            ["concepto", "monto_usd"],
            [[k, v] for k, v in datos["cobrado"].items()]
            + [["saldos_por_cobrar", datos["saldos_por_cobrar"]]],
        )
    if tipo == "embudo":
        datos = await reporte_embudo(db, evento=evento)
        return _csv_de(
            ["etapa", "empresas"], [[k, v] for k, v in datos["embudo_seguimiento"].items()]
        )
    if tipo == "desempeno":
        datos = await reporte_desempeno(db, evento=evento)
        return _csv_de(
            [
                "ejecutivo",
                "empresas_activas",
                "ventas_cerradas",
                "monto_vendido",
                "meta_ventas",
                "meta_monto",
            ],
            [
                [
                    c["nombre"],
                    c["empresas_activas"],
                    c["ventas_cerradas"],
                    c["monto_vendido"],
                    c["meta_ventas"] or "",
                    c["meta_monto"] or "",
                ]
                for c in datos["carga_por_ejecutivo"]
            ],
        )
    if tipo == "mis-ventas":
        if usuario.rol != Rol.EJECUTIVO:
            raise error_prohibido("Este reporte es del ejecutivo sobre su cartera.")
        ventas = (
            await db.scalars(
                select(Operacion).where(
                    Operacion.evento_id == evento.id,
                    Operacion.ejecutivo_id == usuario.id,
                )
            )
        ).all()
        return _csv_de(
            ["codigo", "fase", "total", "fecha"],
            [[o.codigo, o.fase.value, str(o.total), o.creado_en.isoformat()] for o in ventas],
        )
    from app.core.errors import APIError

    raise APIError(
        "reporte_desconocido",
        "Los reportes son: ocupacion, ventas, cobros, embudo, desempeno o mis-ventas.",
        422,
    )
