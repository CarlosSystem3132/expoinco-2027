# 16 · Guía de arranque del backend y las interfaces

Cómo poner en marcha la plataforma EXPOINCO completa desde cero: la API (con Docker, con PostgreSQL o en local), el sitio público y el panel de administración, y cómo comprobar que todo funciona. Los comandos del §1 al §13 se ejecutan desde `backend/`; los del §15, desde `frontend/` y `frontend/panel/`.

> **Regla que no se rompe:** ninguna contraseña, clave o token se escribe en el repositorio ni en los logs. Todo sale del archivo `.env`, que está en `.gitignore`. Solo se versiona `.env.example`, sin valores.

---

## 1. Requisitos previos

| Para qué | Hace falta | Comprobación |
|---|---|---|
| Opción con Docker | Docker 24 o superior con el complemento Compose | `docker --version` y `docker compose version` |
| Opción en local | Python 3.12 | `python3 --version` |
| Base de datos | PostgreSQL 16, o el contenedor `postgres:16-alpine` | `psql --version` |
| Generar PDF | En local, las librerías de Pango. En Docker ya vienen en la imagen | Ver §10 |

Puertos usados por defecto: **8000** para la API y **5432** para PostgreSQL. Si están ocupados, se cambian en `.env` con `API_PORT` y `POSTGRES_PORT`.

---

## 2. Preparar el archivo `.env`

Una sola vez:

```bash
cd backend
cp .env.example .env
```

Editar `.env` y completar **obligatoriamente** estos valores:

```bash
# Base de datos del contenedor
POSTGRES_USER=expoinco
POSTGRES_PASSWORD=          # una contraseña larga, solo para desarrollo local
POSTGRES_DB=expoinco

# Sesión y tareas. Genera cada uno con el comando de abajo.
JWT_SECRET=
SECRETO_TAREAS=

# Cuenta Admin inicial
ADMIN_CORREO=admin@emc.com
ADMIN_PASSWORD=
ADMIN_WHATSAPP=+59170000000
```

Generar secretos seguros sin escribirlos a mano:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(64))"
```

Ejecutar ese comando dos veces: una para `JWT_SECRET` y otra para `SECRETO_TAREAS`.

Para trabajar con la API fuera de Docker, ajustar también la URL de la base:

```bash
DATABASE_URL=postgresql+asyncpg://expoinco:LA_MISMA_CLAVE@localhost:5432/expoinco
```

Recordatorio: la contraseña del Admin que me diste es de entorno de prueba. La API marca la cuenta con cambio de contraseña obligatorio en el primer inicio de sesión. **Antes de producción hay que sustituirla por una distinta y robusta.**

---

## 3. Opción A · Todo con Docker (recomendada)

Levanta la base de datos y la API con un solo comando.

```bash
cd backend
docker compose up -d --build
```

Qué ocurre por dentro, en este orden:

1. Se crea el contenedor `expoinco-db` con PostgreSQL 16 y un volumen persistente llamado `datos_pg`.
2. Docker espera a que la base responda (`pg_isready`) antes de arrancar la API.
3. Se construye la imagen de la API con Python 3.12 y las librerías de Pango para los PDF.
4. La API ejecuta `alembic upgrade head` y crea las 28 tablas con sus índices únicos parciales.
5. Al arrancar, la carga inicial idempotente crea el evento, los 52 stands, los 4 paquetes, los 20 rubros, las 6 FAQ, las 6 plantillas en borrador y las reglas del ChatBot.
6. Si `ADMIN_CORREO` y `ADMIN_PASSWORD` están definidos, se crea la cuenta de administración.

Ver el arranque y comprobar que terminó bien:

```bash
docker compose logs -f api
```

Hay que ver una línea de registro con `arranque_completado` y el resumen de lo creado. Salir con `Ctrl+C`.

Comprobar que responde:

```bash
curl http://localhost:8000/health
curl http://localhost:8000/ready
```

- `/health` devuelve `{"estado":"ok", ...}` y **no toca la base de datos**.
- `/ready` devuelve `{"estado":"listo"}` y **sí la consulta**: si falla, el problema es la base, no la API.

La documentación interactiva de todos los endpoints queda en <http://localhost:8000/docs>.

### Variantes útiles

```bash
docker compose up -d db          # solo la base de datos, para trabajar con la API en local
docker compose restart api       # reiniciar la API tras cambiar .env
docker compose logs -f db        # ver la base de datos
docker compose ps                # estado y salud de los contenedores
docker compose down              # parar todo, conservando los datos
docker compose down -v           # parar y BORRAR la base de datos (volvemos a cero)
docker compose exec db psql -U expoinco -d expoinco    # consola de PostgreSQL
```

> **Cuidado con `down -v`:** elimina el volumen `datos_pg` con todo lo que haya dentro. Úsalo solo para empezar de cero a propósito.

---

## 4. Opción B · Base de datos en Docker y API en local

Cómoda para desarrollar con recarga automática.

```bash
cd backend
cp .env.example .env                     # si aún no existe
docker compose up -d db                  # solo PostgreSQL

