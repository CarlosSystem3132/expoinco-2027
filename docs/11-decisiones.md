# 11 · Decisiones e insumos

## 1. Aprobadas por el propietario
Las 41 propuestas de la ronda de preguntas, con estos cambios: paquetes de 2 stands (6, 8); alerta de cuota también al ejecutivo (11); el ejecutivo solo aplica descuentos permitidos (14); el ejecutivo también limpia seguimiento (18); origen whatsapp/chat/local (19); CSV sin aprobación (22); apps independientes que consumen reglas del Admin (26); sin API de WhatsApp (28); nutrición y recordatorio (30); correo único del Admin sin leer respuestas (32); backend gratuito para pruebas, APK directo (36, 37); fases sin fechas (41).

## 2. Detalles completados al redactar (vigentes salvo que el propietario los cambie)
1. Tecnología de 06.
2. El precio de un paquete reemplaza el de sus stands.
3. Orígenes del formulario: ver sección 6.
4. La extensión de negociación dura 3 días.
5. Un bloqueo creado por el bot pasa a negociación cuando el cliente confirma con el código.
6. Sustituido por la sección 6 (sin máximo).
7. Sustituido por la sección 6 (sin máximo).
8. Nutrición: 7 días, máximo 3.
9. Venta iniciada a menos de 15 días de la feria: solo contado.
10. Solo el Admin edita el total.
11. Sincronización cada 30 s; pausa de derivación 2 h; sesiones de 15 min y 30 días; respaldo con retención de 14 días.
12. WhatsApp normal y Business.
13. El ChatBot responde desde el teléfono; el escritorio lo configura y supervisa.
14. Lo propio del ejecutivo se respalda en la API, privado para él; las claves de IA de los ejecutivos no.
15. Los agentes preparan y el usuario aprueba (nivel Preparar por defecto). Ver sección 4.

## Correcciones posteriores (prevalecen sobre la sección 1)
API en FastAPI con PostgreSQL; panel en Astro dentro del proyecto existente; app Flutter con SQLite, móvil Android y escritorio Windows (pregunta 33). La app es completa, con ChatBot e IA; la IA es además un agente de ventas y marketing. Plantillas base en Carta y A4.

## 3. Insumos (no son documentos; van en `insumos/` o el repositorio)
| Insumo | Fase | Quién | Estado al 2026-12-30 |
|---|---|---|---|
| Código Astro | 0 | Propietario | Entregado, en `frontend/` |
| Proyecto Flutter completo, incluida `android/` | 0 | Propietario | Entregado, en `wa_replyflow/`; es el modelo inicial y se corrige según documentos (fase A1) |
| 52 stands: área, sector, precio, estado actual (verificar contra Astro) | 2 | Propietario | **Resuelto.** 52 stands de 9 m², todos Disponible, con los sectores del plano del sitio y 98 USD por m². Se cargan como datos iniciales y el Admin los edita |
| Beneficios y precios de paquetes, Básico, Oro, Platino y Diamante | 2 | Propietario | **Resuelto.** Los de `07` y §7.1. Se cargan como datos iniciales y el Admin los edita. El Básico no se anuncia en el sitio porque todo stand lo incluye por defecto |
| Datos legales, NIT, cuentas, QR, logo | 2 | Propietario | Los registra el Admin en el panel. No se precargan |
| Clave del buzón ventas@, acceso DNS y hosting para el relay | 5 | Propietario | La clave del buzón la registra el Admin en el panel, cifrada. El acceso DNS (SPF, DKIM, DMARC) y el del hosting quedan fuera de la plataforma y se entregan al desplegar |
| Plantillas base Carta y A4 (entregadas) | 5 | Propietario | Entregadas y verificadas, en `templates/layouts/expoinco/`. Se cargan en borrador; el Admin las edita y publica |
| Cláusulas de contrato y textos revisados legalmente | 5 | Propietario | Aprobadas. Las registra y publica el Admin en el panel |
| Base inicial de empresas y FAQ | 4 y 8 | Propietario | **Empresas: no se aplica, el sistema arranca limpio.** FAQ: se carga un juego inicial editable para el chat web |
| Catálogo de rubros | 2 | Propietario | **Resuelto.** Se toma el catálogo ya publicado en el sitio y el Admin lo edita |
| Imágenes de logos de empresas y auspiciadores | 4 | Propietario | Existen en local. El `.gitignore` ya no las excluye y el propietario las versiona |
| Claves de IA | 7 | Cada ejecutivo, en su app | Sin cambios. Nunca llegan a la API |
| Claves de IA de EMC para el panel | 7 | Admin, en el panel | Sin cambios. Cifradas en el servidor |

