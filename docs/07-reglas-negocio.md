# 07 · Reglas de negocio

## Estados del stand
Disponible · Bloqueado (sin vencimiento) · En negociación (3 días) · Reservado (primera cuota pagada) · Vendido (pago completo). Web: Disponible; Reservado (los tres intermedios); Vendido. Un stand inhabilitado no se ofrece.

| Desde | Disparador | Actor | Hacia |
|---|---|---|---|
| Disponible | Confirmar reserva web o ChatBot | Empresa, ChatBot | Bloqueado |
| Disponible | Iniciar venta | Ejecutivo, Admin | En negociación |
| Bloqueado | Elegir pago en el ChatBot o inicio manual | ChatBot, Ejecutivo, Admin | En negociación |
| Bloqueado | Liberación o cancelación | Ejecutivo, Admin | Disponible |
| En negociación | Primera cuota | Ejecutivo, Admin | Reservado |
| En negociación | Pago completo | Ejecutivo, Admin | Vendido |
| En negociación | Vence | Sistema | Bloqueado |
| En negociación | Cancela | Ejecutivo, Admin | Disponible |
| Reservado | Pago del saldo | Ejecutivo, Admin | Vendido |
| Reservado, Vendido | Cancelación con motivo y devolución | Admin | Disponible |

**Retención web:** mientras la empresa llena el formulario, los stands quedan retenidos 10 minutos (configurable); no es un estado del stand. No admite otra selección y en la web se muestra «Reservado».

El bloqueo no vence: permanece hasta que el ejecutivo asignado (o el Admin) cambie el estado. El agente solo sugiere; no libera.

Negociación: aviso 24 h antes; el ejecutivo extiende una vez (3 días); el Admin, las que requiera, con motivo.

## Stands y paquetes
| Paquete | Stands de 3×3 m | Precio inicial USD | Beneficios iniciales |
|---|---|---|---|
| Básico (por defecto) | 1 | 98 por m² (882) | Panelería, energía eléctrica, limpieza, seguridad y cenefa |
| Oro | 1 | 1.800 | Marca en volantes, afiches, web oficial y redes del evento |
| Platino | 2 | 2.850 | Logotipo en campaña, frontis principal, web y material impreso · entrevistas en redes · 10 % de descuento en ferias itinerantes |
| Diamante | 3 | 3.800 | Campaña masiva (TV, radio, prensa, pantallas LED, redes, frontis) · entrevistas digitales y megatienda online · 20 % de descuento en próximas ferias, incluida Miami |

Precios, beneficios y textos son valores iniciales de la plantilla oficial; el Admin los edita en el panel. El precio del paquete incluye sus stands.

- El precio de un paquete superior reemplaza el de sus stands. Precios y beneficios los configura el Admin.
- No hay máximo de stands por empresa. Por stand, cada uno lleva Básico u Oro; por paquete, la cantidad de stands es exacta. Ubicación libre.

## Precio final
Subtotal → promoción vigente o descuento del ejecutivo (no se suman) → total. El Admin define los porcentajes permitidos; el ejecutivo no puede superarlos ni editar el total.

El precio y la promoción se congelan al **iniciar la negociación** y rigen mientras siga activa, incluidas las extensiones. En el bloqueo el precio es referencial. Si la negociación vence o se cancela, se recalcula.

## Cambios y cancelación parcial
- Cambio de stand: en Bloqueado o En negociación lo hace el ejecutivo; en Reservado o Vendido, el Admin. El stand nuevo debe estar Disponible y toma su precio vigente.
- Cancelación parcial de un paquete: los stands restantes pasan al paquete de su cantidad (2: Platino; 1: Básico u Oro) y se recalcula. Con pagos, solo el Admin.
- Los pagos válidos se conservan; la diferencia queda como saldo o como devolución que registra el Admin.

## Pagos
- Moneda base USD; se admite Bs. El Admin fija el tipo de cambio y cada pago guarda el aplicado.
- Contado o 2 cuotas. Cuota 1 ≥ 50 % del total. Saldo hasta 15 días antes de la feria.
- Todo pago exige comprobante (o recibo) y número de transacción o recibo, sin repetidos.
- El pago registrado cambia el estado del stand y queda «pendiente de conciliación». El Admin lo concilia u observa.
- Solo el Admin anula o corrige un pago, con motivo. El estado se recalcula con los pagos válidos: sin primera cuota suficiente vuelve a En negociación (plazo nuevo de 3 días); sin pago completo, a Reservado.
- Saldo vencido: alerta al Admin y al ejecutivo; el Admin decide. No se libera solo.

## Empresas y cartera
- Estado: activa o descartada. «Nuevo» = sin seguimiento. Los documentos y contactos son seguimiento, no estados.
- Duplicado = coincide correo **o** WhatsApp: si al menos uno coincide, la empresa no se guarda (alta, edición, CSV, web y ChatBot).
- Reserva web de una empresa existente: si los datos coinciden con una sola, la reserva se vincula a ella sin crear otra; si apuntan a dos distintas, se rechaza y se pide contactar por WhatsApp.
- Baja de un ejecutivo: el Admin reasigna en una sola operación cartera, bloqueos, negociaciones y tareas; las acciones pendientes de su agente se descartan.
- Origen: web, whatsapp_web, whatsapp, chat, local (manual o CSV).
- Asignación automática al ejecutivo activo con menos empresas activas; desempate rotativo. Excepciones: propietario existente, registro por el propio ejecutivo, cliente que le escribe directo, o elección del Admin.
- Admin puede dejar sin asignar; alerta diaria.
- El ejecutivo ve solo su cartera. El ocupado/libre del plano es visible para todos, sin datos del cliente.
- «Limpiar seguimiento» (Admin, o ejecutivo en sus empresas) oculta registros; no borra auditoría ni ventas.
