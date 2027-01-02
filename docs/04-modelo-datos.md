# 04 · Modelo de datos (PostgreSQL)

Todas las tablas: `id` UUID, `creado_en`, `actualizado_en`. Las operativas llevan `evento_id`.

| Tabla | Campos |
|---|---|
| evento | nombre, fecha_inicio, fecha_fin, lugar, meta_ocupacion, activo |
| configuracion | clave, valor JSON, versión |
| usuario | rol(admin, ejecutivo), correo único, hash, whatsapp, nombre, apellido, ci, dirección, experiencia, metas, estado(activo, bloqueado, desactivado), última_conexión |
| sesion | usuario, hash_refresh, dispositivo, expira, revocada |
| rubro | nombre, orden, activo |
| empresa | razón_social, nit, rubro, correo, whatsapp, teléfono, país, departamento, ciudad, propietario (nulo = sin asignar), origen(web, whatsapp_web, whatsapp, chat, local), estado(activa, descartada), motivo_descarte |
| contacto | empresa, nombre, cargo, correo, whatsapp, principal |
| seguimiento | empresa, tipo(invitacion, constancia, propuesta, contrato, nutricion, llamada, reunion, whatsapp), resultado, actor, fecha, oculto |
| stand | código único por evento, número, sector, ubicación, área, precio_m2, precio_fijo, mapref, paquete_defecto, estado, habilitado, versión, notas |
| paquete | nombre, descripción, precio, stands_incluidos, aplica_a, activo, orden |
| paquete_beneficio | paquete, posición_stand(1,2,3), texto, orden |
| promocion | nombre, tipo(porcentaje, monto), valor, detalle, stands, desde, hasta, activa |
| operacion | código único, empresa, ejecutivo, fase(bloqueo, negociacion, reserva, venta, expirada, cancelada), origen, vence_en (nulo en bloqueo), bloqueado_en, precio_congelado_en, extensiones, forma_pago, monto_primera_cuota y fecha_compromiso_saldo (pactados en la negociación con pago en 2 cuotas; la primera cuota nunca menor al 50 % y la fecha nunca posterior a la fecha tope del saldo), subtotal, promocion, descuento_pct, total, motivo_ajuste, motivo_cierre |
| enlace_publico | token, tipo(qr, contrato_modelo, propuesta, constancia), recurso, vence_en |
| retencion | stand, token de sesión, vence_en |
| operacion_stand | operación, stand, paquete, grupo_paquete, precio_aplicado, beneficios (copia), activo |
| pago | operación, número, monto_usd, moneda_recibida, monto_recibido, tipo_cambio, fecha, comprobante, numero_transaccion, conciliacion(pendiente, conciliado, observado), conciliado_por, registrado_por, anulado, motivo_anulacion, anulado_por, devolución |
| plantilla / plantilla_version | tipo, nombre, layout, predeterminada / número, asunto, bloques, bloqueos, estado(borrador, publicada, archivada), propietario (nulo = oficial) |
| documento | empresa, operación, plantilla_version, archivo, datos (copia), generado_por |
| archivo | nombre, mime, tamaño, ruta privada |
| envio | empresa, tipo, destinatario, documento, estado(en_cola, enviado, fallido, cancelado), intentos, error, programado |
| exclusion | tipo(correo, dominio, telefono), valor, motivo |
| faq | pregunta, respuesta, palabras_clave, activa |
| chat_web / chat_mensaje | ip_hash, empresa, intención, derivada / autor, texto |
| conversacion_wa | empresa, ejecutivo, dirección, texto, fecha, respondido_por(regla, ia, humano) |
| cuenta_pago | banco, titular, número, tipo de cuenta, moneda, imagen_qr (archivo), qr_vence (opcional), instrucciones, activa, orden |
| conocimiento | título, texto, obligatorio, activo |
| perfil_ia | ejecutivo, tipo(estrategia, regla, conocimiento, plan, tarea), contenido JSON, estado, versión |
| accion_agente | ejecutivo, tipo, código de empresa u operación, motivo, contenido JSON, estado(propuesta, aprobada, ejecutada, descartada, fallida), clave_idempotencia única, ejecutada_en, resultado |
| propuesta_admin | área, motivo, datos usados (agregados), contenido JSON, estado(propuesta, aprobada, ejecutada, descartada, fallida), clave_idempotencia única, resuelta_por, resuelta_en |
| ejecucion_agente | disparador(cron, manual), proveedor, modelo, resultado, error, duración |
| proveedor_ia_admin | proveedor, clave cifrada, modelo, prioridad, activo, enfriado_hasta |
| notificacion | usuario, tipo, título, detalle, leída, recurso |
| auditoria | actor, acción, entidad, entidad_id, antes, después, motivo |

## SQLite en la app
| Dato | Función |
|---|---|
| Cartera, operaciones, stands, paquetes, plantillas, configuración, comunicados | Copia sincronizada; manda la API |
| Reglas, conocimientos, estrategia, planes y ajustes | Propios del ejecutivo; se sincronizan con `perfil_ia`, privado para él |
| Acciones del agente | Se sincronizan con `accion_agente`, privadas del ejecutivo |
| Cola de actividades y conversaciones | Se envía al recuperar conexión |

Las claves de IA del ejecutivo van en el almacenamiento seguro de Android o Windows, se ingresan en cada dispositivo y no se sincronizan. Sin conexión se consulta lo guardado, pero no se cambian estados ni se registran ventas. Al cerrar sesión o bloquear al usuario se borra la copia de la cartera.

## Restricciones
- Índice único parcial: un stand en una sola `operacion_stand` activa y en una sola retención vigente.
- Correo y WhatsApp normalizados (minúsculas; teléfono E.164) y únicos entre empresas.
- Número de transacción o recibo único por cuenta de pago.
- Saldo calculado: total − pagos no anulados.
- Precios y beneficios se copian a la operación al iniciar la negociación; cambiar un paquete no altera ventas.
- Auditoría y documentos emitidos son inmutables. Nada comercial se borra físicamente.