python3 -m venv .venv
source .venv/bin/activate                # en Windows: .venv\Scripts\activate
pip install -r requirements.txt

alembic upgrade head                     # crea el esquema de docs/04
python -m app.crear_admin                # crea el Admin inicial desde .env
uvicorn app.main:app --reload            # API con recarga automática
```

Comprobar:

```bash
curl http://localhost:8000/ready
```

En Windows con PowerShell, `curl` es un alias distinto, así que conviene usar:

```powershell
Invoke-RestMethod http://localhost:8000/ready
```

---

## 5. Opción C · Todo en local, sin Docker

```bash
cd backend
sudo apt install postgresql              # o el instalador de tu sistema
sudo -u postgres createuser expoinco -P  # pide la contraseña
sudo -u postgres createdb -O expoinco expoinco

cp .env.example .env                     # ajustar DATABASE_URL con esa contraseña
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python -m app.crear_admin
uvicorn app.main:app --reload
```

---

## 6. Usuario administrador

La cuenta inicial se crea de dos formas equivalentes, y las dos son idempotentes:

```bash
python -m app.crear_admin                                    # en local
docker compose exec api python -m app.crear_admin            # en Docker
```

Lee `ADMIN_CORREO`, `ADMIN_PASSWORD` y `ADMIN_WHATSAPP` del entorno. **Nunca imprime la contraseña.** La cuenta queda marcada con cambio de contraseña obligatorio.

Iniciar sesión y cambiar la contraseña:

```bash
curl -X POST http://localhost:8000/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"correo":"admin@emc.com","password":"***"}'
```

Devuelve `access_token`, `refresh_token` y `debe_cambiar_password: true`. Con ese token:

```bash
TOKEN="pegue-aqui-el-access-token"

curl -X POST http://localhost:8000/v1/auth/password \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"password_actual":"LA_DE_PRUEBA","password_nueva":"una-nueva-con-10-o-mas"}'
```

Crear un ejecutivo desde el panel o desde `curl`:

```bash
curl -X POST http://localhost:8000/v1/admin/usuarios \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"correo":"ejecutivo1@emc.com","password":"***","rol":"ejecutivo","whatsapp":"+59170012345","nombre":"Juan"}'
```

La respuesta normaliza el WhatsApp a E.164 y marca `debe_cambiar_password: true`. La contraseña se ve una sola vez.

---

## 7. Datos iniciales

La carga inicial es **idempotente**: ejecutarla varias veces no duplica nada. Ocurre sola al arrancar la API y también puede lanzarse a mano.

```bash
docker compose exec api python -c "
import asyncio
from app.core.db import SesionLocal
from app.bootstrap import arranque
async def main():
    async with SesionLocal() as s:
        print(await arranque(s))
