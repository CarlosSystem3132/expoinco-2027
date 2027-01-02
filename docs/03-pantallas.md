# 03 · Pantallas

## 1. Panel Admin
App Astro con islas interactivas en `panel.dominio`, responsive, con el mismo diseño de marca.

Menú: Inicio · Empresas · Plano e inventario · Paquetes · Reservas y ventas · Plantillas · Ejecutivos · Chat y FAQ · Reportes · Agentes IA · Configuración · Auditoría.

**Inicio.** Stands disponibles, % vendidos, número de ventas, anticipos, monto total, embudo de seguimiento, carga por ejecutivo. Alertas con contador (clic abre el recurso): venta nueva, tarea automática atrasada, cuenta de envío con error, cuota vencida, empresa sin asignar (diaria).

**Empresas.** Botones: Nueva empresa, Descargar modelo CSV, Importar, Exportar, Filtros. Columnas: Empresa, Rubro, Ejecutivo, Seguimiento (o «Sin seguimiento»). Ficha flotante:
- Resumen: razón social, contacto, cargo, NIT, rubro, correo, país, departamento, ciudad, WhatsApp, teléfono, ejecutivo, origen, activa/descartada.
- Seguimiento: invitación, constancia, propuesta, contrato, nutrición, contactos, ventas (stand, paquete, precio, descuento, fecha).
- Reasignar: reasignar, descartar (motivo), limpiar seguimiento.
- Historial: auditoría.

**Importar (4 pasos).** 1) Modelo y carga `.csv` de máx. 5 MB. Columnas: empresa, rubro, nombre del contacto, cargo, correo, WhatsApp, teléfono, ciudad, país. 2) Repartir por menor cartera, asignar a uno o dejar sin asignar. 3) Vista previa: válidas, errores, duplicadas; descargar errores. 4) Confirmar y ver resumen.

**Plano e inventario.** Plano con los cinco estados y filtros por sector y estado. Ventana: código, sector, ubicación, área, estado, inhabilitar/habilitar, historial; «Detalle» si está vendido (empresa, fecha, ejecutivo, precio, paquete). Crear stand: código*, sector*, ubicación, área*, precio por m²*, precio fijo, paquete por defecto, notas.

**Paquetes.** Lista: nombre, precio, descripción, stands incluidos, activo. Edición: nombre*, descripción, precio*, stands incluidos (1, 2 o 3)*, beneficios por cada stand incluido* (ordenables), activo, orden. Crear, editar, activar, reordenar. Con ventas no se elimina.

**Reservas y ventas.** Lista y filtros; venta directa (formulario §4); negociar, pagos, conciliar, anular pago, registrar devolución, cambiar stand, cancelación parcial, cancelar, extender.

**Plantillas.** Lista: nombre, tipo, versión, predeterminada, estado. Nueva, duplicar, archivar, editar por bloques, insertar variable, bloquear cláusula, vista previa, publicar, restaurar, predeterminar. Tema: logo, colores, encabezado, pie, publicar. Envíos: Cola (estado, destinatario, ejecutivo, fecha, cancelar, error) · Exclusión (correos, dominios, teléfonos) · Cuenta de envío (estado, tope, calentamiento, prueba).

**Ejecutivos.** Columnas: nombre, correo, WhatsApp, estado, oportunidades, ventas, última conexión. Obligatorios: correo, contraseña, rol, WhatsApp. Opcionales: nombre, apellido, CI, dirección, metas. Crear, editar, bloquear, desactivar, restablecer (contraseña visible una vez), reasignar cartera, dar de baja con reasignación total, desempeño.

**Chat y FAQ.** Preguntas (pregunta, respuesta, palabras clave, activa; nueva, editar, activar, desactivar, probar) · Configuración (mensaje sin coincidencia, caracteres por mensaje, mensajes por IP y ventana) · Historial (fecha, intención, derivación, texto).

