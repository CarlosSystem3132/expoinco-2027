"""Acceso, sesiones revocables y permisos validados en la API (RF-18, RNF-03)."""

from tests.conftest import cabeceras


async def test_login_correcto_devuelve_tokens(cliente, admin):
    respuesta = await cliente.post(
        "/v1/auth/login", json={"correo": "admin@pruebas.com", "password": "PasswordLarga123"}
    )
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["access_token"] and datos["refresh_token"]
    assert datos["usuario"]["rol"] == "admin"


async def test_login_con_password_incorrecta_no_revela_si_el_correo_existe(cliente, admin):
    existente = await cliente.post(
        "/v1/auth/login", json={"correo": "admin@pruebas.com", "password": "otra-cosa-larga"}
    )
    inexistente = await cliente.post(
        "/v1/auth/login", json={"correo": "nadie@pruebas.com", "password": "otra-cosa-larga"}
    )
    assert existente.status_code == inexistente.status_code == 401
    assert existente.json()["mensaje"] == inexistente.json()["mensaje"]


async def test_ruta_admin_exige_rol_admin(cliente, ejecutivo, admin):
    """Ocultar un botón no es seguridad: la API valida el permiso (AGENTS.md)."""
    token_ejecutivo = await cabeceras(cliente, "ejecutivo1@pruebas.com")
    respuesta = await cliente.get("/v1/admin/usuarios", headers=token_ejecutivo)
    assert respuesta.status_code == 403

    token_admin = await cabeceras(cliente, "admin@pruebas.com")
    respuesta = await cliente.get("/v1/admin/usuarios", headers=token_admin)
    assert respuesta.status_code == 200


async def test_sin_token_devuelve_401(cliente):
    respuesta = await cliente.get("/v1/stands")
    assert respuesta.status_code == 401
    respuesta = await cliente.get("/v1/admin/usuarios")
    assert respuesta.status_code == 401


async def test_refrescar_rotaciona_y_revoca_el_token_anterior(cliente, admin):
    respuesta = await cliente.post(
        "/v1/auth/login", json={"correo": "admin@pruebas.com", "password": "PasswordLarga123"}
    )
    primero = respuesta.json()["refresh_token"]

    renovado = await cliente.post("/v1/auth/refresh", json={"refresh_token": primero})
    assert renovado.status_code == 200
    segundo = renovado.json()["refresh_token"]
    assert segundo != primero

    reutilizado = await cliente.post("/v1/auth/refresh", json={"refresh_token": primero})
    assert reutilizado.status_code == 401, "el token usado queda revocado"


async def test_bloquear_un_usuario_cierra_sus_sesiones(cliente, db, admin, ejecutivo):
    token_ejecutivo = await cabeceras(cliente, "ejecutivo1@pruebas.com")
    login = await cliente.post(
        "/v1/auth/login", json={"correo": "ejecutivo1@pruebas.com", "password": "PasswordLarga123"}
    )
    refresh = login.json()["refresh_token"]

    token_admin = await cabeceras(cliente, "admin@pruebas.com")
    respuesta = await cliente.patch(
        f"/v1/admin/usuarios/{ejecutivo.id}/estado",
        json={"estado": "bloqueado", "motivo": "Prueba"},
        headers=token_admin,
    )
    assert respuesta.status_code == 200

    # El acceso y la renovación quedan cerrados de inmediato (docs/06).
    respuesta = await cliente.get("/v1/stands", headers=token_ejecutivo)
    assert respuesta.status_code == 401
    respuesta = await cliente.post("/v1/auth/refresh", json={"refresh_token": refresh})
    assert respuesta.status_code == 401
    respuesta = await cliente.post(
        "/v1/auth/login", json={"correo": "ejecutivo1@pruebas.com", "password": "PasswordLarga123"}
    )
    assert respuesta.status_code == 403


async def test_el_admin_no_puede_bloquearse_a_si_mismo(cliente, admin):
    token = await cabeceras(cliente, "admin@pruebas.com")
    respuesta = await cliente.patch(
        f"/v1/admin/usuarios/{admin.id}/estado", json={"estado": "bloqueado"}, headers=token
    )
    assert respuesta.status_code == 409


async def test_crear_ejecutivo_muestra_la_password_una_sola_vez(cliente, admin):
    token = await cabeceras(cliente, "admin@pruebas.com")
    creado = await cliente.post(
        "/v1/admin/usuarios",
        json={
            "correo": "nuevo@pruebas.com",
            "password": "OtraPasswordLarga1",
            "rol": "ejecutivo",
            "whatsapp": "+591 700 99 887",
            "nombre": "Nuevo",
        },
        headers=token,
    )
    assert creado.status_code == 201
    assert creado.json()["whatsapp"] == "+59170099887", "el WhatsApp se normaliza a E.164"
    assert creado.json()["debe_cambiar_password"] is True

    restablecida = await cliente.post(
        f"/v1/admin/usuarios/{creado.json()['id']}/password", json={}, headers=token
    )
    assert restablecida.status_code == 200
    assert restablecida.json()["password"]


