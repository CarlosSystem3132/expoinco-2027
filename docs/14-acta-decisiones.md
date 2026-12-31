# 14 · Acta de cierre de decisiones (2026-12-30)

Documento interno de desarrollo. Registra lo decidido por el propietario antes de iniciar el backend, las contradicciones detectadas en la fase P0 y cómo se resuelven, y las decisiones técnicas que toma la IA desarrolladora salvo veto.

Precedencia sin cambios: 07 → 05 → 02 → resto, con las secciones 5 a 11 de `11-decisiones.md` prevalentes sobre las anteriores. **Ante contradicción entre el código y los documentos, mandan los documentos.**

## 1. Decisiones del propietario (2026-12-30)

| # | Tema | Decisión |
|---|---|---|
| D1 | Inventario de stands | El evento tiene 52 stands de 9 m². Los 6 marcados como reservados en la web son **solo prueba**: los 52 están Disponible |
| D2 | Paquetes en la web | La página muestra 3 paquetes. El paquete Básico no se muestra comercialmente porque todo stand lo tiene por defecto |
| D3 | Administración de paquetes | Los paquetes se administran desde el panel Admin, respetando los documentos |
| D4 | Datos legales, NIT, cuentas bancarias, QR y logo | Se registran desde el panel Admin. El sistema no los trae precargados |
| D5 | Buzón `ventas@` | La clave del buzón se registra desde el panel Admin |
| D6 | Cláusulas de contrato y textos legales | Ya están aprobadas. Se registran y publican desde el panel Admin |
| D7 | Base inicial de empresas | **No se aplica. El sistema arranca limpio** |
| D8 | Claves de IA | Se registran desde el panel Admin |
| D9 | WhatsApp, sin números fijos y sin API | El Admin crea al ejecutivo con su correo, contraseña y WhatsApp. En las reservas, en el botón flotante y en el chat, el sistema devuelve el enlace `wa.me` del ejecutivo asignado; la empresa abre WhatsApp en el navegador y queda redirigida a ese número. Si el navegador bloquea la apertura, se muestra el botón «Abrir WhatsApp» con el mismo enlace. Por eso no se requiere la API de WhatsApp ni hay números fijos en el sitio |
| D10 | Imágenes ausentes | Los 172 logos de empresas y auspiciadores existen en local y **no se subieron al repositorio a propósito** |
| D11 | Documentos | Los documentos son correctos y vigentes |
| D12 | App del ejecutivo | `wa_replyflow/` es el modelo inicial; se le aplican las correcciones que ordenan los documentos |

## 2. Efecto sobre los hallazgos de P0

