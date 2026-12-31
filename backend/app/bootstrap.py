"""Arranque: evento, catálogos iniciales y usuario Admin (docs/11 §11.5 y §11.6).

El sistema arranca LIMPIO DE EMPRESAS. Sí se cargan, y son editables desde el panel:
52 stands, 4 paquetes, catálogo de rubros, plantillas en borrador, reglas del ChatBot,
FAQ inicial y el usuario Admin.

Nada de esto inventa reglas ni precios: los valores salen de docs/07 y docs/11 §7.1.
La carga es idempotente: ejecutarla dos veces no duplica nada.
"""

from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import hash_password
from app.models.catalogo import FAQ, Conocimiento, Paquete, PaqueteBeneficio, Stand
from app.models.documentos import Plantilla, PlantillaVersion
from app.models.enums import EstadoPlantilla, EstadoStand, EstadoUsuario, Rol
from app.models.evento import Configuracion, Evento, Rubro
from app.models.usuarios import Usuario

PRECIO_M2_INICIAL = Decimal("98.00")
AREA_STAND = Decimal("9.00")

#: Sectores del plano publicado en el sitio existente. 52 stands de 3 x 3 m.
SECTORES = [
    (1, "Lateral Este · Sector Norte (Fila 1)"),
    (2, "Lateral Este · Sector Norte (Fila 2)"),
    (3, "Lateral Este · Sector Norte (Fila 3)"),
    (4, "Acceso Norte · Zona Preferencial"),
    (5, "Acceso Norte · Zona Preferencial"),
    (6, "Lateral Oeste · Sector Norte (Fila 1)"),
    (7, "Lateral Oeste · Sector Norte (Fila 2)"),
    (8, "Lateral Oeste · Sector Norte (Fila 3)"),
    (9, "Lateral Oeste · Sector Sur (Fila 1)"),
    (10, "Lateral Oeste · Sector Sur (Fila 2)"),
    (11, "Lateral Oeste · Sector Sur (Fila 3)"),
    (12, "Acceso Sur Principal · Ala Oeste"),
    (13, "Acceso Sur Principal · Ala Este"),
    (14, "Lateral Este · Sector Sur (Fila 3)"),
    (15, "Lateral Este · Sector Sur (Fila 2)"),
    (16, "Lateral Este · Sector Sur (Fila 1)"),
    (17, "Pabellón Central Sur · Col. Este (Fila 1)"),
    (18, "Pabellón Central Sur · Col. Este (Fila 2)"),
    (19, "Pabellón Central Sur · Col. Este (Fila 3)"),
    (20, "Pabellón Central Sur · Col. Este (Fila 4)"),
    (21, "Pabellón Central Sur · Col. Este (Fila 5)"),
    (22, "Pabellón Central Norte · Col. Este (Fila 1)"),
    (23, "Pabellón Central Norte · Col. Este (Fila 2)"),
    (24, "Pabellón Central Norte · Col. Este (Fila 3)"),
    (25, "Pabellón Central Norte · Col. Este (Fila 4)"),
    (26, "Pabellón Central Sur · Columna 2 (Fila 1)"),
    (27, "Pabellón Central Sur · Columna 2 (Fila 2)"),
    (28, "Pabellón Central Sur · Columna 2 (Fila 3)"),
    (29, "Pabellón Central Sur · Columna 2 (Fila 4)"),
    (30, "Pabellón Central Sur · Columna 2 (Fila 5)"),
    (31, "Pabellón Central Norte · Columna 2 (Fila 1)"),
    (32, "Pabellón Central Norte · Columna 2 (Fila 2)"),
    (33, "Pabellón Central Norte · Columna 2 (Fila 3)"),
    (34, "Pabellón Central Norte · Columna 2 (Fila 4)"),
    (35, "Pabellón Central Sur · Columna 3 (Fila 1)"),
    (36, "Pabellón Central Sur · Columna 3 (Fila 2)"),
    (37, "Pabellón Central Sur · Columna 3 (Fila 3)"),
    (38, "Pabellón Central Sur · Columna 3 (Fila 4)"),
    (39, "Pabellón Central Sur · Columna 3 (Fila 5)"),
    (40, "Pabellón Central Norte · Columna 3 (Fila 1)"),
    (41, "Pabellón Central Norte · Columna 2 (Fila 2)"),
    (42, "Pabellón Central Norte · Columna 3 (Fila 3)"),
    (43, "Pabellón Central Norte · Columna 3 (Fila 4)"),
    (44, "Pabellón Central Sur · Col. Oeste (Fila 1)"),
    (45, "Pabellón Central Sur · Col. Oeste (Fila 2)"),
    (46, "Pabellón Central Sur · Col. Oeste (Fila 3)"),
    (47, "Pabellón Central Sur · Col. Oeste (Fila 4)"),
    (48, "Pabellón Central Sur · Col. Oeste (Fila 5)"),
    (49, "Pabellón Central Norte · Col. Oeste (Fila 1)"),
    (50, "Pabellón Central Norte · Col. Oeste (Fila 2)"),
    (51, "Pabellón Central Norte · Col. Oeste (Fila 3)"),
    (52, "Pabellón Central Norte · Col. Oeste (Fila 4)"),
]