**Agentes IA.** Pestañas:
- Bandeja: resumen diario y propuestas (área, motivo, datos usados, estado); aprobar, editar, descartar; botón «Analizar ahora».
- Ajustes del agente: nivel de autonomía, hora del análisis y cupo.
- Proveedores del Admin: claves (solo se escriben, no se vuelven a mostrar), prioridad, modelos, probar.
- Gobierno: conocimiento oficial, reglas obligatorias, proveedores permitidos, límites y consulta auditada de conversaciones comerciales.

**Configuración.** Empresa: razón social*, NIT*, correo de envío*, contacto*, dirección*, teléfono, web, logo, campos legales · Horario: zona, días, horas, ventana operativa · Evento: nombre, fecha, lugar, meta · Reservas: retención del formulario (10 min), negociación (3 días), aviso (24 h) · Pagos: cuentas, QR, moneda, tipo de cambio, porcentajes de descuento permitidos, vigencia de documentos, fecha límite de saldo · Rubros · Textos legales · Promociones con crear, editar, activar y desactivar (nombre, tipo, detalle, stands, fechas, rebaja) · Notificaciones (destino, nombre, detalle, desactivar) · Web (evento, contactos, textos) · Respaldos (Excel: empresas, seguimiento, ventas, ejecutivos).

**Cuentas y QR** (en Configuración, Pagos). Banco*, titular*, número*, tipo*, moneda*, imagen QR (PNG/JPG), vencimiento del QR, instrucciones, activa. Vista previa, alerta de QR por vencer y auditoría de cambios.

**Reportes.** Ocupación, ventas y cobros, embudo, desempeño; exportar. **Auditoría.** Fecha, usuario, acción, entidad, detalle; filtros, exportar; solo lectura.

## 2. Sitio web
La página existente no se reconstruye; se conecta a `/v1/public`. El botón flotante, el plano y los paquetes usan el formulario con asignación equitativa y abren el `wa.me` del ejecutivo asignado (sin números fijos ni API de WhatsApp). La empresa abre WhatsApp en el navegador y queda redirigida al número de su ejecutivo; si el navegador bloquea la apertura, se muestra el botón «Abrir WhatsApp» con el mismo enlace. Sin lista de espera para stands reservados. Precios y textos se administran desde el panel. En la sección comercial solo se muestran los paquetes Oro, Platino y Diamante; el paquete Básico no se anuncia porque todo stand lo incluye por defecto, y al seleccionar un stand en el plano se muestra con el Básico por defecto y la opción de elegir Oro (también de un solo stand).
Selección por stand o por paquete, total calculado y botones «Continuar reserva», «Confirmar reserva» y «Cancelar».
Plano y ventana del stand (área, precio, beneficios, paquetes) · solicitud (empresa*, contacto, correo*, rubro*, país*, WhatsApp*) · resultado (código, ejecutivo, constancia, botón WhatsApp) · formulario flotante de WhatsApp (empresa, contacto, correo, rubro, país, WhatsApp, consulta) · chat.

## 3. App del ejecutivo
Menú: Inicio · Empresas · Plano · Reservas y ventas · Plantillas · Mis reportes · Agentes IA · Mi perfil · ChatBot.

**Inicio.** Oportunidades activas, sin seguimiento, propuestas, reservas, ventas, total, meta, «Hoy» (próximas y vencidas), alertas, ChatBot activo/inactivo.

**Empresas.** Solo propias. Agregar, Importar CSV (vista previa). Ficha: Resumen (sin reasignación) · Estrategia (acciones propuestas; aplicar, editar o descartar) · Seguimiento · Acciones (invitación, constancia, propuesta, nutrición, contrato; editar, vista previa, descargar, enviar; descartar; limpiar seguimiento) · Logs del ChatBot · Historial.

**Plano.** Cinco estados; solo los Disponibles se seleccionan (sin máximo).

**Reservas y ventas.** Bloqueos (con días transcurridos; liberar), negociaciones propias, cambio de stand, cuotas y comprobantes.