## 4. Agentes de IA (aprobado el 2026-12-28)
Agente del ejecutivo con catálogo de acciones y niveles de autonomía; agente de supervisión en el panel Admin con enrutador en la API. Ambos con «Preparar» por defecto y sin presupuesto para IA.

## 5. Decisiones del 2026-12-29 (prevalecen sobre las anteriores)
1. El bloqueo no vence; el ejecutivo cambia el estado y el agente sugiere liberar o cambiar de estrategia.
2. Empresa duplicada si coincide correo o WhatsApp: no se guarda.
3. Aprobadas: congelamiento de precio, anulación de pagos, conciliación, baja de ejecutivo, cambio y cancelación parcial, tipo de cambio.
4. El desarrollo va por fases, sin fechas. La guía de usuario se rehace cuando los documentos estén definidos.

### Detalles completados al redactar (aprobados, a–s)
- a. El precio se congela al iniciar la negociación, no al bloquear.
- b. Un pago cambia el estado al registrarse; la conciliación es posterior.
- c. Efecto de la anulación sobre el estado y plazo nuevo de 3 días.
- d. Permisos y recálculo del cambio de stand y la cancelación parcial.
- e. Reserva web de una empresa existente: se vincula; si los datos apuntan a dos empresas, se rechaza.
- f. La negociación conserva su plazo de 3 días.

## 6. Correcciones de flujos aprobadas (prevalecen sobre las anteriores)
1. Reserva por stand (Básico u Oro) o por paquete: Oro 1 stand, Platino 2, Diamante 3; el precio del paquete incluye los stands.
2. Sin máximo de stands por empresa.
3. Retención de 10 minutos durante el formulario; duplicados antes de cambiar el estado; al confirmar, Bloqueado (web: «Reservado»).
4. Negociación vencida vuelve a Bloqueado; la cancelada, a Disponible.
5. El ChatBot envía cuentas, QR, modelo de contrato y propuestas oficiales; elegir pago inicia la negociación.
6. Orígenes: web, whatsapp_web, whatsapp, chat, local.

### Detalles completados al redactar (aprobados, a–s)
- g. «Sin máximo» elimina también el límite de un bloqueo activo por empresa.
- h. Cancelación parcial: 2 stands restantes pasan a Platino; 1, a Básico u Oro.
- i. El precio de cada paquete es fijo, sin importar los stands elegidos.

## 7. Decisiones tras revisar los archivos del proyecto
1. Precios iniciales de la plantilla oficial (Oro 1.800, Platino 2.850, Diamante 3.800, 98 USD/m²), editables por el Admin. La web actual es solo referencia.
2. Diamante incluye 3 stands; libre elección de ubicación.
3. Botón flotante: formulario y asignación equitativa con `wa.me` del ejecutivo asignado. Sin lista de espera.
4. Correo de envío: ventas@. Textos de plantillas: ejemplos que el Admin edita y publica.
5. El ChatBot no lee imagen ni PDF de constancia; lee o pide el código.
6. Arquitectura de `docs/13-arquitectura-requerida.md` (Render, Neon, R2, panel.dominio, estructura del repositorio).

### Detalles completados al redactar (aprobados, a–s)
- j. Aviso al ejecutivo cuando llega una foto o archivo.
- k. En Platino y Diamante la cantidad de stands (2 y 3) reemplaza la línea «Stand de 3x3 m incluido» de la plantilla.
- l. Relay de correo en Hostinger y programador externo, por las restricciones del plan gratuito de Render.
- m. Básico usa la descripción de equipamiento de la plantilla.
- n. Se añade `stands[]` a las variables de plantilla; una hoja limita cuántos stands caben en un documento.

## 8. Invitaciones y estrategia (prevalece sobre las anteriores)
Sin envío automático de invitaciones. El agente prepara la estrategia por empresa nueva y el ejecutivo la aplica manualmente. Todo correo sale del buzón de EMC.

### Detalles completados al redactar (aprobados, a–s)
- o. El nivel «Automático» del agente deja de enviar correos: solo crea tareas y avisos.
- p. La lista base de acciones se genera sin IA y el análisis diario la ajusta.