#: Precios y beneficios iniciales de docs/07 «Stands y paquetes» y docs/11 §7.1.
PAQUETES: list[dict[str, Any]] = [
    {
        "nombre": "Básico",
        "descripcion": "Paquete por defecto de todo stand de 3 x 3 m.",
        "precio": Decimal("882.00"),
        "stands_incluidos": 1,
        "aplica_a": "stand",
        "orden": 0,
        "beneficios": [
            "Panelería, energía eléctrica, limpieza, seguridad y cenefa",
        ],
    },
    {
        "nombre": "Oro",
        "descripcion": "Presencia de marca en el material y los canales del evento.",
        "precio": Decimal("1800.00"),
        "stands_incluidos": 1,
        "aplica_a": "stand",
        "orden": 1,
        "beneficios": [
            "Marca en volantes y afiches",
            "Marca en la página web oficial del evento",
            "Marca en las redes sociales del evento",
        ],
    },
    {
        "nombre": "Platino",
        "descripcion": "Posicionamiento destacado en la campaña y en el frontis principal.",
        "precio": Decimal("2850.00"),
        "stands_incluidos": 2,
        "aplica_a": "paquete",
        "orden": 2,
        "beneficios": [
            "Logotipo en la campaña publicitaria, el frontis principal, la web oficial "
            "y el material impreso",
            "Entrevistas en redes sociales",
            "10 % de descuento en ferias itinerantes",
        ],
    },
    {
        "nombre": "Diamante",
        "descripcion": "Campaña masiva y presencia máxima en el evento.",
        "precio": Decimal("3800.00"),
        "stands_incluidos": 3,
        "aplica_a": "paquete",
        "orden": 3,
        "beneficios": [
            "Campaña masiva: TV, radio, prensa, pantallas LED, redes y frontis principal",
            "Entrevistas digitales y megatienda online",
            "20 % de descuento en próximas ferias, incluida Miami",
        ],
    },
]

#: Catálogo de rubros ya publicado en el sitio existente (docs/11 §11.5).
RUBROS = [
    "Maquinaria pesada",
    "Pintura",
    "Materiales eléctricos",
    "Cerámica",
    "Estantería industrial",
    "Tableros melamínicos",
    "Carpintería",
    "Cerrajería",
    "Aluminio",
    "Baños, sanitarios y grifería",
    "Cemento y hormigón",
    "Herramientas y equipos",
    "Maderas y afines",
    "Urbanizaciones y condominios",
    "Inmobiliarias y proyectos",
    "Constructoras",
    "Arquitectura e ingeniería",
    "Domótica y seguridad",
    "Materiales y obra fina",
    "Otros servicios para la construcción",
]

#: FAQ inicial del chat web. El Admin la edita y amplía desde el panel (RF-09, RF-16).
FAQ_INICIAL = [
    (
        "¿Cuándo y dónde es la expo?",
        "La Expo Inmobiliaria y Construcción EMC El Alto 2027 se realiza "
        "el 21, 22 y 23 de abril de 2027.",
        "fecha,direccion,lugar,cuando,donde",
    ),
    (
        "¿Cuánto cuesta un stand?",
        "El stand de 3 x 3 m tiene una tarifa referencial de 98 USD por m², es decir 882 USD, "
        "e incluye el paquete Básico. Los paquetes Oro, Platino y Diamante tienen precio propio.",
        "precio,costo,cuanto,tarifa,stand",
    ),
    (
        "¿Qué incluye el paquete Básico?",
        "Panelería, energía eléctrica, limpieza, seguridad y cenefa con el nombre de la empresa.",
        "basico,incluye,equipamiento",
    ),
    (
        "¿Cómo reservo un stand?",
        "Elija uno o varios stands disponibles en el plano, complete el formulario y recibirá "
        "un código de constancia y el WhatsApp del ejecutivo asignado.",
        "reserva,reservar,apartar,separar",
    ),
    (
        "¿Cómo pago?",
        "El pago es al contado o en 2 cuotas, con la primera cuota de al menos el 50 %. "
        "Al elegir la opción de pago, el ChatBot le envía la cuenta bancaria o el código QR.",
        "pago,pagar,cuota,cuotas,qr,cuenta",
    ),
    (
        "¿Puedo elegir la ubicación de mis stands?",
        "Sí. Puede elegir cualquier stand disponible del plano, sin máximo de stands "
        "por empresa y de libre ubicación.",
        "ubicacion,lugar,elegir,sector",
    ),
]

