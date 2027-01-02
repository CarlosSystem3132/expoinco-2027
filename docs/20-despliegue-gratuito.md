# 20 · Despliegue gratuito en `expoinco.pages.dev`

Guía paso a paso, **mano guiada**, para publicar el sitio, el panel y la API en internet con costo $0. Cada instrucción indica exactamente qué hacer («ingresa a…», «presiona el botón…»), qué debes ver si todo va bien («respuesta esperada…») y qué copiar y dónde pegarlo («copia… → pégalo en…»). No hace falta saber programar. Tiempo estimado: 60–90 minutos la primera vez.

> **Cómo leer esta guía**: los recuadros «✅ Respuesta esperada» te dicen qué debes ver en pantalla; si ves otra cosa, detente y mira la §13 «Solución de problemas». Los recuadros «📋 Copia y guarda» te indican un valor que necesitarás más adelante: anótalo en la **Hoja de registro** de la §0.2 según avances. Los nombres de botones se dan en inglés tal como aparecen en estas páginas (casi todas están en inglés), con su traducción entre paréntesis.

---

## 0 · Antes de empezar

### 0.1 Qué vas a construir

| Pieza | Servicio gratis | Dirección que tendrás |
|---|---|---|
| Sitio web + panel de administración | **Cloudflare Pages** | `https://expoinco.pages.dev` (sitio en `/`, panel en `/panel`) |
| API (el cerebro del sistema) | **Render** (plan gratuito) | `https://expoinco-api.onrender.com` (el público no la ve) |
| Base de datos PostgreSQL | **Neon** (1 GB gratis, no caduca) | interna |
| Comprobantes de pago y PDF | **Cloudflare R2** (10 GB gratis) | interna |
| Correos salientes | **Resend** (100 correos/día gratis) | interna |
| Tareas programadas | **cron-job.org** (gratis) | interna |

Todo vive bajo un mismo dominio (`expoinco.pages.dev`) a propósito: la sesión del panel usa una cookie que exige que la web y la API compartan dominio. El repositorio ya incluye la pie que lo resuelve (una función de Cloudflare en `frontend/functions/v1/`), así que no tienes que configurar nada raro.

La **app del ejecutivo** no necesita Play Store: se genera el APK una vez, se instala en cada teléfono y en su pantalla de acceso se configura el servidor `https://expoinco.pages.dev` (paso 11).

### 0.2 Hoja de registro

Tenla a mano (en papel o un archivo local). Irás rellenando cada fila en el paso indicado:

| Valor | Anotado en el paso | Tu valor |
|---|---|---|
| Cadena de conexión de Neon (ya cambiada a `postgresql+asyncpg://…`) | 1.6 | |
| Secreto `JWT_SECRET` | 2.2 | |
| Secreto `SECRETO_TAREAS` | 2.2 | |
| Secreto `CLAVE_MAESTRA_IA` | 2.2 | |
| URL de la API en Render (`https://….onrender.com`) | 2.7 | |
| Contraseña temporal del administrador (`ADMIN_PASSWORD`) | 2.6 | |
| Access Key ID de R2 | 6.3 | |
| Secret Access Key de R2 | 6.3 | |
| Endpoint S3 de R2 (`https://<cuenta>.r2.cloudflarestorage.com`) | 6.3 | |
| Nombre del bucket de R2 (`expoinco-archivos`) | 6.1 | |
| API Key de Resend | 7.1 | |
| Site Key y Secret Key de Turnstile | 9.1 | |

> 🔒 Ninguno de estos valores se escribe jamás en el repositorio de GitHub ni se comparte por WhatsApp. Solo van en esta hoja y en los formularios de los servicios indicados.

### 0.3 Lo que necesitas tener a mano

- Tu cuenta de **GitHub** con el repositorio `expoinco-2027` (ya la tienes).
- Una computadora con navegador y una cuenta de correo activa (para verificar los registros).
- Opcional: Python instalado para generar los secretos (si no lo tienes, la guía te da una alternativa en el paso 2.2).

---

## 1 · Crear la base de datos en Neon (≈10 minutos)

Neon es la base de datos PostgreSQL gratuita donde vivirá toda la información (empresas, stands, ventas, pagos).

**1.1 Crear la cuenta**
1. Ingresa a <https://neon.tech> en tu navegador.
2. Presiona el botón **Sign Up** (registrarse), arriba a la derecha.
3. Elige **Sign up with GitHub** (registrarse con GitHub) y autoriza cuando GitHub lo pida. No hace falta tarjeta.

✅ **Respuesta esperada**: llegas a la consola de Neon y aparece un asistente de bienvenida o el botón **New Project**.

