# 18 · Guía de configuraciones paso a paso

Cómo dejar la plataforma EXPOINCO lista para vender, desde cero: el buzón de la empresa en Hostinger, el envío de correos, las claves de inteligencia artificial y el resto de los ajustes. Cada sección explica **para qué sirve**, **los pasos numerados**, **dónde se aplica** y **cómo comprobar que quedó bien**.

La configuración vive en dos lugares:

| Dónde | Quién lo hace | Qué contiene |
|---|---|---|
| **El servidor** (variables de entorno en Render y archivos en Hostinger) | Quien despliega, una sola vez | Secretos y conexiones: base de datos, claves de cifrado, relay de correo, almacenamiento, captcha |
| **El panel de administración** | El administrador, desde el navegador | Todo lo del negocio: datos de la empresa, cuentas y QR, plantillas, chat, claves de IA del asistente, límites |

> Regla de oro (docs/06): **ninguna contraseña ni clave se escribe en el código ni se comparte por chat o correo**. Las del servidor van en las variables de entorno de Render; las del negocio, en el panel.

---

## 1. El buzón de EMC en Hostinger

**Para qué sirve.** Todos los correos de la plataforma (constancias, propuestas, contratos, confirmaciones) salen de un único buzón de la empresa: `ventas@expoinmobiliariayconstruccion.com`. Nunca se usan correos personales.

### 1.1 Crear el buzón (panel de Hostinger, una sola vez)

1. Entre a **hpanel.hostinger.com** con la cuenta propietaria del dominio.
2. Menú superior: **Correos** (o «Emails») → elija el dominio **expoinmobiliariayconstruccion.com**.
3. Pulse **Crear cuenta de correo**.
4. Nombre de la cuenta: **ventas** (la dirección queda `ventas@expoinmobiliariayconstruccion.com`).
5. Defina una **contraseña fuerte** (16 o más caracteres, generada al azar) y **anótela en un lugar seguro**: la necesitará dos veces más (en el relay §2 y en el panel §3).
6. Pulse **Crear**.

**Comprobación.** Entre a **webmail.hostinger.com** con la dirección y la contraseña nuevas y envíese un correo de prueba a otra cuenta suya. Debe llegar.

### 1.2 Datos técnicos del buzón (los usará el relay)

Anótelos aquí; son los de Hostinger para todas las cuentas:

| Dato | Valor |
|---|---|
| Servidor de salida (SMTP) | `smtp.hostinger.com` |
| Puerto con seguridad SSL | `465` |
| Puerto con seguridad TLS | `587` |
| Usuario | `ventas@expoinmobiliariayconstruccion.com` |
| Contraseña | la del paso 1.1 |

### 1.3 Registros del dominio para que los correos no caigan en spam

En hPanel → **Dominios** → expoinmobiliariayconstruccion.com → **DNS / Servidores de nombres**:

1. **SPF**: cree un registro TXT en la raíz del dominio con el valor que Hostinger muestra en la sección de correo (incluye a Hostinger como remitente autorizado; si ya existe un SPF, no cree otro: fusione).
2. **DKIM**: en la sección de correo del dominio, active DKIM; Hostinger genera 2 o 3 registros TXT que se agregan automáticamente (o copie los que indique).
3. **DMARC** (recomendado): cree un registro TXT con nombre `_dmarc` y valor `v=DMARC1; p=quarantine; rua=mailto:ventas@expoinmobiliariayconstruccion.com`.

**Comprobación.** Envíe un correo desde el webmail a una cuenta de Gmail y use «Mostrar original»: SPF, DKIM y DMARC deben aparecer como **PASS**.

---

## 2. El relay de correo en Hostinger (por qué existe y cómo se monta)

**Para qué sirve.** La API vive en el plan gratuito de Render, que **bloquea el envío directo de correos** (docs/06). Por eso el diseño es: la API entrega cada correo, ya armado y por internet seguro (HTTPS), a un pequeño programa alojado en Hostinger —el **relay**— y ese programa lo envía desde el buzón `ventas@`. Sin relay configurado, en producción los envíos fallan y quedan registrados (nunca se pierden, pero no salen).

### 2.1 Crear el archivo del relay en Hostinger

