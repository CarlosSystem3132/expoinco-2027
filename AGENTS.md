# AGENTS.md

## Lectura obligatoria
README → docs/11 → docs/07 → docs/10. Después, el documento del área que se vaya a tocar. `docs/13-arquitectura-requerida.md` fija la estructura del repositorio, `docs/14-acta-decisiones.md` registra el cierre de decisiones y el estado de los hallazgos, `docs/15-registro-procesos.md` es la bitácora de lo ejecutado y `docs/16-guia-arranque.md` explica cómo poner en marcha el backend.

## Cómo trabajar
1. Desarrolla **por fases** (docs/10). No inicies una fase sin cumplir los criterios de la anterior.
2. No inventes reglas de negocio, precios, cláusulas legales ni datos de stands. Si falta un insumo (docs/11 §3), usa un dato de prueba marcado `DEMO`, dilo en tu informe y nunca lo publiques.
3. Si el código contradice los documentos, informa la contradicción antes de cambiar la regla.
4. Todo cambio de regla actualiza su documento.
5. Las decisiones del propietario se registran en docs/11 y en docs/14 antes de aplicarse.
6. Al terminar cada fase o encargo, añade su entrada en `docs/15-registro-procesos.md`.

## Obligaciones técnicas
- Solo la API modifica stands, precios, pagos y ventas.
- Cada cambio de stand: transacción, verificación de versión y evento de auditoría.
- La API valida permisos y propiedad; ocultar un botón no es seguridad.
- Secretos en variables de entorno o almacenamiento cifrado. Nunca en el repositorio ni en logs.
- Migraciones versionadas. Pruebas para cada regla de docs/07.
- Interfaz y mensajes en español. Zona America/La_Paz; fechas guardadas en UTC.
- Dinero en decimal con 2 decimales, nunca coma flotante.

## Repositorio
Estructura completa en `docs/13-arquitectura-requerida.md`: `render.yaml` · `AGENTS.md` · `README.md` · `docs/` · `backend/` (FastAPI: `Dockerfile`, `requirements.txt`, `alembic.ini`, `app/main.py`, `app/core/`, `app/modules/`, `migrations/`, `tests/`) · `frontend/` (Astro: sitio y panel) · `wa_replyflow/` (app del ejecutivo) · `templates/` · `design/` (referencia inmutable) · `insumos/` (insumos del propietario)

Cada módulo del backend: `router → service → repository` con esquemas Pydantic. `internal/` solo tiene routers delgados que llaman a los servicios existentes.

## Al terminar cada fase
Entrega: qué se hizo, códigos RF cubiertos, pruebas ejecutadas, pendientes e instrucciones para probar.


## Reglas de código y estructura (innegociables)

- Estructura definida y clara.
- Nada de código duplicado, redundante ni innecesario.
- Código limpio; funciones reutilizables centralizadas.

## Reglas de desarrollo

- No reconstruir la página web existente.
- Analizar primero el código fuente Astro existente.
- Reutilizar la estructura y el diseño actuales.
- Agregar únicamente los módulos faltantes.
- Todo responsive; detalles y formularios en ventanas flotantes.
- Mantener el código modular, tipado y documentado.
