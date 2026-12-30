# 15 · Registro de procesos

Bitácora de la IA desarrolladora. Anota qué se hizo, en qué orden, con qué evidencia y qué quedó pendiente. Se actualiza al terminar cada fase o encargo.

---

## Entrada 1 · 2026-12-30 · Clonación, lectura de documentos e informe P0

**Encargo.** Clonar `https://github.com/CarlosSystem3132/expoinco-2027.git`, leer `docs/`, confirmar el rol y elaborar el informe P0 de preparación.

**Procesos ejecutados.**

1. Clonado del repositorio en el área de trabajo. Un solo commit (`31eb28b`), rama `main`, sin CI ni ramas de trabajo.
2. Lectura completa de `README.md`, `AGENTS.md` y los 12 documentos de `docs/` (862 líneas).
3. Inventario del árbol de archivos y de los tamaños por carpeta.
4. Lectura íntegra del código del sitio: `index.astro`, `Layout.astro`, `Hero`, `AboutExpo`, `Packages`, `Sponsors`, `Expansion`, `ContactFooter`, `Header`, `BrochureModal`, `ImpactStats`, `countdown.ts` y los 371 líneas de `InteractivePlano.tsx`.
5. Recuento de las rutas de imagen referenciadas por el sitio y comprobación de cuáles existen en `public/`.
6. Lectura de la app: `pubspec.yaml`, `README.md`, `DOCUMENTO_IMPLEMENTACION.md`, `AndroidManifest.xml`, `build.gradle.kts`, la semilla de reglas de `ReplyFlowDatabase.kt` y `settings_screen.dart`.
7. Lectura de las plantillas y de `design/render_test.py`, con extracción de todas las variables `{{...}}` usadas.
8. Búsqueda de secretos en todo el repositorio con expresiones regulares de claves, tokens y contraseñas.
9. **Verificación de PDF**: ejecución de `design/render_test.py` con WeasyPrint. Resultado: 4 documentos de una página, Carta y A4 correctas, fuentes Montserrat y Fira Sans embebidas.
10. **Verificación de la regla de una sola hoja**: un cuerpo de 400 repeticiones se rechazó por desborde (113 px), no se recortó.
11. **Verificación de seguridad del render**: el `url_fetcher` bloqueó una URL externa.
12. Intento de compilación del frontend y de la app. No completados.

**Hallazgos.** Nueve contradicciones entre el código y los documentos, un fallo que rompía 172 imágenes del sitio, y la ausencia de `backend/`, `insumos/`, `render.yaml` y `arquitectura-requerida.md`.

**Incidencias de entorno.** Se instalaron `weasyprint`, `segno` y `pymupdf` para verificar el PDF, y un `npm install` quedó a medias. El propietario ordenó no instalar nada en el entorno: se canceló la instalación en curso y se eliminó el `node_modules` parcial. Se restauró `design/samples/` con `git checkout`, porque `design/` es referencia inmutable y la prueba de render lo había regenerado.

---

## Entrada 2 · 2026-12-30 · Cierre de decisiones y corrección del sitio

**Encargo.** Cerrar las decisiones antes de desarrollar y corregir de inmediato las contradicciones publicadas.

**Procesos ejecutados.**

1. Descarga y lectura de `arquitectura-requerida.md`, aportado por el propietario. Se comprobó que era coherente con `docs/06` y que definía la estructura del repositorio que faltaba.
2. Alta en el repositorio como `docs/13-arquitectura-requerida.md`.
3. Redacción de `docs/14-acta-decisiones.md` con las 12 decisiones del propietario, el efecto sobre cada hallazgo de P0, el límite de lo que puede registrarse desde el panel y 15 decisiones técnicas propias.
4. Respuesta del propietario a las seis preguntas P1 a P6 y registro en el acta.
5. Retirada de la regla `*.webp` del `.gitignore`, que impedía versionar los 172 logos.
6. Corrección de `Packages.astro`: precios y beneficios conforme a `docs/07` y `docs/11` §7.1, retirada de afirmaciones no respaldadas y sustitución de los botones de WhatsApp por el enlace al plano.
7. Corrección de `InteractivePlano.tsx`: retirada de «lista de espera», selector de paquete Básico por defecto con opción a Oro, recálculo del precio y los 52 stands como Disponibles.
8. Corrección de `ContactFooter.astro`: correo `@gmail.com` sustituido por `ventas@expoinmobiliariayconstruccion.com`.
9. Ampliación de `global.css` con los estilos de los nuevos selectores, y de `.stands-filter-btns` y `.btn-filter-stand`, que se usaban sin estar definidos.
10. Revisión sintáctica por inspección y con recuento de llaves, paréntesis y etiquetas JSX.

