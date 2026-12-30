# Arquitectura a organizar

## Plataforma Comercial EMC Expo El Alto 2027

---

## 1. Componentes

| Componente | Responsabilidad |
|---|---|
| Sitio público | Plano, paquetes, formulario corto, chat, WhatsApp. Lee de `/v1/public`; **la página existente no se reconstruye** |
| Panel | App Astro con islas interactivas en `panel.dominio`, responsive |
| API FastAPI (Render) | **Toda la lógica de negocio**; única que escribe en la base de la aplicación |
| PostgreSQL (Neon) | Fuente de verdad y auditoría |
| Cloudflare R2 | Comprobantes, contratos subidos y respaldos |
| Hostinger | Dominio, sitio y panel estático, buzón SMTP de EMC |

### Dominios y disponibilidad

- `dominio`, `panel.dominio` y `api.dominio` comparten dominio raíz (cookie httpOnly del refresh token). CORS estricto.
- El plano se actualiza mediante consultas requeridas.
- `/health` no toca la base; `/ready` sí.

### Estructura del repositorio

```
emc-producciones/
├── render.yaml
├── AGENTS.md
├── README.md
├── docs/
├── backend/
│   ├── Dockerfile · requirements.txt · alembic.ini
│   ├── app/  (main.py · core/ · modules/)
│   │   modules/: auth users stands packages companies leads reservations pricing imports
│   │             duplicates assignment templates documents outbound chat faq llm_router
│   │             notifications reports settings audit internal
│   ├── migrations/
│   └── tests/
├── templates/
├── design/
├── frontend/  (Astro: sitio y panel admin)
└── wa_replyflow/   (App de ejecutivo)

```

Cada módulo: `router → service → repository` con esquemas Pydantic. `internal/` solo tiene routers delgados que llaman a los servicios existentes.

---
