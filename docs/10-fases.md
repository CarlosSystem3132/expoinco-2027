# 10 · Fases

Sin fechas. Orden obligatorio: **preparación → backend → frontend web → app del ejecutivo**. Cada fase se prueba y aprueba antes de seguir. No inicia el frontend sin el backend completo y probado, ni la app sin el frontend aprobado.

## Preparación
| Fase | Entrega | Criterios de aceptación |
|---|---|---|
| P0 | Repositorio, insumos, revisión de la web, plantillas y `wa_replyflow`; prueba de Render, Neon, R2, relay de correo y programador externo | Informe de hallazgos; correo, PDF, archivos y tarea programada verificados |

## Backend
| Fase | Entrega | Criterios de aceptación | RF |
|---|---|---|---|
| B1 Núcleo | Base de datos, acceso y roles, usuarios, stands, paquetes, estados, retención, auditoría, configuración | Reservas simultáneas: gana una; todas las transiciones de 07 probadas | 05, 08, 11, 13, 14, 18, 42, 51 |
| B2 Cartera y ventas | Empresas, duplicados, asignación, importación, operaciones, cuentas y QR, pagos y excepciones | Sin duplicados; congelamiento, anulación, conciliación, cambio, cancelación parcial y baja probados | 02, 04, 19, 20, 29, 34, 36, 44-50 |
| B3 Documentos y correo | Plantillas, PDF, enlaces, envío manual por buzón de EMC, exclusiones | PDF de una hoja; éxito y fallo registrados; crear o importar empresas no envía correos | 06, 07, 21, 22, 30, 35, 56, 57, 59 |
| B4 Servicios para web y app | Rutas públicas, chat de preguntas, sincronización, reglas y estrategia, conversaciones, notificaciones, acciones del ejecutivo, servicios del ChatBot | Flujos 05 §1 a §4 probados contra la API, sin interfaz | 09, 10, 15, 16, 17, 27, 33, 52-55, 58, 60 |
| B5 Automatización, reportes y agente del Admin | Tareas programadas, indicadores, reportes, respaldos, enrutador y agente del Admin | Tareas repetibles sin duplicar; restauración probada; sin cupo de IA sigue con reglas; no salen datos personales | 01, 12, 23, 28, 31, 37-41, 43 |

**Cierre del backend:** pruebas de todas las reglas de 07 superadas y contrato de la API (OpenAPI) aprobado.

## Frontend web
| Fase | Entrega | Criterios de aceptación | RF |
|---|---|---|---|
| W1 Panel base | Acceso, configuración, inventario, paquetes, ejecutivos, cuentas y QR | El Admin carga los 52 stands y crea ejecutivos | 03, 05, 08, 11, 34 |
| W2 Panel de operación | Empresas, reservas y ventas, pagos, excepciones, plantillas y envíos | Venta en cuotas y al contado con cuenta y QR; anulación y conciliación desde el panel | 02, 04, 06, 07, 45-49 |
| W3 Panel de control | Inicio, chat y FAQ, reportes, auditoría, promociones, comunicados y agente del Admin | Indicadores coinciden con los datos; nada se aplica sin aprobación | 01, 09, 10, 12, 38, 39, 40 |
| W4 Sitio público | Conexión de la web existente: plano, reserva, WhatsApp, chat, constancia | Reserva por stand y por paquete visible en el panel; la retención se libera al cancelar o vencer | 13-17, 51 |

## App del ejecutivo
| Fase | Entrega | Criterios de aceptación | RF |
|---|---|---|---|
| A1 Base (Android) | Sobre `wa_replyflow`: acceso, permiso de internet, datos locales, sincronización; retiro de reglas de ejemplo | Inicia sesión y muestra solo su cartera | 18, 33 |
| A2 Ventas | Cartera, plano, negociación, venta, pagos, documentos, reportes | Venta completa desde el teléfono; sin internet no registra ventas | 19-23, 35, 36 |
| A3 ChatBot | Reglas, guiones, código de constancia, enlaces, aviso de archivo, derivación | Flujos 05 §1 y §4 completos en un teléfono real | 24, 25, 52-55 |
| A4 Agente de IA | Enrutador, estrategias, acciones preparadas, nutrición, alertas | Una acción no se ejecuta dos veces; ningún correo sale sin el ejecutivo; sin cupo usa reglas; no filtra datos | 26, 27, 31, 32, 37, 41, 43, 58, 60 |
| A5 Escritorio Windows | Menús en escritorio y supervisión del ChatBot | Lo aprobado en escritorio aparece en el móvil | 24, 32, 33 |
| A6 Cierre | Prueba integral de web, panel y app | Recorrido completo de reserva a venta aprobado | Todos |

**Consideración del orden:** hasta completar A2, el Admin registra las ventas desde el panel y atiende las reservas asignadas a ejecutivos.