#: Reglas obligatorias de EMC para el ChatBot (docs/08 «Orden de respuesta», punto 2).
REGLAS_OBLIGATORIAS = [
    "El bloqueo de un stand no vence: solo el ejecutivo asignado o el Admin cambian su estado.",
    "No hay máximo de stands por empresa y la ubicación es de libre elección.",
    "El ChatBot no valida comprobantes ni confirma pagos.",
    "El ChatBot no cambia precios ni descuentos, y no muestra datos de terceros.",
    "El ChatBot no lee imágenes ni PDF: lee o pide el código de constancia.",
    "Si el cliente pide un descuento, reclama o quiere hablar con una persona, "
    "se deriva al ejecutivo y el chat se pausa 2 horas.",
]


async def crear_admin_si_no_existe(db: AsyncSession) -> Usuario | None:
    """Crea el Admin inicial con las variables de entorno. Idempotente (docs/11 §11.6)."""
    ajuste = get_settings()
    if not ajuste.admin_correo or not ajuste.admin_password:
        return None
    existente = await db.scalar(select(Usuario).where(Usuario.rol == Rol.ADMIN).limit(1))
    if existente is not None:
        return existente
    admin = Usuario(
        correo=ajuste.admin_correo.strip().lower(),
        hash=hash_password(ajuste.admin_password),
        rol=Rol.ADMIN,
        whatsapp=ajuste.admin_whatsapp or "+59100000000",
        nombre="Administración",
        estado=EstadoUsuario.ACTIVO,
        # Contraseña entregada por el propietario: se cambia obligatoriamente al entrar.
        debe_cambiar_password=True,
    )
    db.add(admin)
    await db.commit()
    return admin


async def crear_evento_si_no_existe(db: AsyncSession) -> Evento:
    evento = await db.scalar(select(Evento).where(Evento.activo.is_(True)).limit(1))
    if evento is not None:
        return evento
    evento = Evento(
        nombre="EXPOINCO · Expo Inmobiliaria y Construcción EMC El Alto 2027",
        fecha_inicio=date(2027, 4, 21),
        fecha_fin=date(2027, 4, 23),
        lugar="Polideportivo Héroes de Octubre, El Alto, La Paz, Bolivia",
        meta_ocupacion=100,
        activo=True,
    )
    db.add(evento)
    await db.commit()
    return evento


async def cargar_rubros(db: AsyncSession) -> int:
    creados = 0
    for orden, nombre in enumerate(RUBROS):
        if await db.scalar(select(Rubro).where(Rubro.nombre == nombre)) is None:
            db.add(Rubro(nombre=nombre, orden=orden, activo=True))
            creados += 1
    await db.commit()
    return creados


async def cargar_paquetes(db: AsyncSession, evento: Evento) -> dict[str, Paquete]:
    creados: dict[str, Paquete] = {}
    for datos in PAQUETES:
        paquete = await db.scalar(
            select(Paquete).where(Paquete.evento_id == evento.id, Paquete.nombre == datos["nombre"])
        )
        if paquete is None:
            paquete = Paquete(
                evento_id=evento.id,
                nombre=datos["nombre"],
                descripcion=datos["descripcion"],
                precio=datos["precio"],
                stands_incluidos=datos["stands_incluidos"],
                aplica_a=datos["aplica_a"],
                activo=True,
                orden=datos["orden"],
            )
            for orden, texto in enumerate(datos["beneficios"]):
                for posicion in range(1, datos["stands_incluidos"] + 1):
                    paquete.beneficios.append(
                        PaqueteBeneficio(posicion_stand=posicion, texto=texto, orden=orden)
                    )
            db.add(paquete)
            await db.flush()
        creados[datos["nombre"]] = paquete
    await db.commit()
    return creados


async def cargar_stands(db: AsyncSession, evento: Evento, paquete_basico: Paquete | None) -> int:
    """Los 52 stands, todos Disponibles y habilitados (docs/11 §11.2)."""
    creados = 0
    for numero, sector in SECTORES:
        codigo = f"S{numero:02d}"
        existe = await db.scalar(
            select(Stand).where(Stand.evento_id == evento.id, Stand.codigo == codigo)
        )
        if existe is not None:
            continue
        db.add(
            Stand(
                evento_id=evento.id,
                codigo=codigo,
                numero=numero,
                sector=sector,
                ubicacion="3 x 3 m",
                area=AREA_STAND,
                precio_m2=PRECIO_M2_INICIAL,
                precio_fijo=None,
                mapref=f"stand-{numero}",
                paquete_defecto=paquete_basico.id if paquete_basico else None,
                estado=EstadoStand.DISPONIBLE,
                habilitado=True,
            )
        )
        creados += 1
    await db.commit()
    return creados