asyncio.run(main())
"
```

Qué debe existir después del arranque:

| Dato | Cuántos | Comprobación |
|---|---|---|
| Evento activo | 1 | `curl localhost:8000/v1/public/evento` |
| Stands | 52, todos Disponibles, 9 m², 98 USD/m² | `curl localhost:8000/v1/public/stands` |
| Paquetes | Básico, Oro, Platino y Diamante | `curl localhost:8000/v1/paquetes -H "Authorization: Bearer $TOKEN"` |
| Rubros | 20 | `curl localhost:8000/v1/rubros -H "Authorization: Bearer $TOKEN"` |
| FAQ del chat | 6 | Se ven en la tabla `faq` |
| Plantillas | 6, **en borrador** | El Admin las revisa y publica |
| **Empresas** | **ninguna** | El sistema arranca limpio, por decisión del propietario |

Verificar directamente en la base:

```bash
docker compose exec db psql -U expoinco -d expoinco -c "
  SELECT 'stands' AS tabla, count(*) FROM stand
  UNION ALL SELECT 'paquetes', count(*) FROM paquete
  UNION ALL SELECT 'rubros', count(*) FROM rubro
  UNION ALL SELECT 'faq', count(*) FROM faq
  UNION ALL SELECT 'empresa', count(*) FROM empresa
  UNION ALL SELECT 'usuario', count(*) FROM usuario;"
```

Resultado esperado: stands 52, paquetes 4, rubros 20, faq 6, empresa 0, usuario 1.

---

## 8. Migraciones de base de datos

```bash
alembic upgrade head                                        # aplicar todas
alembic current                                             # versión aplicada
alembic history                                             # historial
alembic downgrade -1                                        # retroceder una versión
alembic revision --autogenerate -m "descripcion del cambio" # crear una nueva
```

Con Docker:

```bash
docker compose exec api alembic current
docker compose exec api alembic upgrade head
```

Reglas del proyecto (AGENTS.md): las migraciones son versionadas, y **una migración ya aplicada no se edita nunca**: se crea otra. La inicial, `0001_esquema_inicial`, crea las 28 tablas a partir de los modelos, incluidos los índices únicos parciales que impiden que un stand se comprometa dos veces.

Comprobar que los índices existen de verdad:

```bash
docker compose exec db psql -U expoinco -d expoinco -c "\d operacion_stand"
docker compose exec db psql -U expoinco -d expoinco -c "\d retencion"
```

Deben aparecer `uq_operacion_stand_activo` y `uq_retencion_vigente` como índices únicos parciales.

---

## 9. Pruebas

```bash
cd backend
source .venv/bin/activate

pytest -v                                                   # SQLite en memoria, con aiosqlite
DATABASE_URL_TEST=postgresql+asyncpg://expoinco:CLAVE@localhost:5432/expoinco_test pytest -v
```

**La segunda es la que vale para aprobar la fase**: la prueba de concurrencia real, dos reservas simultáneas sobre el mismo stand, solo se ejecuta contra PostgreSQL. Con SQLite se omite y aparece como `skipped`.

Preparar la base de pruebas en el contenedor:

```bash
docker compose exec db psql -U expoinco -d expoinco -c "CREATE DATABASE expoinco_test;"
```

Ejecutar un solo archivo o una sola regla:

```bash
pytest tests/test_01_reglas_estados.py -v
pytest tests/test_03_ciclo_de_vida.py -k "vencida" -v
```

Sin servidor de base de datos, dentro de un contenedor puntual:

```bash
docker compose run --rm api pytest -v
```

---

## 10. Generar PDF

Dentro de Docker la imagen ya trae Pango y las fuentes, así que no hay que hacer nada.

En local, WeasyPrint necesita librerías del sistema:

```bash
sudo apt install libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz0b libffi-dev shared-mime-info fonts-dejavu-core
```

Comprobar que el motor de documentos funciona:

```bash
python3 -c "import weasyprint, segno; print('WeasyPrint', weasyprint.__version__)"
```

---

## 11. Tareas programadas

Render gratuito no incluye cron y suspende el servicio a los 15 minutos (`docs/06`), así que las tareas las llama un programador externo con un secreto. Son repetibles sin duplicar.

```bash
curl -X POST http://localhost:8000/v1/internal/vencimientos \
  -H "X-Secreto-Tareas: EL_VALOR_DE_SECRETO_TAREAS"
