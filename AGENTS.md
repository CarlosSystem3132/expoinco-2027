# AGENTS.md

## Lectura obligatoria
README → docs/11 → docs/07 → docs/10. Después, el documento del área que se vaya a tocar.

## Cómo trabajar
1. Desarrolla **por fases** (docs/10). No inicies una fase sin cumplir los criterios de la anterior.
2. No inventes reglas de negocio, precios, cláusulas legales ni datos de stands. Si falta un insumo (docs/11 §3), usa un dato de prueba marcado `DEMO`, dilo en tu informe y nunca lo publiques.
3. Si el código contradice los documentos, informa la contradicción antes de cambiar la regla.
4. Todo cambio de regla actualiza su documento.

## Obligaciones técnicas
- Solo la API modifica stands, precios, pagos y ventas.
- Cada cambio de stand: transacción, verificación de versión y evento de auditoría.
- La API valida permisos y propiedad; ocultar un botón no es seguridad.
- Secretos en variables de entorno o almacenamiento cifrado. Nunca en el repositorio ni en logs.
- Migraciones versionadas. Pruebas para cada regla de docs/07.
- Interfaz y mensajes en español. Zona America/La_Paz; fechas guardadas en UTC.
- Dinero en decimal con 2 decimales, nunca coma flotante.

## Repositorio
`frontend/` (Astro: sitio y panel) · `backend/` (FastAPI, módulos `router → service → repository`) · `wa_replyflow/` (app del ejecutivo) · `templates/` · `design/` (referencia inmutable) · `docs/` · `insumos/` · `render.yaml`

## Al terminar cada fase
Entrega: qué se hizo, códigos RF cubiertos, pruebas ejecutadas, pendientes e instrucciones para probar.
