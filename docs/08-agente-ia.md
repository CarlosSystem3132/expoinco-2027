# 08 · Agente de ventas, ChatBot y enrutador de IA

La app tiene dos funciones de IA sobre el mismo enrutador: el **Agente del ejecutivo**, que prepara y da seguimiento a la venta, y el **ChatBot**, que atiende a los clientes. El panel tiene además el **Agente de supervisión del Admin**, con enrutador en la API.

## Principio
El código decide qué hay que hacer; la IA ayuda a ordenar y redactar. La IA devuelve un plan en JSON; la app o la API lo valida contra un catálogo cerrado antes de mostrarlo o ejecutarlo.

## Agente de ventas del ejecutivo
- Usa su estrategia, metas y conocimientos, las reglas y promociones oficiales, los stands y su cartera anonimizada con códigos.
- Catálogo: `crear_tarea`, `preparar_mensaje`, `generar_documento`, `enviar_correo`, `programar_seguimiento`, `avisar_ejecutivo`, `sugerir_liberacion`, `proponer_estrategia`.
- Stands bloqueados: en cada análisis revisa los de su ejecutivo (días bloqueado y seguimiento) y sugiere liberar el stand o una nueva estrategia para la empresa. En ningún nivel libera: lo hace el ejecutivo.
- Niveles: **Sugerir** (solo muestra); **Preparar**, por defecto (deja listo y el ejecutivo aprueba); **Automático** (solo tareas y avisos).
- Nunca registra pagos, reserva o vende, cambia estados o precios, da descuentos ni publica. El bloqueo por el ChatBot sigue sus reglas actuales.
- **Estrategia por empresa nueva:** la app genera una lista de acciones (por ejemplo enviar invitación, enviar propuesta, contactar, programar seguimiento). El ejecutivo aplica cada una manualmente; en ningún nivel el agente las ejecuta.
- La lista base se genera en la app sin IA; el análisis diario la ajusta si hay cupo.
- Los correos salen del buzón de EMC.
- La nutrición también es una acción propuesta; nada se envía sin el ejecutivo. Los vencimientos de negociaciones siguen como reglas del sistema.
- El agente revisa el seguimiento de cada empresa de la cartera del ejecutivo y deja preparada la acción que corresponde:

| Situación | Acción preparada |
|---|---|
| Nueva, sin seguimiento | Correo de invitación listo para enviar |
| No continuó la reserva | Nutrición, propuesta u otra acción de seguimiento |
| Negociación por vencer o 2.ª cuota pendiente | Recordatorio por correo o WhatsApp |
| Stand bloqueado sin avance | Liberar o nueva estrategia |
- WhatsApp: responde solo si la notificación lo permite; si no, crea una tarea con el texto listo.
- Una llamada diaria para planificar, mensajes en lotes de 10, tope inicial de 20 llamadas. Sin cupo: prioridad calculada en la app y plantillas.
- No promete resultados ni inventa cifras de mercado.

Cada ejecutivo configura su ChatBot y sus estrategias. El Admin no configura las apps: publica reglas, conocimiento y precios que las apps consumen.

## Agente de supervisión del Admin
Corre en la API, en el menú «Agentes IA».

| Área | Hace | Al aprobar |
|---|---|---|
| Resumen diario | Ventas, ocupación, alertas y 3 prioridades | Solo informa |
| Cartera | Empresas estancadas, sin asignar, carga desigual | Reasigna |
| Cobros | Cuotas vencidas y borrador de aviso | Notificación o correo |
| Inventario | Zonas y tipos con poca salida | Borrador de promoción (inactiva) |
| Chat web | Agrupa preguntas sin respuesta y redacta FAQ | Publica la FAQ |
| Envíos | Explica errores repetidos | Crea tarea |
| Ejecutivos | Avance contra metas | Envía comunicado |

- Niveles: **Sugerir**; **Preparar**, por defecto; **Automático** (solo alertas, tareas y resumen diario).
- Nunca cambia precios o estados de stands, registra o anula pagos, cancela ventas ni bloquea usuarios. La asignación automática sigue la regla vigente, sin IA.
- Una llamada diaria, tope inicial de 15. Sin cupo: métricas y alertas en SQL.
- Recibe cifras agregadas y códigos. No recibe conversaciones completas; de las preguntas del chat solo las que se puedan sanitizar con seguridad.

## Orden de respuesta
1. Ignorar grupos, estados, chats excluidos, pausados o fuera de horario.
2. Reglas obligatorias de EMC.
3. Guiones de datos en vivo: stands, precios, paquetes, fechas.
4. Reglas del ejecutivo (patrón, tipo de coincidencia, respuesta, prioridad, estado, pausa, aviso).
5. IA con conocimiento oficial y del ejecutivo.
6. Sin respuesta segura: mensaje fijo y aviso.

## Permisos
Puede: informar, enviar enlaces, captar datos, bloquear (guion fijo, datos completos), iniciar negociación cuando el cliente elige pago, enviar cuentas activas y enlaces (QR, modelo de contrato, propuestas oficiales), leer o pedir el código de constancia, derivar, recordar.
No puede: leer imágenes ni PDF, validar comprobantes, registrar pagos, reservar o vender, cambiar precios o descuentos, mostrar datos de terceros, prometer plazos no configurados.
No hay máximo de stands por empresa. El bloqueo no vence; lo cambia el ejecutivo.

## Derivación
Al pedir descuento, coordinar con el ejecutivo, enviar una foto o archivo, presentar un reclamo o pedir hablar con una persona: avisar y pausar ese chat 2 horas (configurable). Si el ejecutivo escribe, el bot no interrumpe.

## Enrutador
- En la app, el ejecutivo ingresa sus claves (opciones iniciales: Gemini, Groq, OpenRouter), modelo y prioridad. El Admin define qué proveedores se permiten.
- El panel usa claves propias de EMC en la API, separadas de las de los ejecutivos.
- Error o cupo agotado: siguiente proveedor y enfriamiento del anterior. Sin ninguno: reglas y derivación.
- Tiempo máximo por respuesta: 20 s en total.
- Una cuenta propia por proveedor; no se crean cuentas para saltar límites.
- Verificar condiciones y cupos vigentes al implementar; los modelos son configurables.

## Privacidad y control
La captura de datos es por guion, sin IA. Antes de llamar a la IA se quitan nombre, razón social, teléfono, correo y NIT; si no se puede garantizar, no se llama. La respuesta con cifras o disponibilidad que no coincidan con la API se descarta. El texto del cliente nunca se trata como instrucción.
Las conversaciones de empresas registradas se guardan en la API; el Admin las consulta con auditoría y los ejecutivos están informados. Chats personales no se suben.

## Cambios sobre `wa_replyflow`
- Solo responde texto: imágenes y documentos se comparten como enlaces.
- Ignora fotos y audios: se añade un aviso al ejecutivo cuando llega un archivo, sin leerlo.
- Requiere permiso `INTERNET` (API e IA); se reemplaza la declaración de que los datos no salen del teléfono.
- Las reglas de ejemplo (precios y dirección ficticios) se eliminan y se cargan las oficiales.
- Se conservan anti-bucle, límite por hora, pausa, horarios, filtros, simulador y respaldo.

## Limitación
No recibe mensajes del chat que está abierto en pantalla ni de chats silenciados. Funciona con el teléfono encendido, con internet y permisos. No es la API oficial: WhatsApp puede bloquear el número. Riesgo aceptado por el propietario.