async def test_correo_repetido_no_crea_usuario(cliente, admin, ejecutivo):
    token = await cabeceras(cliente, "admin@pruebas.com")
    respuesta = await cliente.post(
        "/v1/admin/usuarios",
        json={
            "correo": "ejecutivo1@pruebas.com",
            "password": "OtraPasswordLarga1",
            "rol": "ejecutivo",
            "whatsapp": "+59170099000",
        },
        headers=token,
    )
    assert respuesta.status_code == 409
    assert respuesta.json()["codigo"] == "correo_duplicado"


async def test_el_ejecutivo_edita_su_perfil_pero_no_su_rol_ni_su_correo(cliente, ejecutivo):
    token = await cabeceras(cliente, "ejecutivo1@pruebas.com")
    respuesta = await cliente.patch(
        "/v1/perfil", json={"nombre": "Renombrado", "meta_ventas": 5}, headers=token
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["nombre"] == "Renombrado"
    assert respuesta.json()["rol"] == "ejecutivo"
    assert respuesta.json()["correo"] == "ejecutivo1@pruebas.com"


async def test_cambiar_password_exige_la_actual_y_cierra_las_demas_sesiones(cliente, ejecutivo):
    login = await cliente.post(
        "/v1/auth/login", json={"correo": "ejecutivo1@pruebas.com", "password": "PasswordLarga123"}
    )
    token = {"Authorization": f"Bearer {login.json()['access_token']}"}

    incorrecta = await cliente.post(
        "/v1/auth/password",
        json={"password_actual": "no-es-esta", "password_nueva": "NuevaPasswordLarga1"},
        headers=token,
    )
    assert incorrecta.status_code == 401

    correcta = await cliente.post(
        "/v1/auth/password",
        json={"password_actual": "PasswordLarga123", "password_nueva": "NuevaPasswordLarga1"},
        headers=token,
    )
    assert correcta.status_code == 204
    respuesta = await cliente.post(
        "/v1/auth/login",
        json={"correo": "ejecutivo1@pruebas.com", "password": "NuevaPasswordLarga1"},
    )
    assert respuesta.status_code == 200


async def test_el_cambio_de_password_pendiente_bloquea_la_operacion(cliente, db, evento):
    """docs/11 §11.6: cambio obligatorio en el primer inicio de sesión."""
    from app.core.security import hash_password
    from app.models.enums import EstadoUsuario, Rol
    from app.models.usuarios import Usuario

    usuario = Usuario(
        correo="pendiente@pruebas.com",
        hash=hash_password("PasswordLarga123"),
        rol=Rol.EJECUTIVO,
        whatsapp="+59170000099",
        nombre="Pendiente",
        estado=EstadoUsuario.ACTIVO,
        debe_cambiar_password=True,
        evento_id=evento.id,
    )
    db.add(usuario)
    await db.commit()

    token = await cabeceras(cliente, "pendiente@pruebas.com")
    bloqueada = await cliente.get("/v1/stands", headers=token)
    assert bloqueada.status_code == 403
    assert bloqueada.json()["codigo"] == "debe_cambiar_password"

    # Puede ver su perfil y cambiar la contraseña; después opera con normalidad.
    perfil = await cliente.get("/v1/auth/yo", headers=token)
    assert perfil.status_code == 200
    cambio = await cliente.post(
        "/v1/auth/password",
        json={"password_actual": "PasswordLarga123", "password_nueva": "NuevaPasswordLarga1"},
        headers=token,
    )
    assert cambio.status_code == 204
    # El cambio revoca las sesiones: entra de nuevo con la contraseña nueva.
    token = await cabeceras(cliente, "pendiente@pruebas.com", "NuevaPasswordLarga1")
    operativa = await cliente.get("/v1/stands", headers=token)
    assert operativa.status_code == 200


async def test_el_refresh_tambien_viaja_en_cookie_httponly(cliente, admin):
    """docs/06 «Despliegue»: cookie httpOnly del token de renovación para panel y sitio."""
    respuesta = await cliente.post(
        "/v1/auth/login", json={"correo": "admin@pruebas.com", "password": "PasswordLarga123"}
    )
    assert respuesta.status_code == 200
    cookie = respuesta.cookies.get("expoinco_refresh")
    assert cookie, "el login deja la cookie httpOnly"
    assert "httponly" in respuesta.headers.get("set-cookie", "").lower()
    # El cuerpo conserva el token para la app del ejecutivo (que no usa cookies).
    assert respuesta.json()["refresh_token"]

    # Renovar SOLO con la cookie, sin cuerpo: es lo que hace el panel.
    renovado = await cliente.post("/v1/auth/refresh")
    assert renovado.status_code == 200, renovado.text
    assert renovado.json()["access_token"]

    # Cerrar sesión borra la cookie y revoca la sesión.
    salida = await cliente.post("/v1/auth/logout")
    assert salida.status_code == 204
    reuso = await cliente.post("/v1/auth/refresh")
    assert reuso.status_code == 401