```

Respuesta esperada: `{"negociaciones_vencidas":0,"retenciones_expiradas":0}`.

Sin la cabecera, o con un valor incorrecto, devuelve **403**. Comprobarlo:

```bash
curl -i -X POST http://localhost:8000/v1/internal/vencimientos    # debe dar 403
```

Simular el programador externo en local, cada minuto:

```bash
while true; do curl -s -X POST http://localhost:8000/v1/internal/vencimientos \
  -H "X-Secreto-Tareas: EL_VALOR_DE_SECRETO_TAREAS"; echo; sleep 60; done
```

---

## 12. Recorrido completo de comprobación

Sirve para verificar de una vez que la fase B1 hace lo que promete.

```bash
API=http://localhost:8000

# 1. Salud
curl $API/health
curl $API/ready

# 2. Plano público: 52 stands disponibles, sin datos de cliente
curl $API/v1/public/stands | python3 -m json.tool | head -30

# 3. Retener dos stands durante 10 minutos
curl -X POST $API/v1/public/retenciones -H 'Content-Type: application/json' \
  -d '{"stands":["ID_STAND_1","ID_STAND_2"],"token_sesion":"prueba-12345678"}'

# 4. La web ya los muestra como «reservado»
curl $API/v1/public/stands | grep -c '"estado_web":"disponible"'

# 5. Cancelar libera de inmediato
curl -X DELETE "$API/v1/public/retenciones/prueba-12345678"

# 6. Intentar retener un stand ya tomado por otra sesión: debe dar 409
curl -i -X POST $API/v1/public/retenciones -H 'Content-Type: application/json' \
  -d '{"stands":["ID_STAND_1"],"token_sesion":"otra-sesion-999"}'
```

Los errores siempre tienen la forma `{codigo, mensaje, detalles}`:

```json
{"codigo":"stand_reservado","mensaje":"Stand reservado, seleccione otro.","detalles":{"stands_no_disponibles":["S01"]}}
```

---

## 13. Calidad de código

```bash
cd backend
ruff check .          # análisis y orden de importaciones
ruff format .         # formato
mypy app              # tipos
pre-commit install    # instala los hooks
pre-commit run --all-files
```

Los hooks incluyen `detect-private-key` y bloquean los commits directos a `main`.

---

## 14. Despliegue en Render con Neon

1. **Neon**: crear el proyecto y copiar la cadena de conexión, cambiando el prefijo a `postgresql+asyncpg://`.
2. **Render**: crear el servicio desde `render.yaml`, que ya está en la raíz del repositorio. Usa `rootDir: backend` y el `Dockerfile`, y comprueba la salud en `/health`.
3. Cargar las variables de entorno en el panel de Render: `DATABASE_URL`, `JWT_SECRET`, `SECRETO_TAREAS`, `CLAVE_MAESTRA_IA`, `CORS_ORIGENES`, R2, relay y las del Admin. Ninguna se escribe en el repositorio.
4. El contenedor aplica `alembic upgrade head` al arrancar, así que no hay que migrar a mano.
5. Programador externo: configurar una llamada por minuto a `https://api.tudominio/v1/internal/vencimientos` con la cabecera `X-Secreto-Tareas`.
6. Comprobar `https://api.tudominio/health` y `/ready`.
7. **Antes de vender en producción**: Render gratuito se suspende a los 15 minutos. `docs/06` obliga a evaluar la instancia pagada.

---

## 15. Los frontends: sitio público y panel de administración

Las interfaces son dos aplicaciones independientes que hablan con la API:

