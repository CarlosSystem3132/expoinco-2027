# 05 · Flujos por rol

## 1. Reserva desde el plano web
**Selección**, de dos formas:
- **Por stand:** la empresa elige en el plano todos los stands disponibles que requiera (sin máximo, de cualquier ubicación) y para cada uno el paquete Básico (por defecto) u Oro. El total es la suma de todos.
- **Por paquete:** elige Oro (1 stand), Platino (2) o Diamante (3); el sistema la invita a elegir exactamente esa cantidad de stands disponibles. El precio del paquete incluye los stands.

**Reserva:**
1. La empresa pulsa «Continuar reserva».
2. El sistema retiene los stands para todos durante 10 minutos (configurable). Si uno no está libre, no retiene ninguno: «Stand reservado, seleccione otro».
3. La empresa completa el formulario. La API valida Turnstile y tasa.
4. «Cancelar» o vencer la retención libera los stands de inmediato.
5. «Confirmar reserva»: valida duplicados (07), vincula la empresa existente o la crea, conserva al ejecutivo propietario o asigna uno por equidad y pasa los stands a Bloqueado (en la web: «Reservado»), en una sola transacción. Origen `web`.
6. Envía la confirmación de reserva a la empresa y notifica al ejecutivo; en su app ve los datos de la empresa y el seguimiento (constancia generada).
7. La web muestra código, stands y ejecutivo, con «Descargar constancia» y «Contactar ejecutivo por WhatsApp».
8. El contacto abre `wa.me` **del ejecutivo asignado** con el texto: «Hola, realicé mi reserva de los stands {stands}, código {codigo}, soy la empresa {empresa}». La empresa abre WhatsApp en el navegador y queda redirigida al número de su ejecutivo. Si el navegador bloquea la apertura, la web muestra el botón «Abrir WhatsApp» con el mismo enlace. **No hay números de WhatsApp fijos en el sitio ni se usa la API de WhatsApp.**
9. El ChatBot lee el código del texto; si solo llega un archivo o falta el código, lo pide (no lee imágenes ni PDF). Con código válido desde el número registrado, el ChatBot responde con opciones (si el número no coincide, solo avisa al ejecutivo):
   - **1. Realizar pago:** contado o 2 cuotas. Al elegir pasa a En negociación y se congela el precio. Después: cuenta bancaria (texto) o QR (enlace). También puede abrir el enlace del modelo de contrato o solicitar descuento. Para concretar la venta notifica al ejecutivo con el historial.
   - **2. Coordinar con el ejecutivo:** lo notifica para continuar la negociación; el stand sigue Bloqueado.
10. El ejecutivo genera el contrato, aplica un descuento permitido, edita el cuerpo, registra la venta y adjunta el comprobante.

## 2. Botón flotante de WhatsApp web
Formulario con consulta → detección de duplicado → ejecutivo propietario o asignación → origen `whatsapp_web` → aviso en panel/app → `wa.me` **del ejecutivo asignado**, con texto y código de referencia. La empresa abre WhatsApp en el navegador; si este bloquea la apertura, se muestra el botón «Abrir WhatsApp». El ChatBot de la app del ejecutivo responde según la consulta: informa, envía el enlace de la propuesta (solo con plantilla oficial publicada y precios vigentes), etc. No hay números fijos ni API de WhatsApp.

## 3. Chat web
Responde desde las FAQ. **Sin coincidencia**: «En este momento no puedo responder, déjanos tus datos y un ejecutivo te contactará». Ofrece formulario corto (origen `chat`) y WhatsApp, con el mismo `wa.me` del ejecutivo asignado y el mismo botón «Abrir WhatsApp» si el navegador bloquea la apertura. Sigue 1 o 2 y vincula la conversación.

## 4. Cliente que escribe directo al WhatsApp del ejecutivo
1. El ChatBot responde con opciones, informa, propone stands disponibles según el rubro y promociones, e inicia la reserva.
2. Pide datos con guion fijo.
3. La app consulta duplicados. Empresa nueva: queda con ese ejecutivo (origen `whatsapp`). De otro ejecutivo: la invita a ver el plano en la web con el enlace (sigue el flujo 1).
4. Si no pertenece a otro ejecutivo, continúa con la reserva, la derivación al ejecutivo, etc.

El ChatBot responde según el origen.

## 5. Ejecutivo
- **Día:** alertas, empresas sin seguimiento y acciones preparadas por el agente (invitación, nutrición, propuesta, recordatorio) para revisar y enviar.
- **Cartera:** registra o importa CSV sin aprobación. Solo se guardan empresas cuyo correo y WhatsApp no existan; las demás se informan como «ya existe o pertenece a otro ejecutivo». No se envía ningún correo automático: el agente prepara la estrategia de cada empresa nueva y el ejecutivo aplica sus acciones manualmente (envíos desde el buzón de EMC).
- **Recordar 2.ª cuota:** selecciona empresa → genera recordatorio → envía por correo o WhatsApp (botón que abre WhatsApp con el mensaje cargado).
- **Venta desde plano:** selecciona stands Disponibles → «Iniciar venta» → En negociación → completa el formulario.
- **Pago:** primera cuota → Reservado; pago completo → Vendido. Adjunta comprobante.
- **Cambios en negociación:** puede cambiar o agregar stands Disponibles y paquete.
- **Bloqueos:** permanecen hasta que los cambie; el agente sugiere liberar o aplicar una nueva estrategia.
- **Cancelar:** en Bloqueado o En negociación, con motivo. Con pagos, solo el Admin.
- **ChatBot:** activar, pausar, tomar un chat, editar reglas.

## 6. Admin
**Puesta en marcha:** datos de EMC, cuenta de correo, configuración, rubros, stands, paquetes, cuentas y QR, plantillas publicadas, FAQ, conocimiento, ejecutivos, importación inicial.
**Operación:** alertas, reasignaciones, envíos, reportes, venta directa (mismos pasos que el ejecutivo), extensiones, conciliación y anulación de pagos, baja de ejecutivos, cancelaciones con devolución, promociones y notificaciones.

## 7. Ejecutivo con el agente
Define su estrategia y nivel → las reglas locales detectan pendientes → el agente prioriza y prepara acciones → el ejecutivo aprueba, edita o descarta → la app ejecuta por la API → se registra el resultado → el agente propone el siguiente paso. Lo aprobado en escritorio lo ejecuta el teléfono al sincronizar.

## 8. Admin con el agente
El cron (o «Analizar ahora») calcula métricas → la API sanitiza → el enrutador genera propuestas → llegan a la bandeja → el Admin aprueba, edita o descarta → la API ejecuta con sus servicios existentes → queda en auditoría.