**1.2 Crear el proyecto**
1. Presiona el botón **New Project** (nuevo proyecto).
2. En **Name** (nombre) escribe: `expoinco`.
3. En **Region** (región) elige **AWS US East 2 (Ohio)** o, si prefieres, la más cercana que ofrezca.
4. En **Postgres version** deja la que venga por defecto (16 o superior).
5. Presiona **Create Project** (crear proyecto).

✅ **Respuesta esperada**: tras unos segundos ves el panel del proyecto `expoinco` con una sección llamada **Connection Details** (detalles de conexión) y un grafo vacío.

**1.3 Copiar la cadena de conexión**
1. En la sección **Connection Details**, busca el desplegable **Connection string** (cadena de conexión).
2. Asegúrate de que esté seleccionada la rama `main`, la base `neondb` y el rol que aparece por defecto.
3. Verifica que el interruptor **Connection pooling** esté **activado** (viene activado; está bien así).
4. Presiona el icono de **copiar** (📋) que está junto a la cadena. La cadena se ve así:
   `postgresql://neondb_owner:AbC123xyz@ep-algo-123456.us-east-2.aws.neon.tech/neondb?sslmode=require`

**1.4 Transformar la cadena (imprescindible)**
La API de EXPOINCO necesita la misma cadena pero comenzando distinto:
1. Pega la cadena en un editor de texto (el bloc de notas).
2. Donde dice `postgresql://` al principio, cámbialo por `postgresql+asyncpg://`. Solo ese primer pedazo; el resto queda idéntico.
3. Resultado final (ejemplo): `postgresql+asyncpg://neondb_owner:AbC123xyz@ep-algo-123456.us-east-2.aws.neon.tech/neondb?sslmode=require`

📋 **Copia y guarda** esa cadena transformada en la hoja de registro, fila «Cadena de conexión de Neon». La usarás en el paso 2.6 con el nombre `DATABASE_URL`.

---

## 2 · Publicar la API en Render (≈20 minutos)

Render es el servicio gratuito que ejecutará el cerebro del sistema (la API). El repositorio ya incluye un archivo `render.yaml` que le dice a Render cómo hacerlo.

**2.1 Crear la cuenta**
1. Ingresa a <https://render.com>.
2. Presiona **Get Started** (comenzar), arriba a la derecha.
3. Elige **GitHub** y autoriza a Render cuando GitHub lo pida. No hace falta elegir plan de pago: el gratuito se usa automáticamente.

✅ **Respuesta esperada**: llegas al **Dashboard** de Render, vacío.

**2.2 Generar los tres secretos**
La API necesita tres contraseñas internas largas y aleatorias. Genera cada una por separado:
- **Con Python**: abre una terminal (en Windows: «Símbolo del sistema»; en Mac: «Terminal») y ejecuta tres veces, una por secreto:
  `python3 -c "import secrets; print(secrets.token_urlsafe(48))"`
  Cada ejecución imprime un texto larguísimo distinto (algo como `Zx81k…`). Usa el primero para `JWT_SECRET`, el segundo para `SECRETO_TAREAS` y el tercero para `CLAVE_MAESTRA_IA`.
- **Sin Python**: usa un generador en línea de confianza (por ejemplo el gestor de contraseñas de tu navegador) y crea tres contraseñas de 64 caracteres o más, solo letras y números.

📋 **Copia y guarda** los tres secretos en la hoja de registro, en sus tres filas.

**2.3 Conectar el repositorio (Blueprint)**
1. En el Dashboard de Render, presiona el botón **New +** (nuevo), arriba a la derecha.
2. En el menú que se despliega, elige **Blueprint** (plano). *No elijas «Web Service» normal: el Blueprint es el que lee la configuración incluida en el repositorio.*
3. Si te pide conectar GitHub, presiona **Connect GitHub** y autoriza.
4. En la lista de repositorios, busca `expoinco-2027` y presiona **Connect** (conectar) a su lado. Si no aparece, presiona **Configure account** y da permiso a Render sobre ese repositorio.
5. En **Blueprint Name** escribe `expoinco` y en **Branch** deja `main`.
6. Render lee el archivo `render.yaml` y muestra abajo un servicio propuesto llamado `expoinco-api` con plan **Free** y runtime **Docker**. El plan debe decir **Free**; si mostrara otro, cámbialo presionando el lápiz.

✅ **Respuesta esperada**: ves la lista de variables de entorno que hay que rellenar (una tabla con columnas «Key» y «Value»).

