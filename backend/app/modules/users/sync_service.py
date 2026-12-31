"""Sincronización de la app del ejecutivo (RF-33, docs/06 «Sincronización»).

La app consulta `/sync?desde=` cada 30 s en primer plano y al recibir un mensaje. Devuelve
solo lo que cambió desde la fecha indicada: su cartera, sus operaciones, su perfil IA, sus
notificaciones y los catálogos oficiales. El ocupado/libre del plano es visible para todos,
sin datos del cliente (docs/07).
"""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.catalogo import Conocimiento, CuentaPago, Paquete, Stand
from app.models.empresas import Empresa
from app.models.enums import EstadoEmpresa, EstadoUsuario
from app.models.evento import Evento
from app.models.usuarios import Notificacion, Usuario
from app.modules.reservations import service as reservas_service
from app.modules.stands import service as stands_service


def _fecha(valor: datetime | None) -> datetime | None:
    if valor is not None and valor.tzinfo is None:
        valor = valor.replace(tzinfo=UTC)
    return valor


async def sincronizar(
    db: AsyncSession, *, usuario: Usuario, evento: Evento, desde: datetime | None
) -> dict:
    if usuario.estado != EstadoUsuario.ACTIVO:
        from app.core.errors import error_no_autenticado

        raise error_no_autenticado("La cuenta no está activa.")

    desde = _fecha(desde)
    ahora = datetime.now(UTC)

    def _posterior(entidad) -> bool:
        if desde is None:
            return True
        actualizado = _fecha(getattr(entidad, "actualizado_en", None))
        return actualizado is not None and actualizado > desde

    empresas = [
        {
            "id": str(e.id),
            "razon_social": e.razon_social,
            "correo": e.correo,
            "whatsapp": e.whatsapp,
            "estado": e.estado.value,
            "actualizado_en": e.actualizado_en,
        }
        for e in (
            await db.scalars(
                select(Empresa).where(
                    Empresa.evento_id == evento.id,
                    Empresa.propietario_id == usuario.id,
                    Empresa.estado == EstadoEmpresa.ACTIVA,
                )
            )
        ).all()
        if _posterior(e)
    ]

    operaciones = []
    from app.models.operaciones import Operacion

    for o in (
        await db.scalars(
            select(Operacion)
            .where(Operacion.evento_id == evento.id, Operacion.ejecutivo_id == usuario.id)
            .order_by(Operacion.creado_en.desc())
            .limit(200)
        )
    ).all():
        if not _posterior(o):
            continue
        saldo = await reservas_service.repository.buscar_operacion(db, o.id)
        operaciones.append(
            {
                "id": str(o.id),
                "codigo": o.codigo,
                "empresa_id": str(o.empresa_id),
                "fase": o.fase.value,
                "total": str(o.total),
                "vence_en": o.vence_en,
                "actualizado_en": o.actualizado_en,
                "stands": [
                    str(linea.stand_id) for linea in (saldo.stands if saldo else []) if linea.activo
                ],
            }
        )

    notificaciones = [
        {
            "id": str(n.id),
            "tipo": n.tipo,
            "titulo": n.titulo,
            "detalle": n.detalle,
            "leida": n.leida,
            "creado_en": n.creado_en,
        }
        for n in (
            await db.scalars(
                select(Notificacion)
                .where(Notificacion.usuario_id == usuario.id)
                .order_by(Notificacion.creado_en.desc())
                .limit(100)
            )
        ).all()
        if _posterior(n)
    ]

    import json as _json

    from app.modules.llm_router import service as ia_service

    perfil = [
        {
            "tipo": p.tipo,
            "contenido": _json.loads(p.contenido or "{}"),
            "estado": p.estado,
            "version": p.version,
        }
        for p in await ia_service.ver_perfil(db, usuario=usuario)
    ]

    # El plano: ocupado/libre para todos, sin datos del cliente (docs/07).
    stands = (
        await db.scalars(select(Stand).where(Stand.evento_id == evento.id).order_by(Stand.numero))
    ).all()
    retenidos = await reservas_service.stands_retenidos(db, evento_id=evento.id)
    plano = [
        {
            "id": str(s.id),
            "codigo": s.codigo,
            "sector": s.sector,
            "estado_web": stands_service.estado_web(s, retenido=s.id in retenidos),
        }
        for s in stands
        if s.habilitado
    ]

    paquetes = [
        {"id": str(p.id), "nombre": p.nombre, "precio": str(p.precio), "activo": p.activo}
        for p in (
            await db.scalars(
                select(Paquete).where(Paquete.evento_id == evento.id).order_by(Paquete.orden)
            )
        ).all()
    ]

    cuentas = [
        {
            "id": str(c.id),
            "banco": c.banco,
            "titular": c.titular,
            "numero": c.numero,
            "tipo": c.tipo_cuenta,
            "moneda": c.moneda,
            "instrucciones": c.instrucciones,
        }
        for c in (
            await db.scalars(
                select(CuentaPago).where(
                    CuentaPago.evento_id == evento.id, CuentaPago.activa.is_(True)
                )
            )
        ).all()
    ]

    conocimiento = [
        {"id": str(c.id), "titulo": c.titulo, "texto": c.texto, "obligatorio": c.obligatorio}
        for c in (
            await db.scalars(
                select(Conocimiento).where(
                    Conocimiento.evento_id == evento.id, Conocimiento.activo.is_(True)
                )
            )
        ).all()
    ]

    return {
        "servidor": ahora.isoformat(),
        "desde": desde.isoformat() if desde else None,
        "empresas": empresas,
        "operaciones": operaciones,
        "notificaciones": notificaciones,
        "perfil_ia": perfil,
        "plano": plano,
        "paquetes": paquetes,
        "cuentas_activas": cuentas,
        "conocimiento": conocimiento,
    }