**Sin verificar.** La compilación del sitio, por la regla de no instalar nada. Quedan los comandos para hacerla en local.

---

## Entrada 3 · 2026-12-30 · Limpieza de la documentación

**Encargo.** «No codees, primero dejar los docs limpios.»

**Procesos ejecutados.**

1. Revisión de los 12 documentos en busca de decisiones no escritas, referencias rotas y contradicciones internas.
2. Comprobación automatizada de que todas las referencias `docs/NN-*.md` citadas existen como archivo.
3. Comprobación de referencias entre documentos con el mismo método.
4. Comprobación de códigos RF duplicados.
5. Edición de `docs/02`, `03`, `05`, `06`, `09` y `11`, de `AGENTS.md` y de `README.md`.
6. Corrección del desajuste entre la lista de variables permitidas de `docs/09` y las variables realmente usadas por las plantillas.
7. Adición de `docs/11` §11 con las diez decisiones del 2026-12-30, para que la cadena de precedencia viva en un solo documento.

**Resultado.** Ninguna referencia rota, ninguna contradicción abierta y ninguna pregunta pendiente.

---

## Entrada 4 · 2026-12-30 · Fase B1 Núcleo

**Encargo.** «Arranca B1 Núcleo, y crea un documento con el registro de procesos que realizaste.»

**Alcance según `docs/10`.** Base de datos, acceso y roles, usuarios, stands, paquetes, estados, retención, auditoría y configuración. Criterios de aceptación: «Reservas simultáneas: gana una; todas las transiciones de 07 probadas». RF cubiertos: 05, 08, 11, 13, 14, 18, 42, 51.

### Procesos ejecutados, en orden

| # | Proceso | Resultado |
|---|---|---|
| 1 | Comprobación de las dependencias disponibles en el entorno | Ninguna de las necesarias estaba instalada. Se decidió escribir el código completo y dar los comandos de ejecución, sin instalar nada |
| 2 | Creación de la estructura de `backend/` conforme a `docs/13` | 74 archivos, 6.139 líneas de Python |
| 3 | `requirements.txt` con versiones fijas, `Dockerfile`, `alembic.ini`, `.env.example` y `render.yaml` | Secretos solo por variables de entorno; `.env.example` sin valores |
| 4 | Núcleo: `config.py`, `db.py`, `security.py`, `errors.py`, `deps.py` | Argon2id, acceso de 15 min y renovación de 30 días revocable, errores con la forma `{codigo, mensaje, detalles}` |
| 5 | Transcripción de `docs/04` a modelos SQLAlchemy | 28 tablas con UUID, `creado_en`, `actualizado_en` y `evento_id` |
| 6 | Declaración de los índices únicos parciales | Un stand en una sola `operacion_stand` activa, una sola retención vigente, correo y WhatsApp de empresa únicos, y número de transacción único por cuenta de pago |
| 7 | Migración versionada `0001_esquema_inicial` y entorno de Alembic | Esquema completo a partir de los modelos |
| 8 | **Máquina de estados de `docs/07`** en `reservations/states.py` | Las diez filas de la tabla del documento, declaradas como 13 reglas comprobables con sus actores |
| 9 | Módulos `auth`, `users`, `stands`, `packages`, `reservations`, `settings`, `audit` e `internal` | Cada uno con `router → service → repository` y esquemas Pydantic |
| 10 | Servicio de retenciones y operaciones | Retiene todos los stands o ninguno, congela el precio al negociar, extiende, vence, libera y cancela |
| 11 | Carga inicial idempotente en `bootstrap.py` | Evento, 52 stands, 4 paquetes, 20 rubros, 6 FAQ, 6 plantillas en borrador, reglas obligatorias del ChatBot y Admin desde el entorno |
| 12 | Mecanismo de arranque del Admin en `app/crear_admin.py` | Toma correo y contraseña del entorno y obliga a cambiarla al entrar |
| 13 | Escritura de las pruebas | 7 archivos, 1.295 líneas |
| 14 | **Validación de sintaxis** de los 68 archivos Python con `py_compile`, que no requiere dependencias | 0 errores |
| 15 | **Verificación estática de las 369 importaciones internas** con un analizador propio basado en AST | 1 fallo real detectado: `Rubro` se importaba de `catalogo` en vez de `evento`. Corregido y reverificado: 0 fallos |
| 16 | Redacción de `backend/README.md` con instrucciones de ejecución y de prueba | — |