**2.4 Rellenar las variables de entorno (una por una)**
Render muestra cada variable marcada `sync: false` con un campo para escribir. Rellénalas **exactamente** así (respetando mayúsculas; te las explico una por una):

| Key (nombre, ya aparece escrito) | Value (qué escribes) | De dónde sale |
|---|---|---|
| `DATABASE_URL` | La cadena completa del paso 1.4, comenzando por `postgresql+asyncpg://` | Hoja de registro, fila 1.6 |
| `JWT_SECRET` | El primer secreto largo que generaste | Hoja de registro |
| `SECRETO_TAREAS` | El segundo secreto largo | Hoja de registro |
| `CLAVE_MAESTRA_IA` | El tercer secreto largo | Hoja de registro |
| `CORS_ORIGENES` | `https://expoinco.pages.dev` | Escríbelo tal cual (es la dirección que tendrá tu web en el paso 3; si en el paso 3 el nombre cambiara, vuelve aquí y corrígela) |
| `ADMIN_CORREO` | El correo con el que iniciarás sesión como administrador. Ejemplo: `admin@emc.bo` | Tú lo eliges |
| `ADMIN_PASSWORD` | Una contraseña **temporal** fuerte de mínimo 12 caracteres, mezclando letras y números. Ejemplo de forma (no la copies): `Temporal2027Emc!` | Tú la inventas. 📋 Anótala en la hoja |
| `ADMIN_WHATSAPP` | Tu WhatsApp con código de país, sin espacios. Ejemplo: `+59170000000` | Tú lo escribes |
| `TURNSTILE_ACTIVO` | `false` (literal, en minúsculas) | Así se empieza; el paso 9 lo activa |
| `TURNSTILE_SECRET` | (déjalo vacío) | Se rellena en el paso 9 |
| `R2_ENDPOINT` | (déjalo vacío) | Se rellena en el paso 6 |
| `R2_BUCKET` | (déjalo vacío) | Se rellena en el paso 6 |
| `R2_ACCESS_KEY_ID` | (déjalo vacío) | Se rellena en el paso 6 |
| `R2_SECRET_ACCESS_KEY` | (déjalo vacío) | Se rellena en el paso 6 |
| `RELAY_URL` | (déjalo vacío) | No usarás relay, usarás Resend |
| `RELAY_SECRETO` | (déjalo vacío) | No usarás relay |
| `RESEND_API_KEY` | (déjalo vacío) | Se rellena en el paso 7 |
| `RESEND_REMITENTE` | (déjalo vacío) | Se rellena en el paso 7 |
| `SENTRY_DSN` | (déjalo vacío) | Opcional, no se usa ahora |

**2.5 Lanzar el despliegue**
1. Presiona el botón **Apply** (aplicar) al final de la página.

✅ **Respuesta esperada**: Render crea el servicio y comienza el primer despliegue. Ves una pantalla de logs (registro) con líneas que avanzan. El primer despliegue tarda **entre 3 y 8 minutos** porque instala todo.

**2.6 Verificar el despliegue**
1. Espera a que el despliegue termine. En los logs debes ver, cerca del final, una línea con `arranque_completado` (aparece en español dentro del registro en inglés).
2. Si el despliegue falla (aparece en rojo), no entres en pánico: ve a la §13 «Solución de problemas», error «Render: deploy fallido».
3. Cuando el servicio esté **Live** (activo, punto verde), busca su dirección arriba, bajo el nombre `expoinco-api`: algo como `https://expoinco-api.onrender.com`.

📋 **Copia y guarda** esa dirección en la hoja de registro, fila «URL de la API en Render».

**2.7 Probar la API**
1. Abre una pestaña nueva del navegador y visita: `https://expoinco-api.onrender.com/health` (con TU dirección del paso anterior).
2. La primera vez puede tardar hasta un minuto (el plan gratuito «despierta» el servicio). Espera sin recargar.

✅ **Respuesta esperada**: el navegador muestra un texto parecido a `{"estado":"ok","version":"0.1.0"}`. Si lo ves, la API está viva y la base de datos conectada. Si tarda más de 2 minutos o da error, mira §13.

---

## 3 · Publicar el sitio y el panel en Cloudflare Pages (≈20 minutos)

**3.1 Crear la cuenta de Cloudflare**
1. Ingresa a <https://dash.cloudflare.com/sign-up>.
2. Escribe tu correo y una contraseña, y presiona **Sign up** (registrarse).
3. Ve a tu bandeja de entrada y presiona el enlace de verificación que te enviará Cloudflare.

✅ **Respuesta esperada**: al verificar, entras al panel de Cloudflare (menú a la izquierda).

