# 06 · Arquitectura

```mermaid
flowchart LR
  W[Sitio Astro · Hostinger] --> A[API FastAPI · Render]
  P[Panel Astro · panel.dominio] --> A
  M[App wa_replyflow + SQLite · Android y Windows] --> A
  M <--> WA[Notificaciones de WhatsApp]
  M --> IA[Proveedores de IA del ejecutivo]
  A --> IAA[Proveedores de IA del Admin]
  A --> DB[(PostgreSQL · Neon)]
  A --> R2[(Cloudflare R2)]
  A --> RL[Relay de correo · Hostinger]
  RL --> SMTP[Buzón ventas@]
  C[Programador externo] --> A
```

## Componentes
| Parte | Elección |
|---|---|
| Sitio | Astro existente en Hostinger; lee `/v1/public`; no se reconstruye |
| Panel | App Astro con islas interactivas en `panel.dominio` |
| API | Python, FastAPI, Pydantic, SQLAlchemy, Alembic; en Render; única que escribe en la base |
| Base | PostgreSQL en Neon |
| Archivos | Cloudflare R2: comprobantes, contratos subidos y respaldos |
| App | Flutter + SQLite; motor Kotlin existente. Android existe; Windows es desarrollo nuevo |
| PDF | WeasyPrint (versión fija), layouts `templates/layouts/expoinco/`, Carta y A4 |

`dominio`, `panel.dominio` y `api.dominio` comparten dominio raíz (cookie httpOnly del token de renovación) con CORS estricto. `/health` no toca la base; `/ready` sí.

## Restricciones del plan gratuito
- Render gratuito bloquea SMTP (puertos 25, 465 y 587). La API entrega cada correo por HTTPS autenticado a un relay en Hostinger, que envía por el buzón `ventas@`. Alternativa: API de correo por HTTPS o instancia pagada.
- Render gratuito suspende el servicio tras 15 minutos sin tráfico y no incluye cron. Un programador externo llama a `/v1/internal/*` con secreto.
- Antes de vender en producción se evalúa la instancia pagada.
- Verificar en la fase 0 el relay, el programador y los límites de Neon y R2.

## Módulos del backend
auth, users, stands, packages, companies, leads, reservations, pricing, imports, duplicates, assignment, templates, documents, outbound, chat, faq, llm_router, notifications, reports, settings, audit, internal. Cada uno: `router → service → repository`; `internal` solo llama a servicios existentes.

## API (prefijo /v1)
| Ruta | Uso |
|---|---|
| POST /auth/login, /refresh, /logout | Sesión |
| GET /public/evento, /stands, /paquetes, /promociones, /faq | Web |
| POST /public/retenciones, /reservas, /contactos, /chat · DELETE /public/retenciones/{token} | Web |
| GET /public/enlaces/{token} | QR, contrato modelo, propuesta, constancia |
| GET /sync?desde= | Cambios para la app |
| /empresas (+ /importar, /seguimiento) | Cartera |
| GET /stands, /paquetes, /plantillas, /conocimiento | Catálogos |
| POST /operaciones · /{id}/negociar, /stands, /pagos, /cancelar, /extender, /liberar, /cancelar-parcial | Venta |
| POST /admin/pagos/{id}/conciliar, /anular · /admin/ejecutivos/{id}/baja | Excepciones |
| /documentos (+ /{id}/enviar) | PDF y correo |
| /perfil-ia, /agente/acciones | Ejecutivo y su agente |
| /admin/agente/propuestas · /{id}/aprobar, /descartar · /analizar · /proveedores | Agente del Admin |
| /notificaciones, /conversaciones, /reportes, /admin/* | Operación y panel |
| POST /internal/* | Tareas programadas |

Errores: `{codigo, mensaje, detalles}`; 401, 403, 404, 409 (conflicto de stand o versión), 422, 429. Toda ruta `/admin/*` exige rol Admin.

## Sincronización
La app consulta `/sync` cada 30 s en primer plano y al recibir un mensaje; antes de ofrecer o bloquear un stand consulta en vivo.

## Tareas programadas
Cada minuto: vencimientos de negociaciones y retenciones, avisos, cola de correo. Cada día: cuotas, respaldo, alerta de no asignadas y análisis del agente del Admin. Son repetibles sin duplicar. Los bloqueos no vencen.

## Seguridad y despliegue
Acceso corto (15 min) y renovación (30 días) revocable; bloquear un usuario cierra sesiones.

**Variables de entorno del servidor** (nunca en el repositorio): base de datos, secretos JWT, URL y secreto del relay de correo, R2, Turnstile, URL públicas, secreto de tareas y clave maestra de las claves de IA del Admin.

**Se registran desde el panel Admin, cifrados y sin volver a mostrarse:** la contraseña del buzón `ventas@` y sus topes diarios (09), y las claves de IA de EMC (04, 08, RF-40). Las claves de IA de cada ejecutivo se guardan solo en su dispositivo y no llegan a la API (RNF-04).

**Fuera de la plataforma:** los registros SPF, DKIM y DMARC del dominio se configuran en el DNS.

Entornos de prueba y producción separados. Android: APK firmado; Windows: instalador; ambos respetan la versión mínima de la API.

## Agentes
El agente del ejecutivo corre en la app; solo el teléfono ejecuta. La ejecución periódica usa WorkManager (mínimo 15 minutos, sin hora garantizada). El agente del Admin corre en la API.