| Hallazgo | Resolución |
|---|---|
| H1 · 172 imágenes ausentes en el repo | No es un fallo del sitio. **Sí era un bloqueo del repositorio**: el `.gitignore` contenía `*.webp`. **Corregido el 2026-12-30**: regla retirada, el propietario versiona las imágenes (P4) |
| H2 · Precios de paquetes de la web (2.500 / 4.500 / 7.500) | **Corregido el 2026-12-30** (P6). Rigen los de `11-decisiones.md` §7.1: Básico 98 USD/m² (882), Oro 1.800, Platino 2.850, Diamante 3.800, editables por el Admin (D3) |
| H3 · «Consultar lista de espera» | **Corregido el 2026-12-30** (P6). `03-pantallas.md` §2 y `11-decisiones.md` §7.3: sin lista de espera |
| H4 · Dos números de WhatsApp fijos | **Pendiente de la fase W4, y ya no requiere decisión.** D9 y `11` §11.7 ordenan usar el `wa.me` del ejecutivo asignado, lo que exige la API de asignación (RF-15). Los números fijos que hoy tiene el sitio se retiran en esa fase; no hace falta elegir entre los dos |
| H5 · Stands y precios escritos a mano, 6 reservados | **Corregido parcialmente el 2026-12-30**: los 52 stands quedan como Disponibles (D1). El inventario definitivo vive en la API (RF-13, RF-17), fase W4 |
| H6 · Cifras, sedes, auspiciadores y LLC ID publicados | **Cerrado: no se toca.** Decisión del propietario del 2026-12-30 (`11` §11.8): esas cifras, el listado de empresas y auspiciadores, las sedes mencionadas y la identificación corporativa no forman parte de los requerimientos y quedan fuera del alcance de esta plataforma |
| H7 · Correo `@gmail.com` y redes genéricas | **Corregido el 2026-12-30** (P6): el correo publicado es `ventas@expoinmobiliariayconstruccion.com` |
| H8 · Reglas de ejemplo del ChatBot (`$150 / $280 / $450`, «Av. Principal #123») | Incorrecto. `08-agente-ia.md`: se eliminan y se cargan las oficiales. Se corrige en la fase A1 (D12) |
| H9 · App sin permiso `INTERNET` y declaración «100 % offline» | Incorrecto. `08-agente-ia.md`: se añade el permiso y se reemplaza la declaración. Se corrige en la fase A1 (D12) |

## 3. Aclaración del paquete Básico (resuelta el 2026-12-30, pregunta P1)

El propietario confirmó la interpretación y la precisó: **en el sitio solo se muestran los 3 paquetes comerciales (Oro, Platino y Diamante). Al seleccionar un stand en el plano, se muestra con el paquete Básico por defecto, sus beneficios y la opción de elegir Oro, porque Oro también es de un solo stand.** Es exactamente lo que ordenan `05-flujos-por-rol.md` §1 y `02-requerimientos.md` RF-05. Ningún documento se altera.

## 3 bis. Respuestas a las preguntas P1 a P6 (2026-12-30)

| # | Respuesta del propietario |
|---|---|
| P1 | Confirmada. Ver sección 3 |
| P2 | El sistema inicia limpio **solo de empresas**. Sí se cargan como datos iniciales: los 52 stands, los selectores, los paquetes, el usuario Admin, las plantillas, las reglas y las respuestas del chat |
| P3 | Sí, se carga el catálogo de rubros, tomado tal cual está publicado en el sitio |
| P4 | Sí, se retira la regla `*.webp` del `.gitignore` y el propietario versiona las imágenes |
| P5 | Mecanismo aprobado. El correo y la contraseña del Admin se definen en `.env` |
| P6 | Las contradicciones publicadas en la web se corrigen ahora, sin esperar a la fase W4 |

### Datos iniciales aprobados para la fase B1 (semilla, todo editable desde el panel)

| Dato | Contenido | Fuente |
|---|---|---|
| Stands | 52 stands de 9 m² (3 × 3 m), con los sectores y las coordenadas del plano actual, 98 USD por m², **todos Disponible y habilitados** | D1, `11` §7.1 |
| Paquetes | Básico (1 stand, 98 USD/m² = 882), Oro (1 stand, 1.800), Platino (2 stands, 2.850), Diamante (3 stands, 3.800), con sus beneficios por posición | `07`, `11` §6.1 y §7.1 |
| Rubros | Catálogo de rubros ya publicado en el sitio | P3 |
| Usuario Admin | Uno solo, creado por el mecanismo de arranque con correo y contraseña tomados de `.env` | P5 |
| Plantillas | Las de `templates/layouts/expoinco/`, en estado **borrador**; el Admin las revisa, edita y publica (D6 y `09`) | P2 |
| Reglas del ChatBot | Reglas oficiales de EMC, sin las reglas ficticias de ejemplo (`08`) | P2 |
| Respuestas del chat | FAQ inicial para el chat web (RF-16), editable en el panel | P2 |
| Empresas | **Ninguna.** El sistema arranca sin cartera (D7) | D7 |
| Datos legales, NIT, cuentas, QR, claves de IA | **Ninguno.** Los registra el Admin (D4, D6, D8) | D4, D6, D8 |

### Seguridad de la cuenta Admin (observación de la IA desarrolladora)

La cuenta Admin inicial se crea con el correo y la contraseña definidos en `.env`. La contraseña **no se escribe en el repositorio, ni en los documentos, ni en los registros**: `.env` está en `.gitignore` y solo se versiona `.env.example` sin valores. Por ser una contraseña de prueba compartida, se implementa además: cambio obligatorio en el primer inicio de sesión, y marcado del entorno como prueba (`06` «Entornos de prueba y producción separados»). Antes de producción hay que sustituirla por una contraseña robusta y distinta.

## 4. Límite de lo que puede registrarse desde el panel (matiz a D5 y D8)

Pueden registrarse desde el panel Admin, y así se implementan:

| Dato | Tratamiento |
|---|---|
| Contraseña del buzón `ventas@`, topes diarios, calentamiento | Cifrados en el servidor, se escriben y no se vuelven a mostrar (`09`) |
| Claves de IA de EMC | Cifradas en el servidor (`04` `proveedor_ia_admin`), no llegan al navegador (RNF-04, RF-40) |
| Datos legales, NIT, cuentas bancarias, QR, logo, cláusulas | Panel Admin (D4, D6) |
| Claves de IA de cada ejecutivo | En su propia app; **nunca llegan a la API** (RNF-04, `08`). El Admin no las registra |

No pueden registrarse desde el panel y siguen siendo infraestructura de despliegue (`06`, «Seguridad y despliegue»):

- Registros DNS SPF, DKIM y DMARC del dominio.
- URL del relay de Hostinger y su secreto compartido.
- Credenciales de PostgreSQL (Neon), de Cloudflare R2 y clave de Turnstile.
- Secretos JWT y **clave maestra que cifra las claves de IA del Admin**.
- Secreto con el que el programador externo llama a `/v1/internal/*`.

Estos se entregan como variables de entorno al desplegar. Bloquean el cierre de P0, no el desarrollo del backend.

## 5. Decisiones técnicas de la IA desarrolladora (vigentes salvo veto)

| # | Decisión |
|---|---|
| T1 | Estructura del repositorio según `13-arquitectura-requerida.md`: `backend/` con `app/main.py`, `core/`, `modules/`, `migrations/`, `tests/`, `Dockerfile`, `requirements.txt`, `alembic.ini`, `docker-compose.yml` para el arranque con PostgreSQL, y `render.yaml` en la raíz |
| T2 | Módulos del backend exactamente los de `06`, cada uno `router → service → repository` con esquemas Pydantic. `internal/` solo con routers delgados que llaman a servicios existentes |
| T3 | Toda la lógica de negocio en la API. La API es la única que escribe en la base. Ni el panel, ni el sitio, ni la app modifican stands, precios, pagos o ventas |
| T4 | Desarrollo y pruebas en local: PostgreSQL local, almacenamiento de archivos local, envío de correo simulado y programador simulado. Render, Neon, R2, relay y programador real se conectan al final, cuando haya accesos |
| T4 bis | **Pila asíncrona**, elegida por el propietario el 2026-12-30: FastAPI, Pydantic v2, SQLAlchemy 2 asíncrono con `asyncpg` y Alembic sobre PostgreSQL. Calidad con `ruff`, `mypy` y `pre-commit`; registro estructurado con `structlog` sin datos personales; Sentry opcional y sin PII; teléfonos normalizados a E.164 con `phonenumbers` |
| T5 | Dinero en `NUMERIC(12,2)` y `decimal.Decimal` en Python. Nunca coma flotante. Moneda base USD |
| T6 | Fechas en UTC en la base y en la API; presentación en `America/La_Paz` |
| T7 | Identificadores UUID, con `creado_en`, `actualizado_en` y `evento_id` en las tablas operativas, según `04` |
| T8 | Índice único parcial en la base para un stand en una sola `operacion_stand` activa y en una sola retención vigente: la garantía de «gana una sola reserva» (RNF-01) la da el motor, no el código de aplicación |
| T9 | Concurrencia de stands con transacción y bloqueo de fila más verificación de `versión`, y evento de auditoría en cada cambio |
| T10 | Errores con la forma `{codigo, mensaje, detalles}` y códigos 401, 403, 404, 409, 422, 429, según `06` |
| T11 | `Idempotency-Key` en toda operación que pueda repetirse (RNF-02) |
| T12 | Una prueba automatizada por cada regla de `07-reglas-negocio.md`. Sin esas pruebas la fase no se cierra |
| T13 | Interfaz, mensajes, errores y nombres de tabla en español, como en `04` |
| T14 | Secretos solo en variables de entorno o cifrados en la base. Ningún secreto en el repositorio ni en los logs |
| T15 | Ningún dato real ni `DEMO` se siembra en producción. Los datos de prueba viven solo en las pruebas automatizadas, conforme a D7 |
| T16 | El panel Admin vive **dentro del proyecto Astro existente** en `frontend/src/` (`pages/panel/`, `components/panel/`, `lib/panel/`, `layouts/PanelLayout.astro`, `styles/panel.css`), conforme a `docs/02` y `docs/11` («panel en Astro dentro del proyecto existente»). Una sola instalación (`npm install`), un solo puerto (`4321`), recursos compartidos (`public/assets/expoinco-logo.jpg`) y una sola compilación (`frontend/dist/`). Sitio en `/` y panel en `/panel/*`. La URL de la API se toma de `PUBLIC_API_URL`; nunca se escribe en el código |
| T17 | El token de renovación viaja como cookie httpOnly (`expoinco_refresh`, ruta `/v1/auth`, SameSite=Lax, segura en producción) conforme a `docs/06` «Despliegue», y además en el cuerpo de la respuesta para la app del ejecutivo, que no usa cookies. `/auth/refresh` y `/auth/logout` aceptan el token del cuerpo o de la cookie |

## 6. Preguntas abiertas

Ninguna. P1 a P6 fueron respondidas el 2026-12-30 (sección 3 bis).

## 6 ter. Autorización del propietario (2026-12-30, tarde)

El propietario autoriza el arranque de **B2 Cartera y ventas** sin esperar a la ejecución de la prueba de concurrencia de B1 contra PostgreSQL, que queda como pendiente suyo (`docs/11` §12). Todo lo demás del orden de `docs/10` se mantiene.

## 6 bis. Correcciones ejecutadas en el sitio web (2026-12-30, autorizadas por P1, P4 y P6)

| Archivo | Cambio | Documento que lo respalda |
|---|---|---|
| `.gitignore` | Retirada la regla `*.webp`, que impedía versionar los 172 logos (P4) | RF-17 |
| `frontend/src/components/Packages.astro` | Precios corregidos a Oro 1.800, Platino 2.850, Diamante 3.800 y beneficios sustituidos por los oficiales. Retiradas las afirmaciones «stand de 18 m²», «isla de 36 m²» y «ediciones de Santa Cruz y Miami». Se indica que todo stand incluye el paquete Básico: panelería, energía eléctrica, limpieza, seguridad y cenefa, con precio referencial de 882 USD | `07`, `11` §6.1, §7.1, §7.2, §7.k |
| `frontend/src/components/Packages.astro` | Los botones de paquete ya no abren un WhatsApp con número fijo: llevan al plano para elegir los stands, como ordena el flujo por paquete | `05` §1, D9 |
| `frontend/src/components/InteractivePlano.tsx` | Retirado «Consultar lista de espera». Un stand no disponible informa «Este stand ya está comprometido» y ofrece «Ver stands disponibles» | `03` §2, `11` §7.3 |
| `frontend/src/components/InteractivePlano.tsx` | Añadido el selector de paquete del stand: Básico por defecto, con sus beneficios, y opción Oro. El precio se recalcula; Oro reemplaza al precio del stand y no se suma | `05` §1, `07`, P1 |
| `frontend/src/components/InteractivePlano.tsx` | Los 52 stands quedan como Disponibles; los 6 marcados como reservados eran datos de prueba | D1 |
| `frontend/src/components/ContactFooter.astro` | Correo de contacto cambiado de `@gmail.com` a `ventas@expoinmobiliariayconstruccion.com` | `09` |
| `frontend/src/styles/global.css` | Añadidos los estilos de los nuevos selectores. Se dio estilo a `.stands-filter-btns` y `.btn-filter-stand`, que se usaban en el plano sin estar definidos | — |

### Lo que no se cambió y por qué

| Asunto | Motivo |
|---|---|
| Número de WhatsApp del plano (`59178873090`) y del resto del sitio (`59168166068`) | D9 ordena que no haya números fijos y que el sistema devuelva el `wa.me` del ejecutivo asignado. Eso exige la API y el formulario de asignación equitativa (RF-15), que aún no existen. Quitar el número ahora dejaría al sitio sin vía de contacto. Se sustituyen en la fase W4; no hace falta decidir cuál de los dos es el correcto, porque ambos desaparecen |
| Cifras de impacto (150+ empresas, 25.000 visitantes, 4 sedes), listado de 16 empresas líderes, 6 auspiciadores institucionales, sedes de Santa Cruz, Asunción y Miami, y el «Florida LLC ID» | **No se tocan por decisión del propietario**: no forman parte de los requerimientos y quedan fuera del alcance (`11` §11.8) |
| Enlaces genéricos de Facebook, Instagram y TikTok | Falta que el propietario indique las cuentas oficiales |

### Verificación pendiente

La compilación del sitio **no está verificada**: por regla del propietario (2026-12-30) no se instala nada en el entorno de desarrollo, y `frontend/node_modules` no está instalado. Los cambios se revisaron por inspección sintáctica. Para verificarlos hay que ejecutar en local `npm install` y `npm run build` dentro de `frontend/` y comprobar en el navegador: los tres paquetes con sus precios, el selector Básico/Oro al elegir un stand, que un stand no disponible ya no ofrece lista de espera, y que el pie muestra el correo `ventas@`.

## 7. Estado

P0 cerrada en auditoría y decisiones. Contradicciones H1, H2, H3, H5 y H7 corregidas en el sitio por autorización expresa. H6 queda fuera de alcance por decisión del propietario. H4 se resuelve en la fase W4, cuando exista la asignación de ejecutivos. H8 y H9 se corrigen en la fase A1. Pendiente la verificación de correo, archivos y tarea programada, que exige los accesos de `06`. **La documentación queda limpia y coherente con todas las decisiones. No quedan preguntas abiertas: el desarrollo del backend, fase B1 Núcleo, puede comenzar.**