**3.2 Crear el proyecto Pages conectado a GitHub**
1. En el menú izquierdo, busca y presiona **Workers & Pages**.
2. Presiona el botón azul **Create** (crear).
3. Verás dos pestañas: **Workers** y **Pages**. Presiona **Pages**.
4. Presiona el botón **Connect to Git** (conectar con Git).
5. Presiona **Connect GitHub** (conectar GitHub). GitHub te pedirá autorizar: presiona **Install & Authorize** (instalar y autorizar).
6. GitHub preguntará a qué repositorios dar acceso: elige **Only select repositories** (solo repositorios seleccionados) → `expoinco-2027` → **Save** (guardar).
7. Vuelves a Cloudflare: selecciona el repositorio `expoinco-2027` presionándolo y luego **Begin setup** (comenzar configuración).

**3.3 Configurar la compilación (campo por campo)**
En la pantalla **Set up builds and deployments** verás varios campos. Rellénalos así:

| Campo | Qué poner |
|---|---|
| **Project name** (nombre del proyecto) | `expoinco` — ⚠️ este nombre decide tu dirección web: quedaría `https://expoinco.pages.dev`. Si Cloudflare te avisa que está ocupado, usa `expoinco-emc` y entonces tu dirección será `https://expoinco-emc.pages.dev` (y este mismo cambio debes hacerlo en `CORS_ORIGENES` de Render, paso 2.4) |
| **Production branch** (rama de producción) | `main` (déjala como está) |
| **Framework preset** (plantilla) | Selecciona **Astro** en el desplegable. Si no aparece, deja **None** |
| **Build command** (comando de compilación) | Escribe: `npm run build` |
| **Build output directory** (carpeta de salida) | Escribe: `dist` |
| **Root directory** (directorio raíz) — está dentro de **Advanced** (avanzado), presión primero para desplegarlo | Escribe: `frontend` |

**3.4 Añadir las dos variables de entorno (aquí mismo)**
En esa misma pantalla, busca la sección **Environment variables** (variables de entorno), dentro de **Advanced**. Presiona **Add variable** (añadir variable) y crea estas dos, una por una:

| Variable name (nombre) | Value (valor) |
|---|---|
| `PUBLIC_API_URL` | **No escribas nada**: deja el valor vacío a propósito |
| `API_ORIGIN` | La URL de tu API del paso 2.7, por ejemplo `https://expoinco-api.onrender.com` (sin barra al final) |

**3.5 Desplegar**
1. Presiona el botón **Save and Deploy** (guardar y desplegar).

✅ **Respuesta esperada**: ves la pantalla de progreso con el registro de compilación. Tarda **2 a 4 minutos**. Al terminar aparece un mensaje de éxito y tu dirección `https://expoinco.pages.dev`.

⚠️ Si la compilación falla en rojo, mira §13 «Cloudflare: build fallido».

**3.6 Comprobar que todo funciona junto**
1. Visita `https://expoinco.pages.dev` → debe cargar el sitio con el plano de stands (52 casillas) y los precios.
2. Visita `https://expoinco.pages.dev/v1/public/evento` → debe mostrarse un texto JSON con los datos del evento (`{"nombre":"EXPOINCO El Alto 2027",…}`). **Esta es la prueba clave**: significa que la web y la API quedaron unidas bajo el mismo dominio.
3. Visita `https://expoinco.pages.dev/panel` → debe aparecer la pantalla azul-oscuro de acceso al panel.

✅ Si las tres cosas funcionan, el despliegue técnico está completo. Si alguna falla, §13.

---

## 4 · Primer acceso al panel y puesta en marcha (≈15 minutos)

**4.1 Entrar como administrador**
1. Ve a `https://expoinco.pages.dev/panel`.
2. En **Correo** escribe el `ADMIN_CORREO` que pusiste en el paso 2.4. En **Contraseña**, el `ADMIN_PASSWORD` temporal. Presiona **Iniciar sesión**.

✅ **Respuesta esperada**: el sistema te lleva obligatoriamente a una pantalla de **Cambio de contraseña** (es la primera medida de seguridad: la contraseña temporal no sirve para operar).

3. Escribe de nuevo la contraseña temporal en «Contraseña actual» y elige una **nueva contraseña fuerte** (mínimo 10 caracteres) en los otros dos campos. Presiona **Cambiar contraseña**.

✅ **Respuesta esperada**: entras al panel y ves el menú lateral: Inicio, Empresas, Plano e inventario, Paquetes, Reservas y ventas, Pagos y conciliación, Promociones, Plantillas y envíos, Ejecutivos, Chat y FAQ, Reportes, Agentes IA, Configuración, Auditoría, Cuentas y QR.