### Decisiones técnicas tomadas durante la fase

| Decisión | Motivo |
|---|---|
| La tabla de estados de `docs/07` se declara como datos, no como `if` repartidos | Cada fila del documento corresponde a una regla y a una prueba. Si cambia `docs/07`, cambia una línea y falla su prueba |
| La vigencia de la retención se materializa en la columna `activa` | Un índice único parcial no admite `now()` porque no es inmutable. El servicio caduca las vencidas dentro de la misma transacción |
| El bloqueo de fila se pide en orden de identificador | Evita interbloqueos cuando dos reservas compiten por varios stands |
| La garantía de unicidad está en el índice, no solo en el código | RNF-01: aunque falle la lógica de aplicación, la base rechaza la segunda reserva |
| El módulo `reservations` agrupa retenciones y operaciones | `docs/06` no lista un módulo `operations`; el panel los llama «Reservas y ventas» |
| El esquema completo de `docs/04` se crea en B1, aunque varios servicios sean de B2 | El primer entregable de B1 es «Base de datos» y las operaciones necesitan la clave foránea de `empresa` |
| Las transiciones disparadas por pagos existen y se prueban en B1, y quien las llama es B2 | El criterio de aceptación exige probar todas las transiciones de `docs/07` |
| Los índices únicos parciales se declaran para PostgreSQL y para SQLite | Las reglas se comprueban en cualquier máquina; la concurrencia real solo en PostgreSQL |

### Lo que NO se pudo verificar

**Las pruebas no se ejecutaron.** El entorno no tiene instalada ninguna de las dependencias del proyecto y el propietario ordenó no instalar nada. En su lugar se hizo verificación estática: 0 errores de sintaxis en 68 archivos y 0 fallos en 369 importaciones internas. **Hasta que no se ejecute `pytest`, la fase B1 no puede darse por aprobada**, conforme a `docs/10`.

### Instrucciones para que el propietario verifique

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env      # completa DATABASE_URL, JWT_SECRET y ADMIN_PASSWORD
alembic upgrade head
pytest -v
```

Y contra PostgreSQL, que es donde se comprueba la concurrencia real:

```bash
DATABASE_URL_TEST=postgresql+psycopg://usuario:clave@localhost:5432/expoinco_test pytest -v
```

Comprobación manual:

```bash
uvicorn app.main:app --reload
curl localhost:8000/health
curl localhost:8000/v1/public/stands | head -c 400
curl -X POST localhost:8000/v1/auth/login -H 'Content-Type: application/json' \
  -d '{"correo":"admin@emc.com","password":"<la de tu .env>"}'
```

### Pendiente que deja esta fase

| Pendiente | Fase |
|---|---|
| Ejecutar las pruebas y confirmar que pasan | B1 |
| Idempotencia por cabecera `Idempotency-Key` (RNF-02) | B2 |
| Turnstile y límite de tasa en formularios públicos (RNF-08) | B4 |
| Empresas, duplicados, asignación, pagos y excepciones | B2 |
| Documentos, PDF y correo saliente | B3 |
| Conexión con Render, Neon, R2, relay de correo y programador externo | Al desplegar |

---

## Plantilla para las próximas entradas

```
## Entrada N · AAAA-MM-DD · <título>

**Encargo.** <qué pidió el propietario y con qué alcance>

**Procesos ejecutados.**
1. <ordenado y concreto>

**Evidencia.** <pruebas ejecutadas, comandos, resultados>

**Decisiones tomadas.** <qué se decidió y por qué>

**Lo que no se pudo verificar.** <con claridad y sin adornos>

