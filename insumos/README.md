# insumos/

Insumos entregados por el propietario (docs/11 §3). **No son documentos**: son los archivos
fuente con los que trabaja la plataforma. Su estado y su fase asociada se registran en la
tabla de insumos de `docs/11-decisiones.md` §3.

Qué va aquí, según docs/11 §3:

| Insumo | Fase | Estado |
|---|---|---|
| Código Astro del sitio | 0 | Entregado; vive en `frontend/` |
| Proyecto Flutter completo, incluida `android/` | 0 | Entregado; vive en `wa_replyflow/` (modelo inicial) |
| Plantillas base Carta y A4 | 5 | Entregadas; viven en `templates/layouts/expoinco/` |
| 52 stands: área, sector, precio, estado | 2 | Resuelto (docs/11 §3); se cargan como datos iniciales |
| Datos legales, NIT, cuentas, QR, logo | 2 | Los registra el Admin en el panel; no se precargan |
| Cláusulas de contrato y textos legales | 5 | Aprobadas; las registra y publica el Admin |
| Claves de IA | 7 | De cada ejecutivo, en su app; nunca llegan a la API |

Los insumos ya entregados viven en sus carpetas definitivas (`frontend/`, `wa_replyflow/`,
`templates/`). Esta carpeta queda para los que el propietario entregue en adelante.

**Ningún secreto se guarda aquí** (AGENTS.md): claves, contraseñas y credenciales van en
variables de entorno o cifradas en el servidor.