**4.2 Publicar las plantillas de documentos (imprescindible para las constancias)**
1. En el menú lateral presiona **Plantillas y envíos**.
2. Verás 6 plantillas (Constancia de reserva, Invitación, Propuesta, Contrato, Recordatorio, Nutrición), todas en estado **borrador** (es a propósito, `docs/14 §4`).
3. Presiona el botón **Publicar** de la primera. Aparecerá «Versión v1 publicada».
4. Repite con las otras 5.

✅ **Respuesta esperada**: las 6 muestran la etiqueta **v1 publicada**. A partir de este momento, cada reserva web generará su constancia en PDF.

**4.3 Crear las cuentas de tus ejecutivos**
1. En el menú lateral presiona **Ejecutivos**.
2. Presiona **+ Crear ejecutivo** (botón arriba a la derecha).
3. Rellena: correo, contraseña temporal (mínimo 10 caracteres), WhatsApp con código de país, nombre y apellido. Presiona **Crear ejecutivo**.

✅ **Respuesta esperada**: aparece un recuadro «Ejecutivo creado. La contraseña se muestra una sola vez» con la contraseña en pantalla. **Cópiala ahora y entrégasela al ejecutivo en persona**: no se vuelve a mostrar. El ejecutivo deberá cambiarla en su primer ingreso (igual que tú).

4. Repite con cada ejecutivo.

**4.4 Revisar la configuración del negocio**
1. Menú lateral → **Configuración**. Revisa y completa cada pestaña: **Empresa** (razón social, NIT, correo de envío, contacto), **Evento** (nombre, fechas 21–23 de abril de 2027, lugar), **Pagos** (tipo de cambio, cuentas bancarias — ver paso siguiente), **Reservas** (retención 10 min, negociación 3 días: ya vienen bien).
2. Menú lateral → **Cuentas y QR** → presiona **+ Nueva cuenta**: banco, titular, número, tipo, moneda, y sube la **imagen del QR** de cobro (PNG o JPG) si lo usas. Presiona **Guardar**. Estas cuentas son las que el ChatBot y los contratos mostrarán a los clientes.

**4.5 Comprobación rápida del plano**
1. Menú lateral → **Plano e inventario**.

✅ **Respuesta esperada**: ves la arena con los **52 stands en estado Disponible** (se sembraron automáticamente al arrancar la API). No tienes que cargar nada.

---

## 5 · Prueba de humo: tu primera reserva real (≈5 minutos)

1. Desde tu teléfono o PC, abre `https://expoinco.pages.dev` y baja hasta **El Plano**.
2. Presiona un stand disponible (la casilla se resalta en amarillo). Presiona **CONTINUAR RESERVA**.
3. Verás el aviso «Tus stands están retenidos» con un contador de 10 minutos. Rellena el formulario con datos de una empresa de prueba (usa un correo y WhatsApp tuyos reales para ver las notificaciones) y presiona **Confirmar reserva**.

✅ **Respuesta esperada**: pantalla **RESERVA CONFIRMADA** con un código `OP-000001`, el nombre del ejecutivo asignado, el botón **DESCARGAR CONSTANCIA** (descarga un PDF) y el botón **ABRIR WHATSAPP**.

4. Vuelve al panel → **Empresas**: la empresa de prueba aparece creada y asignada. → **Reservas y ventas**: la operación `OP-000001` en estado **Bloqueado**.
5. Recarga el sitio web: el stand reservado ahora aparece en otro color («Reservados (1)»).

✅ Si todo esto ocurre, **la plataforma está viva en internet**. Puedes cancelar la operación de prueba desde Reservas y ventas → **Abrir** → **Cancelar operación**.

---

## 6 · Archivos permanentes en Cloudflare R2 (≈10 minutos)

Sin este paso, los comprobantes de pago que suban los ejecutivos se guardan en el disco temporal de Render y **se pierden cada vez que la API se reinicie**. Hazlo antes de operar de verdad.

**6.1 Crear el bucket**
1. En el panel de Cloudflare (el mismo del paso 3), menú izquierdo → **R2 Object Storage**. La primera vez puede pedir activar el plan gratuito: confirma (no pide tarjeta para 10 GB).
2. Presiona **Create bucket** (crear bucket).
3. En **Bucket name** escribe: `expoinco-archivos`. En **Location** deja **Automatic**. Presiona **Create bucket**.

✅ **Respuesta esperada**: el bucket aparece en la lista.