async def cargar_faq(db: AsyncSession, evento: Evento) -> int:
    creadas = 0
    for pregunta, respuesta, claves in FAQ_INICIAL:
        if (
            await db.scalar(select(FAQ).where(FAQ.evento_id == evento.id, FAQ.pregunta == pregunta))
            is None
        ):
            db.add(
                FAQ(
                    evento_id=evento.id,
                    pregunta=pregunta,
                    respuesta=respuesta,
                    palabras_clave=claves,
                    activa=True,
                )
            )
            creadas += 1
    await db.commit()
    return creadas


async def cargar_plantillas(db: AsyncSession, evento: Evento) -> int:
    """Las plantillas base entran en BORRADOR: el Admin las edita y publica (docs/09, §11.5)."""
    tipos = [
        ("Constancia de reserva", "constancia", "membrete"),
        ("Invitación por correo", "invitacion_correo", "texto_plano"),
        ("Invitación comercial", "invitacion", "invitacion"),
        ("Propuesta comercial", "propuesta", "membrete"),
        ("Contrato de participación", "contrato", "membrete"),
        ("Nutrición", "nutricion", "texto_plano"),
    ]
    creadas = 0
    for nombre, tipo, layout in tipos:
        if await db.scalar(
            select(Plantilla).where(Plantilla.evento_id == evento.id, Plantilla.nombre == nombre)
        ):
            continue
        plantilla = Plantilla(evento_id=evento.id, tipo=tipo, nombre=nombre, layout=layout)
        plantilla.versiones.append(
            PlantillaVersion(
                numero=1,
                asunto=f"{nombre} · EXPOINCO 2027",
                bloques="[]",
                bloqueos="[]",
                estado=EstadoPlantilla.BORRADOR,
                propietario_id=None,  # oficial
            )
        )
        db.add(plantilla)
        creadas += 1
    await db.commit()
    return creadas


async def cargar_reglas_chatbot(db: AsyncSession, evento: Evento) -> None:
    """Reglas obligatorias de EMC. Se guardan como conocimiento oficial (RF-10, docs/08)."""
    if await db.scalar(
        select(Conocimiento).where(
            Conocimiento.evento_id == evento.id,
            Conocimiento.titulo == "Reglas obligatorias del ChatBot",
        )
    ):
        return
    db.add(
        Conocimiento(
            evento_id=evento.id,
            titulo="Reglas obligatorias del ChatBot",
            texto="\n".join(f"- {r}" for r in REGLAS_OBLIGATORIAS),
            obligatorio=True,
            activo=True,
        )
    )
    await db.commit()


async def cargar_configuracion_inicial(db: AsyncSession, evento: Evento) -> None:
    """Parámetros de arranque. Los valores sensibles no se precargan (docs/11 §11.4)."""
    inicial = {
        "reservas": {
            "retencion_minutos": get_settings().retencion_minutos,
            "negociacion_dias": get_settings().negociacion_dias,
            "aviso_vencimiento_horas": get_settings().aviso_vencimiento_horas,
        },
        "pagos": {
            "moneda_base": "USD",
            "monedas_admitidas": ["USD", "BOB"],
            "tipo_cambio": None,
            "cuota_minima_pct": 50,
            "formas_pago": ["contado", "2_cuotas"],
            "cuentas": [],
        },
        "empresa": {
            "razon_social": None,
            "nit": None,
            "correo_envio": "ventas@expoinmobiliariayconstruccion.com",
            "contacto": None,
            "direccion": None,
            "telefono": None,
            "web": None,
            "logo": None,
        },
    }
    for clave, valor in inicial.items():
        if await db.scalar(select(Configuracion).where(Configuracion.clave == clave)) is None:
            db.add(Configuracion(clave=clave, valor=valor, version=1, evento_id=evento.id))
    await db.commit()


async def arranque(db: AsyncSession) -> dict:
    """Ejecuta toda la carga inicial. Idempotente: se puede ejecutar en cada despliegue."""
    evento = await crear_evento_si_no_existe(db)
    admin = await crear_admin_si_no_existe(db)
    rubros = await cargar_rubros(db)
    paquetes = await cargar_paquetes(db, evento)
    stands = await cargar_stands(db, evento, paquetes.get("Básico"))
    faq = await cargar_faq(db, evento)
    plantillas = await cargar_plantillas(db, evento)
    await cargar_reglas_chatbot(db, evento)
    await cargar_configuracion_inicial(db, evento)
    return {
        "evento": evento.nombre,
        "admin_creado": admin is not None,
        "rubros_creados": rubros,
        "stands_creados": stands,
        "paquetes": list(paquetes.keys()),
        "faq_creadas": faq,
        "plantillas_creadas": plantillas,
    }
