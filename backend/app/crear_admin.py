"""Mecanismo de arranque del usuario Admin (docs/11 §11.6).

Uso:
    python -m app.crear_admin

Lee ADMIN_CORREO, ADMIN_PASSWORD y ADMIN_WHATSAPP del entorno. Nunca imprime la contraseña
ni la escribe en el repositorio. La cuenta queda con cambio de contraseña obligatorio.
"""

import asyncio
import sys

from app.bootstrap import crear_admin_si_no_existe
from app.core.config import get_settings
from app.core.db import SesionLocal, cerrar_motor


async def _crear() -> int:
    ajuste = get_settings()
    if not ajuste.admin_correo or not ajuste.admin_password:
        print(
            "Faltan ADMIN_CORREO o ADMIN_PASSWORD en el entorno. No se creó ningún usuario.",
            file=sys.stderr,
        )
        return 1

    try:
        async with SesionLocal() as sesion:
            admin = await crear_admin_si_no_existe(sesion)
        if admin is None:
            print("No se creó el administrador.", file=sys.stderr)
            return 1
        print(f"Administrador listo: {admin.correo} (debe cambiar la contraseña al entrar)")
        return 0
    finally:
        await cerrar_motor()


def main() -> int:
    return asyncio.run(_crear())


if __name__ == "__main__":
    raise SystemExit(main())