**6.2 Crear las claves de acceso**
1. Vuelve a la pantalla principal de **R2 Object Storage** y busca, arriba a la derecha o en la sección **API**, el botón **Manage R2 API Tokens** (gestionar tokens de API).
2. Presiona **Create API Token** (crear token de API).
3. En **Token name** escribe `expoinco-render`.
4. En **Permissions** elige **Object Read & Write** (lectura y escritura de objetos).
5. En **Specify bucket** elige **Apply to specific buckets only** y selecciona `expoinco-archivos`.
6. Presiona **Create API Token**.

**6.3 Copiar los tres valores (se muestran UNA sola vez)**
✅ **Respuesta esperada**: una pantalla con tres datos cópiales:

📋 **Copia y guarda ahora mismo** (no se vuelven a mostrar):
- **Access Key ID** → hoja de registro.
- **Secret Access Key** → hoja de registro.
- **Endpoint S3**: en la misma pantalla o en la vista del bucket verás una dirección `https://<unos-numeros-y-letras>.r2.cloudflarestorage.com` → hoja de registro.

**6.4 Pegar los valores en Render**
1. Ve a <https://dashboard.render.com> → presiona el servicio `expoinco-api`.
2. Menú izquierdo del servicio → **Environment** (variables de entorno).
3. Para cada variable presiona **Add Environment Variable** (o edita la existente si aparece) y escribe:

| Key | Value |
|---|---|
| `R2_ENDPOINT` | El endpoint `https://….r2.cloudflarestorage.com` del paso 6.3 |
| `R2_BUCKET` | `expoinco-archivos` |
| `R2_ACCESS_KEY_ID` | El Access Key ID del paso 6.3 |
| `R2_SECRET_ACCESS_KEY` | El Secret Access Key del paso 6.3 |

4. Presiona **Save Changes** (guardar cambios). El servicio se reinicia solo (tarda 1–2 minutos).

✅ **Respuesta esperada**: el servicio vuelve a estado **Live**. Desde ahora todo comprobante y PDF se guarda en R2 y no se pierde nunca.

---

## 7 · Correo saliente con Resend (≈10 minutos, muy recomendado)

El plan gratuito de Render bloquea el envío directo de correos. Resend (100 correos diarios gratis) los envía por vía web. **Sin dominio propio verificado, Resend solo entrega los correos a tu propio correo de registro** — suficiente para probar todo; para producción, la §12 explica cómo verificar un dominio.

**7.1 Crear la cuenta y la clave**
1. Ingresa a <https://resend.com> → **Sign Up** → crea la cuenta con el correo donde quieras recibir las pruebas.
2. Confirma el correo que te envían.
3. En el menú izquierdo presiona **API Keys**.
4. Presiona **Create API Key** (crear clave).
5. En **Name** escribe `expoinco-render`. En **Permission** elige **Sending access** (solo envío). Presiona **Add** (añadir).

📋 **Copia y guarda** la clave que aparece (empieza por `re_`). Se muestra una sola vez → hoja de registro.

**7.2 Pegar la clave en Render**
1. Render → servicio `expoinco-api` → **Environment**.
2. Añade:

| Key | Value |
|---|---|
| `RESEND_API_KEY` | La clave `re_…` del paso 7.1 |
| `RESEND_REMITENTE` | Déjala **vacía** por ahora (verás «Restricted» en Resend; es normal sin dominio propio) |

3. **Save Changes**. El servicio se reinicia.

**7.3 Probarlo**
1. Haz otra reserva de prueba desde la web **usando como correo de la empresa de prueba el mismo correo con el que te registraste en Resend**.
2. Completa la reserva.

✅ **Respuesta esperada**: el correo «Recibimos tu solicitud de reserva» llega a tu bandeja en 1–2 minutos. Además, en el panel → **Plantillas y envíos** → pestaña Envíos, el envío aparece con estado **enviado** (si algo falla, aparece **error** con el motivo: nunca se pierde un envío en silencio).

---

## 8 · Mantener la API despierta y tareas programadas (≈10 minutos, opcional pero recomendado)

El plan gratuito de Render **duerme la API tras 15 minutos sin visitas**, y la primera visita siguiente tarda ~1 minuto en despertarla. Un «despertador» gratuito lo evita en horario útil.

**8.1 Crear la cuenta en cron-job.org**
1. Ingresa a <https://cron-job.org> → **Sign up** → correo y contraseña → confirma el correo.

