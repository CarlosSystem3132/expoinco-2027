# 19 · Plan y acta de la prueba integral (fase A6)

Criterio de `docs/10-fases.md`: «Prueba integral de web, panel y app; recorrido completo de reserva a venta aprobado». Este documento tiene dos partes: el **acta de lo ejecutado** en el entorno de desarrollo (2027-01-01) y el **plan pendiente** que exige dispositivos del propietario.

## 1. Acta de la prueba integral ejecutada (2027-01-01)

**Entorno.** Backend FastAPI levantado en local (SQLite, `ENTORNO=prueba`, siembra automática del arranque: evento, 20 rubros, 52 stands, 4 paquetes, 6 FAQ y 6 plantillas), sitio y panel **compilados** (`frontend/dist`) servidos en `http://localhost:4321` y navegador Chromium automatizado (`agent-browser`). Todo el recorrido se hizo **por la interfaz real**, no solo por la API.

### 1.1 Recorrido completo de reserva a venta (APROBADO)

| Paso | Acción (por la interfaz) | Resultado observado | RF |
|---|---|---|---|
| 1 | Login del Admin inicial `admin@emc.bo` en `/panel` | Ingreso correcto; **exigió cambio de contraseña obligatorio** al primer inicio (`docs/11 §11.6`) | — |
| 2 | Panel → Ejecutivos → «Crear ejecutivo» (María López) | Creada con **contraseña visible una sola vez**, aviso «Entréguela en persona»; en la lista aparece «Contraseña temporal» | RF-08 |
| 3 | API con la cuenta de María | Bloqueada con `debe_cambiar_password` hasta cambiarla; tras cambiarla opera normal | RF-18 |
| 4 | Sitio público → Plano en vivo | 52 stands **Disponibles** cargados desde `/v1/public/stands` | RF-13 |
| 5 | Selección de S01 y S02 en el plano → «Continuar reserva» | **Retención de 10 minutos** activa con contador («9:57 restantes») | RF-51 |
| 6 | Formulario de reserva (empresa, contacto, correo, rubro, país, WhatsApp) → «Confirmar reserva» | **RESERVA CONFIRMADA: código OP-000001**, stands S01 y S02, total 1764.00 USD (2 × 882, paquete Básico), ejecutiva asignado «María», confirmación por correo anunciada | RF-14, RF-15 |
| 7 | Enlace «Abrir WhatsApp» del resultado | `https://wa.me/59171234567?text=Hola, realicé mi reserva de los stands S01, S02, código OP-000001…` — **número de la ejecutiva asignada y texto exacto de `docs/05 §1.8`** | RF-15 |
| 8 | Panel → Empresas | «Inmobiliaria Integral del Alto» creada, asignada a María, **con seguimiento** | RF-02 |
| 9 | Panel → Reservas y ventas | OP-000001 en fase **Bloqueado**, 1764.00 USD | RF-42 |
| 10 | «Iniciar negociación» | Pasa a **En negociación** con vencimiento a 3 días | RF-28, RF-44 |
| 11 | «Registrar pago» (contado, 1764.00 USD, TRX-A6-0002, comprobante PNG adjunto) | `POST /pagos 201` → operación **Vendido** | RF-36, docs/07 |
| 12 | Panel → Pagos → «Conciliar» | Pago **conciliado** («0 por conciliar»); el número de transacción quedó registrado | RF-46 |
| 13 | Sitio público → Plano en vivo | **«Stand 1, Vendido»** en el nodo del plano; contadores en vivo: Disponibles 50 · Reservados 0 · Vendidos 2 | RF-13, docs/07 |
| 14 | Panel → Auditoría | Cadena completa e inmutable: `confirmar_reserva (origen web)` → `registrar_pago` → `transicion_pago_completo (Pago 1 por 1764.00 USD)` → `conciliar_pago` | RF-12, RNF-11 |
| 15 | API con la cuenta de María | Notificación **«Nueva reserva web»** recibida; la empresa está en su cartera con `origen: web` | RF-19, docs/05 §1.6 |
| 16 | Panel → Inicio | Indicadores reales: ventas 1764.00 USD, anticipos cobrados 1764.00 USD, carga por ejecutivo (María: 2 empresas, 1 venta) | RF-01 |

### 1.2 Pruebas complementarias ejecutadas

| Prueba | Resultado | RF |
|---|---|---|
| Reserva web con WhatsApp ya registrado (+59172000001) | **Se vinculó a la empresa existente sin crear otra** (`empresa_creada: false`, texto de WhatsApp con la razón social original), exactamente la regla de `docs/07` | RF-14, RF-50 |
| Chat web de FAQ («cuánto cuesta un stand») | Respondió desde la FAQ oficial (98 USD/m² = 882 USD, paquete Básico incluido), intención «precios» | RF-16 |
| Publicación de plantillas desde el panel | Las 6 plantillas sembradas en borrador se publicaron desde la UI («Versión v1 publicada») | RF-06 |
| Reserva posterior con plantilla de constancia publicada | La respuesta incluyó `constancia.url` temporal (72 h) y el enlace **entregó el PDF real** generado por WeasyPrint (54 KB, `%PDF-1.7`) | RF-14, RF-56, docs/05 §1.7 |

