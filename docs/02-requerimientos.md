# 02 · Requerimientos

## Panel Admin
Se desarrolla en Astro, dentro del proyecto web existente. Gestiona la página (crear, editar, activar y desactivar stands, paquetes, promociones y FAQ) y el negocio (datos de EMC, precios, usuarios, plantillas, comunicados).

| RF | Requerimiento |
|---|---|
| 01 | Inicio con indicadores, embudo de seguimiento, carga por ejecutivo y alertas |
| 02 | Empresas: crear, editar, filtrar, reasignar, descartar, exportar e importar CSV |
| 03 | Plano e inventario: crear, editar, inhabilitar stands y ver historial |
| 04 | Venta directa |
| 05 | Paquetes Básico, Oro (1 stand), Platino (2) y Diamante (3) con precio y beneficios |
| 06 | Plantillas versionadas y tema de marca |
| 07 | Registro central de envíos y documentos, exclusiones y cuenta de envío |
| 08 | Ejecutivos: cuentas, bloqueo, contraseñas, metas, cartera y desempeño |
| 09 | FAQ, configuración e historial del chat web |
| 10 | Reglas y conocimiento oficiales, proveedores permitidos y límites |
| 11 | Configuración, rubros, promociones, notificaciones, contenido web y respaldos |
| 12 | Reportes y auditoría exportable |

## Sitio web
| RF | Requerimiento |
|---|---|
| 13 | Plano en vivo con Disponible, Reservado y Vendido |
| 14 | Reserva sin máximo de stands, por stand o por paquete; el bloqueo no vence |
| 15 | Botón de WhatsApp con formulario y asignación equitativa: devuelve el enlace `wa.me` del ejecutivo asignado. Sin números fijos ni API de WhatsApp. Si el navegador bloquea la apertura de WhatsApp, se ofrece el botón «Abrir WhatsApp» |
| 16 | Chat de preguntas frecuentes, sin IA |
| 17 | Contenido y promociones leídos de la API |

## App del ejecutivo
| RF | Requerimiento |
|---|---|
| 18 | Acceso con correo y contraseña entregados por el Admin |
| 19 | Inicio, cartera propia, seguimiento, importación CSV |
| 20 | Plano, negociación, venta, pagos y comprobantes |
| 21 | Generar, previsualizar, editar, descargar y enviar documentos |
| 22 | Duplicar plantillas publicadas y editar el cuerpo permitido |
| 23 | Reportes, exportación, respaldo de cartera y perfil |
| 24 | ChatBot de WhatsApp: se ejecuta en Android; en escritorio se configura y supervisa |
| 25 | Reglas, estrategias y conocimientos propios |
| 26 | Enrutador de IA con claves propias |
| 27 | Alertas y notificaciones |
| 32 | Agente de IA que detecta, prioriza, planifica, prepara y da seguimiento a la venta según la configuración del ejecutivo; en escritorio propone y aprueba, en Android además ejecuta |
| 33 | Sincronizar entre los dispositivos del ejecutivo sus reglas, conocimientos, estrategia y planes |

## Sistema
| RF | Requerimiento |
|---|---|
| 28 | Vencimientos automáticos de negociaciones (los bloqueos no vencen) |
| 29 | Asignación equitativa |
| 30 | Correos por la cuenta del Admin con registro de éxito o error |
| 31 | Nutrición por correo y recordatorio de WhatsApp, de envío manual |

## No funcionales
| RNF | Requisito |
|---|---|
| 01 | Ante reservas simultáneas gana una sola |
| 02 | Reintentos sin duplicados (`Idempotency-Key`) |
| 03 | HTTPS, hash Argon2id, sesiones revocables, permisos en la API |
| 04 | Claves de IA del ejecutivo cifradas en su dispositivo; no llegan a la API. Claves del Admin cifradas en el servidor; no llegan al navegador |
| 05 | Nombres, razón social, teléfonos, correos y NIT no se envían a la IA; se usan códigos |
| 06 | Sin internet la app no afirma disponibilidad ni registra ventas |
| 07 | Respaldo automático diario, retención 14 días y restauración probada |
| 08 | Turnstile y límite de tasa en formularios públicos |
| 09 | Consultas en menos de 2 s con 4 a 10 ejecutivos |
| 10 | Archivos subidos: PDF, JPG o PNG, máximo 5 MB, acceso privado |

## Cuentas y QR de pago
| RF | Requerimiento |
|---|---|
| 34 | El Admin registra, edita, activa y desactiva cuentas bancarias e imágenes QR |
| 35 | La app consume solo las activas, las incluye en el contrato y permite compartirlas por WhatsApp junto con el PDF |
| 36 | El ejecutivo adjunta el comprobante recibido por WhatsApp y registra el pago |

## Agentes de IA
| RF | Requerimiento |
|---|---|
| 37 | Agente del ejecutivo: catálogo cerrado de acciones y niveles Sugerir, Preparar (por defecto) y Automático |
| 38 | Agente de supervisión en el panel Admin: resumen diario, cartera, cobros, inventario, chat web, envíos y ejecutivos |
| 39 | Bandeja de propuestas en el panel: aprobar, editar o descartar, con auditoría |
| 40 | Enrutador de IA en la API para el agente del Admin, con claves propias de EMC |
| 41 | Cupo diario configurable: 20 llamadas para el agente de cada ejecutivo y 15 para el del Admin |

| RNF | Requisito |
|---|---|
| 11 | Toda acción de un agente es idempotente y queda auditada |
| 12 | Sin IA o sin cupo, las prioridades, métricas y alertas se calculan sin IA |

## Excepciones de venta y cartera
| RF | Requerimiento |
|---|---|
| 42 | El bloqueo permanece hasta que el ejecutivo (o el Admin) cambie el estado |
| 43 | El agente revisa los stands bloqueados y sugiere liberarlos o aplicar una nueva estrategia a la empresa |
| 44 | Precio y promoción se congelan al iniciar la negociación y rigen mientras esta siga activa |
| 45 | Solo el Admin anula o corrige pagos y registra devoluciones, con motivo y auditoría |
| 46 | El Admin concilia cada pago; el número de transacción o recibo no se repite |
| 47 | La baja de un ejecutivo reasigna en una sola operación su cartera, bloqueos, negociaciones y tareas |
| 48 | Cambio de stand y cancelación parcial de un paquete, con recálculo |
| 49 | El Admin fija el tipo de cambio; cada pago guarda el aplicado |
| 50 | Una empresa no se guarda si su correo o su WhatsApp ya existe |
| 51 | Retención de 10 minutos (configurable) mientras se llena el formulario web |
| 52 | El ChatBot ofrece pago (contado o 2 cuotas; cuenta o enlace al QR), enlace al modelo de contrato, solicitud de descuento o coordinación con el ejecutivo |
| 53 | El ChatBot envía el enlace de propuestas solo con plantilla oficial publicada y precios vigentes |
| 54 | El ChatBot lee o pide el código de constancia; no lee imágenes ni PDF |
| 55 | Si llega una foto o archivo, la app avisa al ejecutivo sin leerlo |
| 56 | La API genera enlaces temporales para QR, contrato modelo, propuesta y constancia |
| 57 | No hay envío automático de invitaciones |
| 58 | El agente prepara una estrategia (lista de acciones) por cada empresa nueva; el ejecutivo la aplica manualmente |
| 59 | Todo correo sale del buzón de EMC, nunca del correo del ejecutivo |
| 60 | El agente revisa el seguimiento de la cartera y deja preparada la acción de cada empresa (invitación, nutrición, propuesta, recordatorio) |