1. Defina un **secreto largo y aleatorio** (40 caracteres o más). Puede generarlo con cualquier gestor de contraseñas. Anótelo: es el `RELAY_SECRETO`.
2. En hPanel → **Archivos** → **Administrador de archivos**, entre a la carpeta `public_html` del dominio (cree una carpeta nueva, por ejemplo `relay`).
3. Dentro de `relay`, cree un archivo llamado **enviar.php** con este contenido exacto (cambie solo las dos líneas marcadas):

```php
<?php
// Relay de correo EXPOINCO (docs/06, docs/18 §2). Recibe el correo de la API y lo envía
// desde el buzón ventas@ de Hostinger. No registra direcciones ni cuerpos.
header('Content-Type: application/json; charset=utf-8');

// === CAMBIE ESTAS DOS LÍNEAS ===============================================
$SECRETO = 'AQUI_VA_EL_RELAY_SECRETO_DEL_PASO_2_1';
$BUZON   = 'ventas@expoinmobiliariayconstruccion.com';
// ============================================================================

if ($_SERVER['REQUEST_METHOD'] !== 'POST') { http_response_code(405); echo '{"ok":false}'; exit; }
if (($_SERVER['HTTP_X_RELAY_SECRETO'] ?? '') !== $SECRETO) { http_response_code(403); echo '{"ok":false}'; exit; }

$carga = json_decode(file_get_contents('php://input'), true);
if (!$carga || empty($carga['destinatario']) || empty($carga['asunto'])) {
  http_response_code(422); echo '{"ok":false,"motivo":"carga_incompleta"}'; exit;
}

$remitente = $BUZON;
$destinatario = $carga['destinatario'];
$asunto = '=?UTF-8?B?' . base64_encode($carga['asunto']) . '?=';
$cabeceras = 'From: EXPOINCO 2027 <' . $remitente . '>' . "\r\n"
           . 'Reply-To: ' . $remitente . "\r\n"
           . 'MIME-Version: 1.0' . "\r\n";

if (!empty($carga['adjunto']['contenido_base64'])) {
  $frontera = 'expoinco' . bin2hex(random_bytes(8));
  $cabeceras .= 'Content-Type: multipart/mixed; boundary="' . $frontera . '"' . "\r\n";
  $cuerpo = '--' . $frontera . "\r\n"
          . 'Content-Type: text/plain; charset=UTF-8' . "\r\n\r\n"
          . $carga['texto'] . "\r\n"
          . '--' . $frontera . "\r\n"
          . 'Content-Type: ' . $carga['adjunto']['mime'] . '; name="' . $carga['adjunto']['nombre'] . '"' . "\r\n"
          . 'Content-Disposition: attachment; filename="' . $carga['adjunto']['nombre'] . '"' . "\r\n"
          . 'Content-Transfer-Encoding: base64' . "\r\n\r\n"
          . chunk_split($carga['adjunto']['contenido_base64']) . "\r\n"
          . '--' . $frontera . '--';
} else {
  $cabeceras .= 'Content-Type: text/plain; charset=UTF-8' . "\r\n";
  $cuerpo = $carga['texto'];
}

$ok = mail($destinatario, $asunto, $cuerpo, $cabeceras);
http_response_code($ok ? 200 : 500);
echo $ok ? '{"ok":true}' : '{"ok":false,"motivo":"envio_rechazado"}';
```

4. Guarde el archivo. La dirección del relay queda: `https://expoinmobiliariayconstruccion.com/relay/enviar.php`.

> **Nota.** El programa usa el envío del propio alojamiento de Hostinger, que está autorizado para el dominio (gracias a §1.3). Si con el tiempo el volumen creciera o los correos empezaran a caer en spam, docs/06 contempla la alternativa de un servicio de correo por internet (tipo Resend) o una instancia pagada de Render: sería cambiar solo las variables `RELAY_URL` y `RELAY_SECRETO`.

### 2.2 Aplicar en el servidor (Render)

En el panel de Render → su servicio de la API → **Environment**, agregue:

| Variable | Valor |
|---|---|
| `RELAY_URL` | `https://expoinmobiliariayconstruccion.com/relay/enviar.php` |
| `RELAY_SECRETO` | el secreto del paso 2.1 |

Guarde y deje que el servicio se reinicie.

**Comprobación.** La hará el propio sistema en §3.3 con el correo de prueba del panel.