### 1.3 Defectos hallados y corregidos en el acto

| # | Defecto | Corrección |
|---|---|---|
| 1 | El sitio público mostraba los precios como «$us 1.800» en lugar de «USD 1.800» (Hero, plano del panel y formato de moneda) | Corregido a «USD» en `Hero.astro`, `MapaPlano.tsx` y `lib/api.ts`; verificado en el sitio recompilado |
| 2 | El contador del plano público agrupaba los stands Vendidos dentro de «Reservados», contra `docs/07` («Web: Disponible; Reservado (los tres intermedios); Vendido») | Nuevo filtro y contador «Vendidos (N)» separado en `InteractivePlano.tsx`; verificado en vivo: «Disponibles (50) · Reservados (0) · Vendidos (2)» |
| 3 | **Backend**: `GET /v1/public/enlaces/{token}` solo devolvía metadatos JSON; la constancia, el QR y el modelo de contrato **nunca se descargaban** (`docs/05 §1.7` «Descargar constancia», RF-52, RF-56) | `documents/router.py` entrega ahora el PDF (`inline`, `application/pdf`) cuando el enlace apunta a `documento:<id>`; verificado descargando la constancia real; suite completa del backend: **239 pruebas pasan**, ruff y mypy limpios |

### 1.4 Observaciones registradas (sin cambio de código)

- **Cookie de renovación y nombre de host**: con el sitio servido en `127.0.0.1:4321` y la API en `localhost:8000`, Chrome rechaza la cookie `SameSite=lax` por ser sitios distintos. Sirviendo ambos como `localhost` funciona. En producción no ocurre porque `dominio`, `panel.dominio` y `api.dominio` comparten dominio raíz (`docs/06`), pero conviene recordarlo en `docs/16 §15.4`.
- El arranque siembra las plantillas en **borrador** (`docs/14 §4`): hasta que el Admin no las publica, la reserva web no genera constancia. Es el comportamiento documentado de la puesta en marcha (`docs/05 §6`); la guía `docs/17` ya lo indica.
- Los clics del primer intento sobre el panel no persistían porque la automatización usaba referencias obsoletas; repetidos con referencias frescas, todos los botones respondieron correctamente. No es un defecto del producto.

## 2. Plan pendiente con dispositivos del propietario

Todo lo de esta lista exige hardware que el entorno de desarrollo no tiene (Windows y un teléfono Android). Marcar cada casilla solo con el resultado observado.

### 2.1 Escritorio Windows (A5)

1. [ ] En una máquina Windows: `flutter build windows` sin errores.
2. [ ] Abrir la app: título «EXPOINCO Ejecutivo», menú lateral con los 8 menús.
3. [ ] Iniciar sesión con la ejecutiva creada en la prueba; sincronizar y ver la cartera.
4. [ ] ChatBot → Reglas: crear una regla; Simulador: «hola» responde con la regla.
5. [ ] Agentes IA: «Priorizar cartera» deja acciones propuestas; **no aparece el botón «Aplicar»** (solo aprobar y la nota de que ejecuta el teléfono).
6. [ ] Mi perfil: editar metas personales y guardar; cambiar contraseña.

### 2.2 Teléfono Android (A1–A4)

7. [ ] `flutter build apk`, instalar en el teléfono; conceder acceso a notificaciones y exención de batería.
8. [ ] Login con la ejecutiva; verificar cartera sincronizada y plano en vivo.
9. [ ] ChatBot real: desde otro WhatsApp escribir «hola» → responde el menú.
10. [ ] Flujo §1.9: escribir un código `OP-…` real → ofrece opciones → «1» → «2 cuotas» → llegan cuentas y enlaces (requiere cuenta de pago activa y backend accesible desde el teléfono).
11. [ ] Enviar una foto al ChatBot → el ejecutivo recibe el aviso **sin que el bot lea el archivo**.
12. [ ] Escribir «quiero un descuento» → el chat se pausa y llega la notificación de derivación.
13. [ ] Agente: aprobar una acción en el escritorio, sincronizar el teléfono y verificar que **la acción aprobada se ejecuta sola** (o llega el aviso de recordatorio pendiente).
14. [ ] Simulador del teléfono y «Conocimiento oficial» muestran el contexto sincronizado.

### 2.3 Recorrido integral con los tres frentes (criterio de A6)

15. [ ] Reserva desde la web del dominio real → aparece en el panel y en la app del ejecutivo con notificación.
16. [ ] El ChatBot del teléfono responde al mensaje de WhatsApp que genera el botón «Abrir WhatsApp».
17. [ ] Venta registrada desde la app → el plano público muestra el stand Vendido.
18. [ ] Restaurar un respaldo en el panel y verificar que los datos vuelven (RNF-07).

### 2.4 Producción (solo al abrir la venta)

19. [ ] Lista de 15 puntos de `docs/18 §15` (buzón, relay, Render, Neon, R2, DNS con SPF/DKIM/DMARC, Turnstile).

Cuando las casillas 1–18 estén marcadas, el criterio de A6 queda cumplido y la plataforma está lista para operar.