**Ficha de la operación.** Resumen con etapa, vencimiento, forma de pago, primera cuota pactada, fecha de la segunda cuota (en rojo si venció), fecha tope del saldo, pagado y saldo. Acciones: registrar pago con comprobante adjunto desde el teléfono (PDF/JPG/PNG ≤ 5 MB, monto prellenado con lo pactado), generar documento con los detalles de la negociación, generar contrato desde la plantilla publicada, compartir por WhatsApp con enlace temporal o enviar por el correo de EMC, extender 3 días y cancelar con motivo.

**Formulario de negociación (desde el plano).** Empresa, paquete, forma de pago (Contado o 2 cuotas), contacto y cargo opcionales y descuento permitido mostrando el máximo fijado por el Admin. Con 2 cuotas exige el monto de la primera cuota (mínimo 50 % del total) y la fecha comprometida de la segunda cuota o saldo (nunca pasada ni posterior a la fecha tope).

**Sin conexión (RNF-06).** Banner global con la fecha del último dato guardado; empresas, operaciones, plano, paquetes, cuentas, notificaciones y conocimiento oficial se leen de la caché local con aviso; empresas nuevas con KYC y conocimientos propios se capturan en local y se envían al volver la conexión; vender, cobrar y generar documentos exigen internet y lo avisan.

**Plantillas.** Código, nombre, tipo, estado, fecha; solo publicadas; duplicar y editar cuerpo.

**Mis reportes.** Ocupación general, oportunidades por etapa, ventas, progreso, exportar CSV, respaldo Excel.

**Mi perfil.** Editable: nombre, experiencia, metas personales, detalles, contraseña. Solo lectura: correo, rol, WhatsApp.

**Agentes IA.** Pestañas:
- Agente: bandeja de acciones (aprobar, editar, descartar), nivel de autonomía, conversación y accesos a «Plan de la semana», «Priorizar cartera», «Propuesta de campaña» y «Redactar mensaje».
- Mi estrategia: objetivos, público, rubros prioritarios, tono, oferta y canales.
- Planes: propuestas guardadas y tareas con estado.
- Proveedores: claves, prioridad, modelos, prompts, probar.

En escritorio están todos los menús. ChatBot muestra reglas, registros, ajustes y simulador; responder WhatsApp ocurre en el teléfono.

**ChatBot.** Panel (respuestas, reglas activas, chats pausados, ignoradas hoy con acceso directo a responderlos, permisos: ajustes restringidos, notificaciones, batería, alertas de asesor — visibles también en escritorio con nota —; reglas más usadas) · Reglas · Logs (cada registro indica quién respondió —bot, ejecutivo o nadie— y los mensajes recibidos permiten «Crear respuesta desde este mensaje», que abre el editor de reglas con el texto cargado) · Ajustes (horarios, pausa, filtros, permisos de Android, cuenta EMC con suscripción de avisos, respaldo local y privacidad, simulador). En escritorio el ChatBot supervisa; responder WhatsApp ocurre en el teléfono.

## 4. Formulario de venta
| Campo | Regla |
|---|---|
| Stands y paquete | Obligatorio; por stand (Básico u Oro) o paquete Oro, Platino o Diamante |
| Empresa existente o nueva | razón social*, correo*, WhatsApp o teléfono*, rubro*, país* |
| Contacto y cargo | Opcional |
| Descuento | Solo porcentajes permitidos |
| Forma de pago | Contado o Cuotas* |
| Montos | En 2 cuotas se pactan en el formulario el monto de la primera cuota (mínimo 50 % del total) y la fecha comprometida de la segunda cuota o saldo (nunca posterior a la fecha tope, 15 días antes de la feria o la configurada). Al registrar cada pago, el monto viene prellenado con lo pactado |
| Documento de negociación | Desde la ficha de la operación se genera el PDF con los detalles de la negociación (stands, totales, cuotas y fechas) y se comparte por WhatsApp o correo |
| Total | Calculado; editable solo por Admin con motivo |
| Comprobante | Obligatorio al registrar cada pago |
| N.º de transacción o recibo | Obligatorio, sin repetidos |
| Contrato | Opcional |
| Ejecutivo que cerró | Automático en app; selector en panel |
| Botones | Registrar pago · Cancelar venta |
