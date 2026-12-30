# 09 · Documentos, correos y recordatorios

## Plantillas
Tipos: constancia, invitación por correo (texto plano), invitación comercial, propuesta, contrato, nutrición.

- Diseño: `design/EXPOINCO_PLANTILLA.html` (referencia inmutable; cambios los aprueba el dueño), implementado en `templates/layouts/expoinco/`. Carta (por defecto) y A4.
- `membrete`: constancia, propuesta, contrato. `invitacion`: invitación comercial. Correo de invitación y nutrición: texto plano.
- Marca: `#0D0D0D`, `#F5B301`, `#3A3A3A`; Montserrat y Fira Sans.
- **Una sola hoja**, también el contrato; si no cabe se rechaza (`document_overflow`).
- Cuerpo en bloques `texto`, `texto_formato`, `clausula`; los bloqueados no se editan. Se rechaza sintaxis de plantilla y variables fuera de la lista.
- Los textos actuales son ejemplos (incluidas las menciones a Santa Cruz y otras ciudades): el Admin los edita y publica; el ejecutivo usa solo versiones publicadas.

Variables permitidas, formato `{{grupo.campo}}`:

| Grupo | Campos |
|---|---|
| empresa | razon_social, nit, rubro, ciudad, pais |
| contacto | nombre, cargo, saludo, correo, whatsapp |
| stand | codigo, zona, tipo, area_m2, precio_base, precio_m2, beneficios_estandar |
| paquete | nombre, precio, beneficios |
| total | precio_stand, precio_paquete, precio_aplicado, descuento, final |
| moneda | (sin campo) |
| ejecutivo | nombre, cargo, whatsapp, correo |
| evento | nombre, fecha, fecha_larga, anio, lugar |
| documento | codigo, fecha_emision, fecha_emision_larga, validez_hasta |
| remitente | razon_social, nit, datos_legales, correo, direccion, contacto, area, ciudad, whatsapp, telefono_fijo |
| sitio | url |
| condiciones | vigencia, pago |

- `bloqueo.minutos` se retira: el bloqueo no vence. En `stand`, `zona` es el sector y `tipo` queda sin uso.
- El WhatsApp de botones y documentos es el del ejecutivo asignado.
- Las variables `stand.*` describen un solo stand. Se añade la lista `stands[]` (código, sector, área, paquete, precio) para documentos con varios; el documento sigue en una hoja o se rechaza.
- Constancia: código, stands, paquete, precio referencial y ejecutivo; sin vencimiento.
- El archivo emitido no cambia aunque cambie la plantilla.

## Correo
Todo sale de `ventas@expoinmobiliariayconstruccion.com` (buzón configurado por el Admin, contraseña cifrada; envío mediante el relay de 06). Nunca desde correos personales. No se leen respuestas. Se registra cada envío y su error; se avisa al ejecutivo. 3 intentos. Topes diarios, calentamiento, exclusión y enlace de baja. Configurar SPF, DKIM y DMARC.

## Invitación
No se envía automáticamente al crear ni al importar una empresa. Es una acción de la estrategia: el ejecutivo la revisa y la envía manualmente desde la app. Texto plano sin adjuntos; respeta exclusión y topes. El reenvío también es manual.

Todo correo, incluido el que ordena el ejecutivo, sale del buzón de EMC, nunca de su correo.

## Nutrición
Para empresas que se registraron o iniciaron reserva y no continuaron. El agente la propone y prepara a los 7 días sin actividad, máximo 3 envíos; **el ejecutivo la envía manualmente**. Indica que puede continuar: confirma si conserva su bloqueo (consultándolo al enviar) o, si fue liberado, invita a elegir otro. Deja de proponerse con venta, descarte, exclusión o nueva actividad.

## Recordatorio por WhatsApp
El agente prepara el texto; el ejecutivo lo envía con el botón que abre WhatsApp. Máximo igual al de correo y nunca a excluidos.

## Pago para cerrar la venta
1. Con el stand En negociación, el ChatBot (a elección del cliente) envía la cuenta en texto o el enlace al QR; el ejecutivo también puede compartirlos.
2. El ejecutivo genera el contrato con esos datos y lo comparte (Android: menú compartir; escritorio: descargar y adjuntar). El ChatBot solo envía el enlace al modelo, sin datos ni firma.
3. La empresa paga y envía el comprobante por el mismo chat.
4. La app avisa que llegó un archivo, sin leerlo.
5. El ejecutivo verifica el abono, adjunta el comprobante y registra el pago: primera cuota = Reservado, total = Vendido.

El ChatBot no valida comprobantes ni confirma pagos. Si la negociación está por vencer, la app lo alerta.