---

## 3. La cuenta de envío en el panel de administración

**Para qué sirve.** Registrar la contraseña del buzón en la plataforma y poner límites sanos de envío.

### 3.1 Pasos

1. Entre al panel → menú **Envíos** → pestaña **Cuenta de envío**.
2. En **Contraseña del buzón**, escriba la contraseña del buzón `ventas@` (paso 1.1). Se guarda bajo llave y **nunca se vuelve a mostrar**.
3. **Tope diario**: cuántos correos como máximo saldrán por día (recomendado al inicio: **200**).
4. **Calentamiento diario**: volumen mientras el buzón gana reputación (recomendado: **50**, con la casilla **Activo** marcada). Súbalo de a poco en semanas siguientes.
5. Pulse **Guardar cuenta**.

### 3.2 La lista de exclusión

En **Envíos** → pestaña **Exclusión**: agregue aquí cualquier correo, dominio o teléfono que pidió no ser contactado. La plataforma **nunca** les enviará nada, ni automático. Revisar esta lista es una tarea permanente del administrador.

### 3.3 Comprobar que todo el correo funciona

En la misma pestaña, pulse **Enviar correo de prueba**. 

**Qué debe ocurrir.** Debe llegar a su correo de administrador el mensaje «Correo de prueba · EXPOINCO» en menos de un minuto. Si no llega, revise en este orden: la contraseña del buzón (§3.1), las dos variables de Render (§2.2), que el archivo `enviar.php` esté en la carpeta correcta de Hostinger (§2.1) y la carpeta de spam del destinatario.

---

## 4. Las claves de inteligencia artificial (paso a paso)

**Para qué sirven.** El asistente del administrador y la ayuda de las aplicaciones usan IA. Sin claves, **el sistema funciona igual** con reglas de la casa; con claves, sus respuestas son mejores. Los proveedores previstos tienen planes gratuitos.

### 4.1 Crear la clave maestra en el servidor (una sola vez)

Las claves que usted guarde en el panel se cifran con una clave maestra que vive solo en el servidor.

1. Genere un valor largo y aleatorio (40 caracteres o más) y guárdelo en lugar seguro.
2. En Render → Environment, agregue: `CLAVE_MAESTRA_IA` = ese valor.
3. Reinicie el servicio. **Importante:** si esta clave cambia o se pierde, las claves de IA guardadas dejan de poder usarse y habrá que registrarlas de nuevo.

### 4.2 Conseguir la clave de cada proveedor (en la página de cada uno)

**Gemini (Google) — recomendado para empezar:**
1. Entre a **aistudio.google.com** con una cuenta de Google.
2. Pulse **Get API key** (obtener clave) → **Create API key**.
3. Copie la clave generada y guárdela temporalmente en un lugar seguro.

**Groq:**
1. Entre a **console.groq.com** y cree una cuenta (puede entrar con Google).
2. Menú **API Keys** → **Create API Key**, póngale un nombre (por ejemplo «expoinco»).
3. Copie la clave; Groq la muestra **una sola vez**.

**OpenRouter:**
1. Entre a **openrouter.ai** y cree una cuenta.
2. Menú **Keys** → **Create Key**.
3. Copie la clave generada.

### 4.3 Dónde se aplican: en el panel, nunca en el código

1. Entre al panel → menú **Agentes IA** → pestaña **Proveedores del Admin**.
2. En «Registrar o reemplazar clave»: elija el **proveedor**, escriba la **clave** copiada, indique **prioridad** (1 = se usa primero) y, si quiere, un **modelo** (si lo deja vacío se usa el recomendado: `gemini-2.0-flash`, `llama-3.3-70b-versatile` o `meta-llama/llama-3.3-70b-instruct`).
3. Pulse **Guardar clave**.

**Qué debe ocurrir.** La tabla de proveedores muestra la fila con la insignia **«Definida»**. La clave no se vuelve a mostrar jamás: el panel solo sabe que existe. Repita el paso para cada proveedor que quiera activar; el orden de prioridad decide cuál se intenta primero y, si uno falla o no tiene cupo, se usa el siguiente.

### 4.4 Límites y gobierno del uso

En **Agentes IA** → pestaña **Gobierno**:

1. **Proveedores permitidos**: escriba los que autoriza, separados por coma (por ejemplo `gemini, groq`).
2. **Tiempo máximo de respuesta**: 20 segundos es un buen valor.
3. **Tope diario por ejecutivo** y **tope diario del Admin**: cuántas consultas de IA puede hacer cada persona por día (recomendado: 50 y 100). Con esto el gasto nunca se dispara.
4. Pulse **Guardar límites**.

**Comprobación.** En la pestaña Proveedores, «Llamadas hoy» comienza a contar cuando el asistente o las aplicaciones usan la IA. Si algo falla, el sistema sigue respondiendo con las reglas locales: nunca se queda mudo (docs/08).

### 4.5 Las claves de los ejecutivos

Cada ejecutivo registra **su propia clave** desde su aplicación (perfil de IA, RF-58): nunca ven la del administrador ni entre ellos. Esa pantalla llega con la aplicación del ejecutivo (fases A de docs/10); el cifrado y los topes ya están listos.

---

## 5. Los datos de la empresa, el evento y la web (panel → Configuración)

**Para qué sirve.** El sistema trae preparado el correo de envío (`ventas@expoinmobiliariayconstruccion.com`), pero **no** los datos legales ni las cuentas bancarias: el administrador los registra una vez y se usan en documentos, web y correos. Está detallado en la guía de usuario (`docs/17` §2.16); el orden recomendado es:

1. **Empresa**: complete razón social, NIT, dirección y teléfono (el correo de envío ya viene puesto como `ventas@expoinmobiliariayconstruccion.com`; déjelo así). **Sin la razón social y el NIT los documentos salen incompletos.**
2. **Evento**: confirme nombre, lugar y fechas (21 al 23 de abril de 2027).
3. **Reservas**: confirme 10 minutos de retención y 3 días de negociación (los valores recomendados ya vienen así).
4. **Web**: dirección del sitio y datos de contacto publicados.

**Comprobación.** Genere una propuesta de prueba (Reservas y ventas → cualquier operación → Documentos) y verifique que sale con el nombre y el NIT correctos.

---

## 6. Cuentas bancarias y QR de cobro

Pasos detallados en `docs/17` §2.17. Resumen: **Cuentas y QR** → «Registrar cuenta» → banco, titular, número, moneda, **imagen del QR** (foto o PNG/JPG del QR del banco), vencimiento del QR e instrucciones. 

**Importante:** registre al menos una cuenta **antes de la primera venta**: sin cuenta activa, el formulario de pagos no ofrece dónde depositar. Active y desactive cuentas según necesite; solo las activas se muestran.

---

## 7. Tipo de cambio y reglas de pago

1. Panel → **Configuración** → pestaña **Pagos**.
2. **Tipo de cambio (Bs por USD)**: escríbalo (por ejemplo `6.96`). **Sin este dato el sistema rechaza los pagos en bolivianos** (RF-49). Actualícelo cuando cambie; cada pago guarda el tipo que se usó ese día.
3. **Descuento máximo del ejecutivo**: el porcentaje máximo que sus vendedores pueden ofrecer (si queda vacío, no pueden descontar).
4. **Fecha límite de saldo**: por defecto, 15 días antes de la feria; ajústela si su política es otra.
5. **Vigencia de documentos**: horas de validez de la constancia y los enlaces (48 es un buen valor).

---

## 8. Plantillas de documentos y tema de marca