**Pendiente.** <qué queda y en qué fase>
```

---

## Entrada 5 · 2026-12-30 · Versiones fijadas y paso del backend a asíncrono

**Encargo.** «Aplica estas versiones, las que requieras», con una lista de 25 dependencias.

**Lectura del encargo.** La lista incluía `sqlalchemy[asyncio]`, `greenlet`, `asyncpg` y `pytest-asyncio`, que solo tienen sentido en una pila asíncrona, mientras que B1 se había escrito en síncrono con `psycopg`. Por eso el trabajo no fue solo fijar versiones: hubo que **convertir el backend entero a asíncrono** para que el código fuera coherente con las dependencias pedidas.

### Procesos ejecutados

| # | Proceso | Resultado |
|---|---|---|
| 1 | Reescritura de `requirements.txt` con las versiones indicadas | 25 dependencias pedidas, todas aplicadas. Se añadió `aiosqlite` y se retiró `psycopg` |
| 2 | Configuración de calidad en `pyproject.toml` y `.pre-commit-config.yaml` | `ruff` (análisis y formato), `mypy` (tipos) y `pre-commit` con `detect-private-key` y prohibición de commits directos a `main` |
| 3 | `app/core/db.py` y `config.py` a motor asíncrono | `create_async_engine`, `async_sessionmaker`, `AsyncSession`, controlador `postgresql+asyncpg` |
| 4 | **Registro estructurado con `structlog`** en `app/core/registro.py` | Procesador que sustituye por `[omitido]` contraseñas, tokens, claves, correos, teléfonos, NIT y razón social en todo evento registrado |
| 5 | **Sentry opcional** en `app/core/observabilidad.py` | Solo se activa si hay `SENTRY_DSN`. `send_default_pii=False`, sin cuerpo de peticiones, y limpieza de `request`, `user` y `cookies` antes de enviar nada |
| 6 | **Normalización de teléfonos con `phonenumbers`** en `app/core/telefonos.py` | Sustituye la validación escrita a mano. Devuelve E.164, asume Bolivia y valida que el número exista |
| 7 | Conversión a asíncrono de los 7 repositorios, los 7 servicios y los 8 routers | 220 corrutinas |
| 8 | Conversión de `bootstrap.py`, `main.py`, `crear_admin.py` y `migrations/env.py` | Arranque con `lifespan`, `asyncio.run` en el comando de Admin y Alembic con motor asíncrono |
| 9 | **Carga explícita de relaciones** donde antes había carga perezosa | En asíncrono el acceso perezoso falla: se revisaron `Paquete.beneficios` y `Operacion.stands` y se añadió `selectinload` y recarga tras confirmar |
| 10 | Conversión de las 7 pruebas y de `conftest.py` | `aiosqlite` en memoria, `httpx.AsyncClient` con `ASGITransport` y `pytest-asyncio` en modo automático |
| 11 | Reescritura de la prueba de concurrencia | De hilos a `asyncio.gather` con un punto de sincronización |
| 12 | Corrección de `README.md`, `.env.example` y `render.yaml` | URL con `asyncpg`, `SENTRY_DSN` y comandos de calidad |

### Verificación ejecutada sin instalar nada

Se escribieron y ejecutaron tres comprobadores propios basados en análisis sintáctico (AST):

| Comprobación | Resultado |
|---|---|
| Compilación de los 71 archivos Python | **0 errores de sintaxis** |
| 377 importaciones internas resueltas contra su módulo de origen | **0 fallos** |
| **Revisor de `async`/`await`**: `await` fuera de función asíncrona, llamada a corrutina sin `await` y `await` sobre función que no es corrutina | **0 fallos** sobre 220 corrutinas y 59 funciones síncronas |

Los dos últimos detectaron fallos reales durante la conversión, que se corrigieron uno a uno: `await` sobre `minutos_de_acceso()` y `parametros_vigentes()`, que son síncronas; llamadas sin `await` en los routers `internal` y `stands`; y `_precio_de_linea`, renombrada en el servicio pero no en su prueba.

### Decisiones tomadas

| Decisión | Motivo |
|---|---|
| Se añadió `aiosqlite==0.21.0`, que no estaba en la lista | Sin un motor SQLite asíncrono no hay forma de ejecutar las pruebas sin un servidor PostgreSQL. Es dependencia de pruebas, no de producción |
| Se retiró `psycopg` de las dependencias | Lo sustituye `asyncpg`, que es el controlador asíncrono de la lista. Mantener los dos sería código muerto |
| `sentry-sdk` se dejó desactivado por defecto y sin datos personales | RNF-05 y `docs/08` prohíben que nombres, razón social, teléfonos, correos y NIT salgan del sistema. Añadir telemetría sin ese control habría sido una fuga |
| `openpyxl` se fijó pero no se usa todavía | Corresponde a los reportes y respaldos en Excel de las fases B2 y B5 (RF-12, RF-23) |

### Lo que NO se pudo verificar

**Sigue sin ejecutarse ninguna prueba ni el propio arranque de la API**, porque la orden de no instalar nada en el entorno sigue vigente. Tampoco se pudo comprobar que las 27 versiones fijadas se resuelvan entre sí sin conflicto: se aplicaron tal como las indicó el propietario. La verificación realizada es sintáctica y estática, y **no sustituye a ejecutar**.

### Pendiente

| Pendiente | Fase |
|---|---|
| Instalar dependencias y ejecutar `pytest` contra PostgreSQL | B1 |
| Ejecutar `ruff check`, `mypy app` y corregido lo que salga | B1 |
| Confirmar que las 27 versiones se resuelven sin conflicto entre sí | B1 |

---

## Entrada 6 · 2026-12-30 · Guía de arranque del backend

**Encargo.** «Crea un documento de guía de arranque, donde apliques los comandos para ejecutarlos en docker, PostgreSQL, etc. para el backend.»

**Procesos ejecutados.**

| # | Proceso | Resultado |
|---|---|---|
| 1 | Lectura de las rutas reales de la API, del `Dockerfile`, de `.env.example` y de las variables que lee `app/core/config.py` | La guía se escribió contra el código existente, no contra lo supuesto |
| 2 | Creación de `backend/docker-compose.yml` | Servicios `db` (PostgreSQL 16 Alpine con volumen y `pg_isready`) y `api` (con `healthcheck` sobre `/health`). Ninguna contraseña escrita: todas con la forma `${VARIABLE:?mensaje}`, que detiene Docker y dice cuál falta |
| 3 | Ampliación de `backend/.env.example` | Añadidos `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_PORT`, `API_PORT` y `JWT_ALGORITMO`, este último detectado como no documentado |
| 4 | Redacción de `docs/16-guia-arranque.md`, 16 secciones | Requisitos, `.env`, tres opciones de arranque, administrador, datos iniciales, migraciones, pruebas, PDF, tareas programadas, recorrido de comprobación, calidad, despliegue en Render y Neon, problemas frecuentes y recordatorios de seguridad |
| 5 | **Verificación de que las rutas citadas existen en el código** | 12 rutas comprobadas. La única discrepancia aparente, `/v1/public/retenciones/{token}`, resultó ser un falso positivo del comprobador: la ruta existe y el ejemplo es correcto |
| 6 | Verificación de que los comandos `python -m ...` citados existen | `app.crear_admin`, `app.bootstrap`, `app.core.db` y `app.main`, todos existentes |
| 7 | **Cotejo de los 25 campos de `Settings` contra `.env.example` y `docker-compose.yml`** | Ninguno sin documentar ni sin pasar al contenedor, tras añadir `JWT_ALGORITMO` |
| 8 | Validación del YAML de `docker-compose.yml` | Correcto: servicios `db` y `api`, volumen `datos_pg` |
| 9 | Búsqueda de contraseñas escritas en los archivos nuevos | Ninguna. Solo marcadores y referencias a `.env` |
| 10 | Comprobación de que `.env` está cubierto por `.gitignore` | Confirmado en la línea 10 |
| 11 | Actualización de `README.md`, `AGENTS.md`, `backend/README.md` y `docs/14` | La guía queda indexada y referenciada |

**Decisiones tomadas.**

| Decisión | Motivo |
|---|---|
| Ninguna variable del `docker-compose.yml` lleva valor por defecto para contraseñas | AGENTS.md prohíbe secretos en el repositorio. La sintaxis `${VAR:?mensaje}` obliga a definirla en `.env` y falla con un mensaje claro |
| La URL de la base dentro de Docker usa `db` como servidor, y en local `localhost` | Es el error más común al empezar con contenedores. Queda explicado y recogido en problemas frecuentes |
| Se documentan tres opciones de arranque, no una | Docker completo, base en Docker con API en local, y todo en local, porque no todo el mundo tiene lo mismo instalado |

**Lo que no se pudo verificar.** **No se ejecutó ninguno de los comandos de la guía**, por la orden vigente de no instalar nada en el entorno: no hay Docker, ni PostgreSQL, ni las dependencias de Python. Lo verificado es que cada ruta, cada módulo, cada variable de entorno y cada nombré de tabla citados existen realmente en el código. La guía es fiel al código, pero **no está probada en una máquina limpia**.

**Pendiente.** Ejecutar la guía de principio a fin en una máquina con Docker y corregir lo que falle.
