# Backend EXPOINCO · Fase B1 Núcleo

API FastAPI **asíncrona** de la Plataforma Comercial EXPOINCO. Única que escribe en la base de datos.
Interfaz, mensajes y nombres en español. Fechas en UTC. Dinero en decimal con 2 decimales.

Pila: FastAPI + Pydantic v2 + SQLAlchemy 2 asíncrono con `asyncpg` + Alembic sobre PostgreSQL.
Registro estructurado con `structlog` que omite datos personales, y Sentry opcional y sin PII.

> **Guía completa de arranque, con Docker, PostgreSQL, migraciones, pruebas y solución de problemas: [`docs/16-guia-arranque.md`](../docs/16-guia-arranque.md).**

## Puesta en marcha en local

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # completa DATABASE_URL, JWT_SECRET, ADMIN_*
alembic upgrade head          # crea el esquema de docs/04
python -m app.crear_admin     # crea el Admin inicial desde el entorno
uvicorn app.main:app --reload
```

La URL de la base usa el controlador asíncrono:

```
DATABASE_URL=postgresql+asyncpg://usuario:clave@localhost:5432/expoinco
```

La carga inicial (evento, 52 stands, 4 paquetes, rubros, FAQ, plantillas en borrador y
reglas del ChatBot) es idempotente y se ejecuta sola al arrancar la API.

## Pruebas

```bash
cd backend
pytest -v                                   # SQLite en memoria con aiosqlite
DATABASE_URL_TEST=postgresql+asyncpg://usuario:clave@localhost:5432/expoinco_test pytest -v
```

La segunda forma es la buena: la prueba de concurrencia real solo se ejecuta contra
PostgreSQL, que es el motor de producción.

## Comprobación manual rápida

```bash
curl localhost:8000/health
curl localhost:8000/ready
curl localhost:8000/v1/public/stands | head -c 400
curl -X POST localhost:8000/v1/auth/login -H 'Content-Type: application/json' \
  -d '{"correo":"admin@emc.com","password":"<la de tu .env>"}'
```

## Estructura

`app/core` configuración, base asíncrona, seguridad, errores, registro y observabilidad · `app/models` transcripción de docs/04 ·
`app/modules` un módulo por área, con `router → service → repository` · `migrations` Alembic ·
`tests` una prueba por cada regla de docs/07.

## Lo que garantiza este núcleo

- Ningún stand se compromete dos veces: bloqueo de fila más índices únicos parciales.
- Las diez filas de la tabla de estados de docs/07 están declaradas como datos y probadas.
- El bloqueo no vence; la negociación sí, y vuelve a Bloqueado.
- La retención del formulario no es un estado y caduca sola.
- Toda escritura deja auditoría en la misma transacción, sin datos sensibles.
- El registro nunca escribe contraseñas, tokens, correos, teléfonos ni NIT.
- La API valida rol y propiedad; ocultar un botón no es seguridad.


## Calidad de código

```bash
ruff check .          # análisis y orden de importaciones
ruff format .         # formato
mypy app              # tipos
pre-commit install    # hooks antes de cada commit, incluye detect-private-key
```