**8.2 Crear el despertador**
1. Presiona **Create cronjob** (crear tarea).
2. **Title**: `Despertar API expoinco`.
3. **URL**: `https://expoinco-api.onrender.com/health` (tu URL del paso 2.7 + `/health`).
4. En **Schedule** (horario) elige **Every 10 minutes** (cada 10 minutos) y, si te deja acotar horas, limítalo de 07:00 a 23:00 hora de Bolivia (de madrugada no importa que duerma, y así no gastas las 750 horas mensuales gratis de Render).
5. Presiona **Create** (crear).

✅ **Respuesta esperada**: en la lista de tareas aparece el trabajo con próximo ejecutar en 10 minutos. Al día siguiente, la columna de historial muestra ejecuciones con código **200**.

**8.3 Tareas internas del sistema (vencimientos y recordatorios automáticos)**
1. Crea otro cronjob: **Title** `Tareas expoinco (cada minuto)`, **URL** `https://expoinco-api.onrender.com/v1/internal/minuto`, horario **Every 5 minutes**.
2. En la pestaña **Advanced** (avanzado) de ese mismo trabajo:
   - **Request method**: cámbialo a **POST**.
   - En **Headers** (cabeceras) añade una con Key `X-Secreto-Tareas` y Value = tu `SECRETO_TAREAS` de la hoja de registro.
3. **Create**.

✅ **Respuesta esperada**: en el historial del trabajo, ejecuciones con código **200** y respuesta `{"tareas_ejecutadas":…}` o similar. Si ves **403**, la cabecera no coincide con el secreto: revisa mayúsculas.

---

## 9 · Activar la protección anti-bots Turnstile (≈5 minutos, recomendado antes de anunciar la web)

**9.1 Crear el widget**
1. Panel de Cloudflare → menú izquierdo → **Turnstile**.
2. Presiona **Add widget** (añadir widget).
3. **Widget name**: `expoinco-web`. En **Hostnames** escribe `expoinco.pages.dev` (solo el dominio, sin `https://`). **Widget Mode**: **Managed** (recomendado). Presiona **Create**.

📋 **Copia y guarda** los dos valores que aparecen: **Site Key** (pública) y **Secret Key** (privada) → hoja de registro.

**9.2 Pegar cada clave en su lugar**
1. **La secreta, en Render**: servicio `expoinco-api` → **Environment** → `TURNSTILE_SECRET` = Secret Key; `TURNSTILE_ACTIVO` = `true`. **Save Changes**.
2. **La pública, en Cloudflare Pages**: **Workers & Pages** → tu proyecto `expoinco` → **Settings** → **Environment variables** → **Add variables** → nombre `PUBLIC_TURNSTILE_SITE_KEY`, valor = Site Key. Guarda.
3. Provoca un redespliegue para que el sitio tome la clave: en el proyecto, **Deployments** → en el último despliegue, menú «…» → **Retry deployment** (reintentar). Espera 2–4 minutos.

✅ **Respuesta esperada**: al abrir el formulario de reserva web (o el de WhatsApp, o el chat), aparece una casillita «Verificación» de Cloudflare que se marca sola en la mayoría de los casos. Si un bot intenta enviar el formulario, será rechazado. (Nota: el widget se integró en los tres formularios en esta versión; si al activarlo los formularios dieran error, revisa §13.)

---

## 10 · Generar e instalar la app del ejecutivo (≈5 minutos por teléfono, una sola vez)

1. En tu máquina con Flutter instalado (`docs/16 §11`): abre una terminal en la carpeta del proyecto y ejecuta:
   `cd wa_replyflow` y luego `flutter build apk --release`
2. El APK queda en `wa_replyflow/build/app/outputs/flutter-apk/app-release.apk`. Pásalo a cada ejecutivo por el medio que prefieras (no hace falta Play Store; son pocos teléfonos).
3. En cada teléfono: al abrir el APK, Android pedirá permitir «instalar aplicaciones de origen desconocido» para esa app (Archivos o WhatsApp, según por dónde llegó): aceptar. Instalar.
4. Abre la app **EXPOINCO Ejecutivo**. En la pantalla de acceso, presiona **Configurar servidor API**, escribe `https://expoinco.pages.dev` y guarda.
5. El ejecutivo entra con el correo y la contraseña temporal que creaste en el paso 4.3, y la cambia al primer ingreso.

✅ **Respuesta esperada**: la app muestra la cartera del ejecutivo, el plano con los mismos colores de la web y el ChatBot listo (habrá que concederle acceso a notificaciones y quitarle el ahorro de batería la primera vez; la propia app lo guía).

---

## 11 · Lista de verificación final

Marca cada casilla solo cuando la veas funcionar con tus propios ojos:

1. [ ] `https://expoinco.pages.dev` carga el sitio completo con el plano de 52 stands.
2. [ ] `https://expoinco.pages.dev/panel` permite entrar y **al recargar la página (F5) la sesión se mantiene**.
3. [ ] Una reserva de prueba desde el sitio genera código `OP-…`, aparece en el panel y el stand cambia de color en la web.
4. [ ] El botón «Descargar constancia» del resultado entrega un PDF.
5. [ ] Un pago de prueba con comprobante se registra y **el comprobante sigue visible al día siguiente** (R2).
6. [ ] El correo de confirmación llega y aparece «enviado» en Plantillas y envíos.
7. [ ] El teléfono con la app inicia sesión contra `https://expoinco.pages.dev` y ve su cartera.
8. [ ] Panel → Auditoría muestra los eventos de todo lo anterior.

Cuando las 8 casillas estén marcadas, avísame y ejecutamos la prueba integral completa sobre el dominio real (`docs/19 §2`).

---

## 12 · Para producción (cuando decidas vender de verdad)

1. **Correo con dominio propio**: en Resend → **Domains** → **Add Domain** → sigue las instrucciones de registros DNS (SPF/DKIM) que Resend te muestra para tu dominio (si tienes uno; si no, un dominio propio cuesta ~10 USD/año y recomendamos tenerlo). Verificado el dominio, pon en Render `RESEND_REMITENTE` = `EXPOINCO <ventas@tudominio>` y los correos saldrán a cualquier cliente.
2. **API sin sueño**: en Render → servicio → **Settings** → **Instance Type** → cambiar a **Starter** (~7 USD/mes). Se acaban el minuto de despertar y los reinicios.
3. Dominio propio para la web (opcional): en Pages → **Custom domains** → añadir `www.tudominio.com`; la función proxy sigue funcionando igual.

## 13 · Solución de problemas

| Síntoma | Causa más probable | Qué hacer |
|---|---|---|
| **Render: deploy fallido** (en rojo) | Alguna variable mal escrita | Abre el servicio → pestaña **Logs** y busca la línea roja del final. `DATABASE_URL` mal copiada (¿cambiaste `postgresql://` por `postgresql+asyncpg://`?), o un secreto vacío. Corrige en **Environment** → **Save Changes** y reintenta |
| **`/health` no responde o tarda minutos** | La API gratuita estaba dormida o falló el despliegue | Espera 60 s y recarga. Si pasan 5 min, revisa Logs en Render (§ anterior) |
| **Cloudflare: build fallido** | Root directory o comando mal puestos | Pages → proyecto → **Deployments** → despliegue fallido → mira el error. Verifica: Root directory = `frontend`, Build command = `npm run build`, Output = `dist`. Reintenta con **Retry deployment** |
| **La web carga pero el plano dice «No se pudo cargar el plano»** | La función proxy no encuentra la API | Visita `https://expoinco.pages.dev/v1/public/evento`. Si da `sin_configuracion`, falta `API_ORIGIN` en las variables de Pages (paso 3.4). Si da `api_no_disponible`, la API está dormida o caída: revisa `/health` directamente |
| **El panel no mantiene la sesión al recargar** | Se entró por una dirección distinta a la oficial | Entra siempre por `https://expoinco.pages.dev/panel` (exactamente ese dominio, con https) |
| **La reserva no genera constancia** | Las plantillas siguen en borrador | Paso 4.2: publica las 6 plantillas |
| **El comprobante desaparece al día siguiente** | Falta configurar R2 | Paso 6 completo (las 4 variables en Render) |
| **El correo no llega** | Resend sin clave, o destinatario distinto al titular de la cuenta | Paso 7: revisa la clave y, sin dominio verificado, usa como destinatario el correo con el que te registraste en Resend. El estado exacto de cada envío está en el panel → Plantillas y envíos |
| **El cronjob da 403** | Cabecera del secreto mal escrita | Debe ser exactamente `X-Secreto-Tareas` y el valor idéntico a `SECRETO_TAREAS` (sin espacios) |
| **El formulario web muestra «verificación fallida» tras activar Turnstile** | Claves intercambiadas o dominio mal puesto | `TURNSTILE_SECRET` va en Render; la Site Key va en Pages; el hostname del widget debe ser exactamente `expoinco.pages.dev` |
| **La app del ejecutivo no conecta** | URL del servidor mal escrita en la app | En la app: Configurar servidor API → `https://expoinco.pages.dev` (con https, sin /panel al final) |

Si tu problema no está en esta tabla, cópiame el mensaje exacto que ves en pantalla (o la línea roja del log de Render) y te digo qué hacer.