## 9. Nutrición (prevalece sobre las anteriores)
El agente revisa el seguimiento de la cartera y prepara invitación, nutrición, propuesta u otra acción. El ejecutivo la envía manualmente. No hay correos comerciales automáticos.

### Detalles completados al redactar (aprobados, a–s)
- q. Se mantienen 7 días y máximo 3 para proponer la nutrición.
- r. El recordatorio por WhatsApp también lo envía el ejecutivo.
- s. La nutrición pasa de la fase 8 a la fase 7, con el agente.

## 10. Orden de desarrollo y aprobación
Aprobados los detalles a–s. El desarrollo va en este orden: backend completo y probado, luego frontend web (panel Admin y sitio), luego app del ejecutivo.

## 11. Decisiones del 2026-12-30 (prevalecen sobre las anteriores)

Cierre de decisiones antes de iniciar el backend. El detalle, la trazabilidad y las correcciones ya aplicadas al código están en `14-acta-decisiones.md`.

1. **Documentos.** Los documentos son correctos y vigentes. Ante contradicción con el código, mandan los documentos.
2. **Stands.** El evento tiene 52 stands de 9 m², todos Disponible. Los 6 que el sitio mostraba como reservados eran datos de prueba.
3. **Paquete Básico.** No se anuncia en la sección comercial del sitio porque todo stand lo incluye por defecto. Al seleccionar un stand en el plano se muestra con el Básico por defecto, sus beneficios y la opción de elegir Oro, que también es de un solo stand. El Básico sí se administra en el panel (RF-05).
4. **Administración desde el panel.** Los paquetes, los datos legales, el NIT, las cuentas bancarias, los QR, el logo, las cláusulas de contrato, los textos legales, la contraseña del buzón `ventas@` y las claves de IA de EMC se registran y publican desde el panel Admin, cifrados y sin volver a mostrarse. El sistema no los trae precargados.
5. **Arranque limpio solo de empresas.** No se carga base inicial de empresas. Sí se cargan como datos iniciales, editables desde el panel: los 52 stands, los 4 paquetes con sus beneficios, el catálogo de rubros, un usuario Admin, las plantillas en borrador, las reglas oficiales del ChatBot y un juego inicial de FAQ para el chat web.
6. **Usuario Admin inicial.** Se crea con un mecanismo de arranque, con correo y contraseña tomados de variables de entorno. Cambio obligatorio de contraseña en el primer inicio de sesión.
7. **WhatsApp, sin números fijos y sin API.** El Admin crea al ejecutivo con su correo, contraseña y WhatsApp. En las reservas, en el botón flotante y en el chat, el sistema devuelve el enlace `wa.me` del ejecutivo asignado, la empresa abre WhatsApp en el navegador y queda redirigida al número de su ejecutivo. Si el navegador bloquea la apertura, se muestra el botón «Abrir WhatsApp» con el mismo enlace. Por eso no se requiere la API de WhatsApp ni hay números fijos en el sitio. Se confirma §7.3 y RF-15.
8. **Contenido del sitio que no forma parte de los requerimientos.** Las cifras de impacto, el listado de empresas y auspiciadores, las sedes mencionadas y la identificación corporativa publicadas en la página existente **no se tocan**: no forman parte de los requerimientos de esta plataforma y quedan fuera de su alcance.
9. **Imágenes.** Los logos de empresas y auspiciadores existen en local. El `.gitignore` ya no los excluye y el propietario los versiona.
10. **App del ejecutivo.** `wa_replyflow/` es el modelo inicial y se le aplican las correcciones que ordenan los documentos en su fase, empezando por retirar las reglas de ejemplo con precios y dirección ficticios, añadir el permiso `INTERNET` y sustituir la declaración de privacidad absoluta (§8).

## 12. Decisión del 2026-12-30 (tarde): arranque de B2

1. **B2 Cartera y ventas arranca antes de la ejecución de la prueba de concurrencia contra PostgreSQL**, por autorización expresa del propietario («confirmo, arranca B2»). La verificación de B1 contra PostgreSQL (`test_07`, `DATABASE_URL_TEST`) queda como pendiente del propietario y su resultado se registra en `docs/15`; si fallara, B2 se detiene hasta corregir B1. El orden de `docs/10` se altera solo en este punto y solo por esta autorización.