| Aplicación | Carpeta | Puerto de desarrollo | Dirección pública (docs/06) |
|---|---|---|---|
| Sitio público (la web de la feria) | `frontend/` | 4321 | `www.tudominio` |
| Panel de administración | `frontend/panel/` | 4322 | `panel.tudominio` |

### 15.1 Requisitos

Node.js 20 o superior con `npm`. Comprobar:

```bash
node --version
npm --version
```

La API debe estar levantada antes (§3, §4 o §5): las interfaces leen todo de ella.

### 15.2 Configurar la dirección de la API

La única configuración de ambas aplicaciones es la dirección de la API. Se escribe en un archivo `.env` dentro de cada carpeta, o como variable de entorno al compilar. **Nunca se escribe en el código** (decisión T16).

```bash
# frontend/.env  y  frontend/panel/.env  (mismo contenido en desarrollo)
PUBLIC_API_URL=http://localhost:8000
```

En producción, la misma variable apunta a la API publicada:

```bash
PUBLIC_API_URL=https://api.tudominio
```

Sin este archivo, ambas aplicaciones usan `http://localhost:8000` por defecto.

Además, la API debe aceptar el origen de las interfaces (CORS estricto, docs/06). En `backend/.env`:

```bash
CORS_ORIGENES=http://localhost:4321,http://localhost:4322
# En producción: https://www.tudominio,https://panel.tudominio
```

Si se cambia `CORS_ORIGENES`, reiniciar la API (`docker compose restart api` o volver a lanzar `uvicorn`).

### 15.3 Ejecutar en desarrollo

Sitio público:

```bash
cd frontend
npm install          # solo la primera vez
npm run dev          # http://localhost:4321
```

Panel de administración, en otra terminal:

```bash
cd frontend/panel
npm install          # solo la primera vez
npm run dev          # http://localhost:4322
```

Qué debe ocurrir:

- En `http://localhost:4321` se ve la web de la feria con el plano en vivo: los 52 stands aparecen Disponibles (si la API está arrancada, §3). El chat y el botón de WhatsApp responden.
- En `http://localhost:4322` el panel pide correo y contraseña. Se entra con la cuenta Admin del §6. En el primer ingreso exige cambiar la contraseña. Un ejecutivo que intente entrar recibe un aviso de acceso exclusivo del administrador.

### 15.4 Compilar para publicar

```bash
cd frontend && npm run build          # genera frontend/dist/
cd frontend/panel && npm run build    # genera frontend/panel/dist/
```

Cada `dist/` son archivos estáticos: se publican en el alojamiento elegido, cada uno en su dominio (`www.tudominio` y `panel.tudominio`, docs/06). La compilación necesita `PUBLIC_API_URL` definida en ese momento, porque queda escrita dentro de los archivos publicados.

Comprobar la compilación en local antes de publicar:

```bash
cd frontend && npm run preview          # sirve dist/ en http://localhost:4321
cd frontend/panel && npm run preview    # sirve dist/ en http://localhost:4322
```

### 15.5 Comprobación rápida del conjunto

Con la API levantada y las dos aplicaciones en marcha:

1. En el sitio (`:4321`), elegir un stand en el plano y pulsar «Continuar reserva»: el formulario debe mostrar la cuenta regresiva de 10 minutos.
2. Completar y confirmar la reserva: la web muestra el código, el ejecutivo asignado y el botón de WhatsApp.
3. En el panel (`:4322`), entrar como Admin y abrir «Reservas y ventas»: la reserva debe aparecer en fase Bloqueado, y la empresa en «Empresas».
4. Cancelar la operación en el panel: al recargar el sitio, el stand vuelve a estar Disponible.

Si algo de esto falla, ver §16.

### 15.6 Nota sobre el entorno de desarrollo sin internet

Las carpetas `frontend/` y `frontend/panel/` necesitan `npm install` la primera vez, que descarga dependencias. En un entorno sin acceso a internet la instalación no puede completarse y la compilación queda pendiente hasta contar con red; el código no depende de nada más.