1. Panel → **Plantillas**: los modelos de constancia, invitación, propuesta, contrato y nutrición ya vienen redactados, en **borrador**. Revise cada uno con «Editar» y pulse **«Publicar»**. **Sin publicar la constancia, la reserva web no entrega constancia al cliente** (está diseñado así, docs/09).
2. En la misma pantalla, sección **Tema de marca**: nombre en los documentos, subtítulo, firma al pie y colores (#F5B301 primario, #3A3A3A secundario, #0D0D0D oscuro son los de EXPOINCO). Pulse **Publicar tema**.

---

## 9. El chat de la web y el ChatBot de WhatsApp

### 9.1 Chat de la página

1. **Chat y FAQ** → **Preguntas**: las preguntas iniciales ya están; edítelas a su estilo, use «Probar» y manténgalas **activas**.
2. **Configuración**: mensaje cuando no hay respuesta, largo máximo del mensaje (400 recomendado) y límites por visitante (15 mensajes cada 10 minutos).

### 9.2 ChatBot de WhatsApp (llega con la fase A3)

La API ya tiene listos sus ajustes (`/admin/chatbot/config`): número de WhatsApp del bot, topes por persona y hora de pausa al derivar con un humano. Se configurarán desde el panel cuando esa fase se construya; los valores de partida están en docs/11 §11.7.

---

## 10. El captcha de los formularios (Cloudflare Turnstile)

**Para qué sirve.** Protege los formularios públicos de robots, sin molestar a las personas.

1. Entre a **dash.cloudflare.com** (cuenta gratuita) → menú **Turnstile** → **Add site**.
2. Dominio: `expoinmobiliariayconstruccion.com`; modo: **Managed**. Cree el sitio.
3. Cloudflare entrega dos valores: **Site Key** (pública, para la web) y **Secret Key** (privada, para el servidor).
4. En Render → Environment: `TURNSTILE_SECRET` = Secret Key y `TURNSTILE_ACTIVO` = `true`. Reinicie.
5. La Site Key se entrega al equipo del sitio para incluirla en los formularios (queda anotada en la guía de despliegue del sitio, docs/16 §15).

**Comprobación.** Envíe una reserva de prueba desde la web: debe funcionar normalmente. Los intentos automatizados quedan rechazados.

---

## 11. El almacenamiento de archivos (Cloudflare R2)

**Para qué sirve.** Guardar comprobantes de pago, contratos subidos, imágenes QR y respaldos.

1. Entre a **dash.cloudflare.com** → menú **R2** → active el plan gratuito → **Create bucket**; nombre: por ejemplo `expoinco-archivos`.
2. En R2 → **Manage R2 API Tokens** → **Create API token**: permiso **Object Read & Write**, limitado a ese bucket. Entrega tres valores: **Access Key ID**, **Secret Access Key** y la **URL del endpoint**.
3. En Render → Environment, cargue: `R2_ENDPOINT`, `R2_BUCKET`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`.
4. Reinicie el servicio.

**Comprobación.** Suba una imagen QR en Cuentas y QR y vuelva a verla en pantalla: si se ve, el almacenamiento quedó bien.

---

## 12. Todas las variables del servidor, en una tabla

Se cargan en Render → Environment (o en `backend/.env` en local, docs/16 §2.4). **Ninguna se escribe en el repositorio.**

| Variable | De dónde sale | Obligatoria en producción |
|---|---|---|
| `DATABASE_URL` | Neon (guía de arranque, docs/16 §13) | Sí |
| `JWT_SECRET` | Valor aleatorio largo; firma las sesiones | Sí |
| `CLAVE_MAESTRA_IA` | Valor aleatorio largo (§4.1); cifra claves de IA y contraseña del buzón | Sí |
| `SECRETO_TAREAS` | Valor aleatorio largo; protege las tareas programadas (§14) | Sí |
| `RELAY_URL` y `RELAY_SECRETO` | El relay de Hostinger (§2) | Sí |
| `R2_ENDPOINT`, `R2_BUCKET`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` | Cloudflare R2 (§11) | Sí |
| `TURNSTILE_SECRET`, `TURNSTILE_ACTIVO` | Cloudflare Turnstile (§10) | Recomendada |
| `CORS_ORIGENES` | `https://www.tudominio,https://panel.tudominio` (docs/16 §15.2) | Sí |
| `ADMIN_CORREO`, `ADMIN_PASSWORD`, `ADMIN_WHATSAPP` | La primera cuenta de administrador (docs/16 §6) | Solo el primer arranque |
| `ZONA_HORARIA` | `America/La_Paz` | Ya viene así |
| `RETENCION_MINUTOS`, `NEGOCIACION_DIAS`, `AVISO_VENCIMIENTO_HORAS` | Reglas de negocio; también editables en el panel | Ya vienen así |
| `SENTRY_DSN` | Opcional, vigilancia de errores sin datos personales | No |
| `ENTORNO` | `produccion` en el servidor real | Sí |

La API **se niega a arrancar en producción** si falta alguna de las obligatorias con valor de ejemplo: es una protección, no una falla (docs/06).

---

## 13. El sitio y el panel publicados

1. **Dominios en Hostinger**: el dominio raíz y `www` apuntan al sitio compilado (docs/16 §15.4); el subdominio `panel` apunta al panel compilado; el subdominio `api` apunta a Render (registro CNAME según indique Render).
2. Al **compilar** cada aplicación defina `PUBLIC_API_URL=https://api.tudominio` (docs/16 §15.4): la dirección queda escrita en los archivos publicados.
3. `CORS_ORIGENES` en la API debe contener exactamente las dos direcciones públicas (§12).
4. Los tres comparten el mismo dominio raíz a propósito: así la sesión del panel funciona con seguridad (docs/06).

**Comprobación.** Abra la web, haga una reserva de prueba, véala en el panel y cancélela (docs/16 §15.5).

---

## 14. El programador de tareas externo

**Para qué sirve.** El plan gratuito de Render no incluye tareas programadas ni mantiene el servicio despierto. Un servicio externo llama a la API **cada minuto** y con eso se vencen reservas, salen los correos en cola y se generan los avisos (docs/06).

1. Cree una cuenta gratuita en un programador externo (por ejemplo **cron-job.org**).
2. Cree una tarea nueva que se ejecute **cada 1 minuto**, dirección: `https://api.tudominio/v1/internal/minuto`, método **POST**.
3. Agregue la cabecera `X-Secreto-Tareas` con el mismo valor de `SECRETO_TAREAS` de Render (§12).
4. Active la tarea.

**Comprobación.** En el programador debe ver respuestas correctas cada minuto. En el panel, los vencimientos ocurren solos: una retención de prueba de 10 minutos vence y libera el stand sin que nadie toque nada.

---

## 15. Lista de verificación final

Marque cada punto antes de abrir la venta al público:

- [ ] Buzón `ventas@` creado y probado por webmail (§1.1)
- [ ] SPF, DKIM y DMARC en PASS (§1.3)
- [ ] Relay respondiendo y variables cargadas en Render (§2)
- [ ] Cuenta de envío guardada y **correo de prueba recibido** (§3.3)
- [ ] Clave maestra de IA cargada y al menos un proveedor de IA «Definida» (§4)
- [ ] Datos de la empresa y NIT en Configuración; documento de prueba correcto (§5)
- [ ] Al menos una cuenta bancaria activa con su QR visible (§6)
- [ ] Tipo de cambio escrito y reglas de pago revisadas (§7)
- [ ] Plantillas de constancia, propuesta y contrato **publicadas**; tema de marca publicado (§8)
- [ ] FAQ activas y chat respondiendo en la web (§9)
- [ ] Captcha activo y formulario de reserva de prueba funcionando (§10)
- [ ] Almacenamiento R2 probado con una imagen QR (§11)
- [ ] Sitio y panel publicados en sus dominios; reserva de prueba vista en el panel (§13)
- [ ] Programador de tareas activo y un vencimiento de prueba observado (§14)
- [ ] Lista de exclusión revisada (§3.2)

Con toda la lista marcada, la plataforma está lista para vender.

---

## 16. Dudas frecuentes de configuración

| Pregunta | Respuesta |
|---|---|
| Cambié `CLAVE_MAESTRA_IA` y ahora la IA y el correo de prueba fallan | Es el comportamiento diseñado: la clave maestra protege esos secretos. Vuelva a registrar la contraseña del buzón (§3.1) y las claves de IA (§4.3) con la clave maestra nueva. |
| El correo de prueba no llega | Siga el orden de §3.3. Cada envío queda registrado en Envíos → Cola con su error exacto: léalo ahí. |
| Quiero usar otro buzón que no sea `ventas@` | El remitente está fijo por diseño (docs/09). Cambiarlo es una decisión de alcance: consúltela con el equipo técnico para ajustar la constante y la plantilla del relay. |
| ¿Dónde veo cuánta IA se consume? | Panel → Agentes IA → Proveedores del Admin: «Llamadas hoy» contra el tope. Los topes diarios de Gobierno evitan sorpresas. |
| ¿Las claves de IA se pueden pegar en un archivo del servidor? | No se debe: van solo en el panel, cifradas. En el servidor solo vive la clave maestra que las protege. |
| El programador de tareas muestra error 403 | El valor de la cabecera no coincide con `SECRETO_TAREAS` de Render: iguale ambos (§14). |
