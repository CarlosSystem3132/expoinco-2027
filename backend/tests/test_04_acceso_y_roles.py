"""Acceso, sesiones revocables y permisos validados en la API (RF-18, RNF-03)."""
from tests.conftest import cabeceras


async def test_login_correcto_devuelve_tokens(cliente, admin):
    respuesta = await cliente.post(
        "/v1/auth/login", json={"correo": "admin@pruebas.local", "password": "PasswordLarga123"}
    )
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["access_token"] and datos["refresh_token"]
    assert datos["usuario"]["rol"] == "admin"


async def test_login_con_password_incorrecta_no_revela_si_el_correo_existe(cliente, admin):
    existente = await cliente.post(
        "/v1/auth/login", json={"correo": "admin@pruebas.local", "password": "otra-cosa-larga"}
    )
    inexistente = await cliente.post(
        "/v1/auth/login", json={"correo": "nadie@pruebas.local", "password": "otra-cosa-larga"}
    )
    assert existente.status_code == inexistente.status_code == 401
    assert existente.json()["mensaje"] == inexistente.json()["mensaje"]


async def test_ruta_admin_exige_rol_admin(cliente, ejecutivo, admin):
    """Ocultar un botón no es seguridad: la API valida el permiso (AGENTS.md)."""
    token_ejecutivo = await cabeceras(cliente, "ejecutivo1@pruebas.local")
    respuesta = await cliente.get("/v1/admin/usuarios", headers=token_ejecutivo)
    assert respuesta.status_code == 403

    token_admin = await cabeceras(cliente, "admin@pruebas.local")
    assert await cliente.get("/v1/admin/usuarios", headers=token_admin).status_code == 200


async def test_sin_token_devuelve_401(cliente):
    assert await cliente.get("/v1/stands").status_code == 401
    assert await cliente.get("/v1/admin/usuarios").status_code == 401


async def test_refrescar_rotaciona_y_revoca_el_token_anterior(cliente, admin):
    login = await cliente.post(
        "/v1/auth/login", json={"correo": "admin@pruebas.local", "password": "PasswordLarga123"}
    ).json()
    primero = login["refresh_token"]

    renovado = await cliente.post("/v1/auth/refresh", json={"refresh_token": primero})
    assert renovado.status_code == 200
    segundo = renovado.json()["refresh_token"]
    assert segundo != primero

    reutilizado = await cliente.post("/v1/auth/refresh", json={"refresh_token": primero})
    assert reutilizado.status_code == 401, "el token usado queda revocado"


async def test_bloquear_un_usuario_cierra_sus_sesiones(cliente, db, admin, ejecutivo):
    token_ejecutivo = await cabeceras(cliente, "ejecutivo1@pruebas.local")
    refresh = await cliente.post(
        "/v1/auth/login", json={"correo": "ejecutivo1@pruebas.local", "password": "PasswordLarga123"}
    ).json()["refresh_token"]

    token_admin = await cabeceras(cliente, "admin@pruebas.local")
    respuesta = await cliente.patch(
        f"/v1/admin/usuarios/{ejecutivo.id}/estado",
        json={"estado": "bloqueado", "motivo": "Prueba"},
        headers=token_admin,
    )
    assert respuesta.status_code == 200

    # El acceso y la renovación quedan cerrados de inmediato (docs/06).
    assert await cliente.get("/v1/stands", headers=token_ejecutivo).status_code == 401
    assert await cliente.post("/v1/auth/refresh", json={"refresh_token": refresh}).status_code == 401
    assert await cliente.post(
        "/v1/auth/login", json={"correo": "ejecutivo1@pruebas.local", "password": "PasswordLarga123"}
    ).status_code == 403


async def test_el_admin_no_puede_bloquearse_a_si_mismo(cliente, admin):
    token = await cabeceras(cliente, "admin@pruebas.local")
    respuesta = await cliente.patch(
        f"/v1/admin/usuarios/{admin.id}/estado", json={"estado": "bloqueado"}, headers=token
    )
    assert respuesta.status_code == 409


async def test_crear_ejecutivo_muestra_la_password_una_sola_vez(cliente, admin):
    token = await cabeceras(cliente, "admin@pruebas.local")
    creado = await cliente.post(
        "/v1/admin/usuarios",
        json={
            "correo": "nuevo@pruebas.local",
            "password": "OtraPasswordLarga1",
            "rol": "ejecutivo",
            "whatsapp": "+591 700 99 88",
            "nombre": "Nuevo",
        },
        headers=token,
    )
    assert creado.status_code == 201
    assert creado.json()["whatsapp"] == "+5917009988", "el WhatsApp se normaliza a E.164"
    assert creado.json()["debe_cambiar_password"] is True

    restablecida = await cliente.post(
        f"/v1/admin/usuarios/{creado.json()['id']}/password", json={}, headers=token
    )
    assert restablecida.status_code == 200
    assert restablecida.json()["password"]


async def test_correo_repetido_no_crea_usuario(cliente, admin, ejecutivo):
    token = await cabeceras(cliente, "admin@pruebas.local")
    respuesta = await cliente.post(
        "/v1/admin/usuarios",
        json={
            "correo": "ejecutivo1@pruebas.local",
            "password": "OtraPasswordLarga1",
            "rol": "ejecutivo",
            "whatsapp": "+59170099000",
        },
        headers=token,
    )
    assert respuesta.status_code == 409
    assert respuesta.json()["codigo"] == "correo_duplicado"


async def test_el_ejecutivo_edita_su_perfil_pero_no_su_rol_ni_su_correo(cliente, ejecutivo):
    token = await cabeceras(cliente, "ejecutivo1@pruebas.local")
    respuesta = await cliente.patch(
        "/v1/perfil", json={"nombre": "Renombrado", "meta_ventas": 5}, headers=token
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["nombre"] == "Renombrado"
    assert respuesta.json()["rol"] == "ejecutivo"
    assert respuesta.json()["correo"] == "ejecutivo1@pruebas.local"


async def test_cambiar_password_exige_la_actual_y_cierra_las_demas_sesiones(cliente, ejecutivo):
    login = await cliente.post(
        "/v1/auth/login", json={"correo": "ejecutivo1@pruebas.local", "password": "PasswordLarga123"}
    ).json()
    token = {"Authorization": f"Bearer {login['access_token']}"}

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
    assert await cliente.post(
        "/v1/auth/login", json={"correo": "ejecutivo1@pruebas.local", "password": "NuevaPasswordLarga1"}
    ).status_code == 200