## 16. Problemas frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| `Faltan variables de entorno obligatorias: JWT_SECRET` | `.env` incompleto | Completar `JWT_SECRET` y `SECRETO_TAREAS` con el comando del §2 |
| `docker compose` dice `Defina POSTGRES_USER en el archivo .env` | Falta el archivo `.env` | `cp .env.example .env` y completar |
| `/ready` falla pero `/health` responde | La base no está lista o la URL está mal | `docker compose ps`, `docker compose logs db`, revisar `DATABASE_URL` |
| `ModuleNotFoundError: asyncpg` o `greenlet` | Faltan dependencias | `pip install -r requirements.txt` y confirmar que el entorno virtual está activo |
| `ModuleNotFoundError: weasyprint` o error de Pango | Faltan librerías del sistema | Ver §10, o usar Docker, que ya las trae |
| `relation "stand" does not exist` | Faltan las migraciones | `alembic upgrade head` |
| `Target database is not up to date` | Migraciones sin aplicar | `alembic upgrade head` |
| El Admin no se crea | Faltan `ADMIN_CORREO` o `ADMIN_PASSWORD` | Completarlos y reiniciar, o `python -m app.crear_admin` |
| El login da 401 con la contraseña correcta | La cuenta está bloqueada o desactivada, o la contraseña de `.env` se cambió después de crear el Admin | Restablecer desde otro Admin, o `down -v` y empezar de cero en desarrollo |
| `address already in use` en el puerto 8000 o 5432 | Otro servicio usa el puerto | Cambiar `API_PORT` o `POSTGRES_PORT` en `.env` |
| La API en local no ve la base del contenedor | `DATABASE_URL` apunta a `db` | Fuera de Docker la URL debe usar `localhost`, ver §2 |
| Las pruebas de concurrencia salen `skipped` | Se ejecutaron contra SQLite | Definir `DATABASE_URL_TEST` con PostgreSQL, ver §9 |
| `asyncio` y `MissingGreenlet` al leer una relación | Carga perezosa en asíncrono | Avisar a la IA desarrolladora: es un fallo del código, no del entorno |
| El sitio o el panel muestran «No pudimos cargar el plano en vivo» o listas vacías | La API no está levantada o `PUBLIC_API_URL` apunta a otro lugar | Comprobar `curl http://localhost:8000/ready` y el archivo `.env` de la carpeta correspondiente (§15.2) |
| El panel no deja iniciar sesión y la consola del navegador menciona CORS | El origen de la interfaz no está permitido en la API | Añadir `http://localhost:4321` y `http://localhost:4322` (o los dominios publicados) a `CORS_ORIGENES` en `backend/.env` y reiniciar la API (§15.2) |
| `npm install` falla o se corta | Sin conexión a internet o registro de npm inaccesible | Repetir con red disponible; es el único paso que la necesita |
| Al entrar al panel con la cuenta de un ejecutivo aparece «acceso exclusivo del administrador» | Es el comportamiento diseñado (T6) | Entrar con una cuenta de administrador |
| La compilación publicada no encuentra la API | Se compiló sin `PUBLIC_API_URL` de producción | Definir la variable y volver a compilar: la dirección queda escrita en los archivos (§15.4) |

---

## 17. Recordatorios de seguridad

- `.env` **nunca** se versiona. Comprobarlo con `git status`: no debe aparecer.
- La contraseña del Admin inicial es de prueba y **debe cambiarse**. La API obliga a ello en el primer inicio de sesión.
- `JWT_SECRET`, `SECRETO_TAREAS` y `CLAVE_MAESTRA_IA` se generan al azar y son distintos en prueba y en producción.
- Sentry está desactivado salvo que se defina `SENTRY_DSN`, y configurado para no enviar datos personales.
- El registro omite contraseñas, tokens, correos, teléfonos, NIT y razón social.
- Ante la duda, `docker compose down` y volver a levantar. Y `down -v` solo cuando se quiera borrar la base a propósito.
