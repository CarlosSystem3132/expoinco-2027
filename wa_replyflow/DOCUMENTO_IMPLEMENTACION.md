# EXPOINCO Ejecutivo — Documento de Implementación

**App del ejecutivo comercial de EXPOINCO 2027** (Expo Inmobiliaria y Construcción, El Alto, 21 al 23 de abril de 2027). Funciona en **teléfonos Android** y también en **escritorio Windows**. Construida con **Flutter + Kotlin + SQLite (modo WAL)**. Tiene dos vidas en una sola app:

1. **Asistente comercial EXPOINCO** — cartera de empresas, plano de stands, ventas y negociaciones, documentos, reportes y agente de IA, con sesión iniciada contra la API oficial de EMC y **modo sin conexión real** sobre una caché local.
2. **ChatBot local de WhatsApp** — responde automáticamente los mensajes de **WhatsApp** y **WhatsApp Business** con reglas propias (sin IA, sin servidores), herencia del proyecto ReplyFlow que dio origen a esta app.

> **Historial de este documento.** La versión 1 describía el ReplyFlow original: un bot «100 % local, sin permiso INTERNET». La app creció hasta convertirse en la herramienta de trabajo del ejecutivo de EXPOINCO; esta versión 2 (02/01/2027) describe la app tal como es hoy, tras las correcciones del propietario registradas en `docs/15-registro-procesos.md` (entradas 36 a 39).

---

## 1. Arquitectura Técnica

La app separa responsabilidades en tres capas sobre **una única base SQLite local en modo WAL (`replyflow.db`, esquema v5)**:

```text
Notificación Android (WhatsApp / WA Business)
   └─► ReplyFlowNotificationListener (Kotlin, en segundo plano)
          ├─► NotificationParser (MessagingStyle + EXTRA_MESSAGES + RemoteInput)
          ├─► RuleEngine / ChatbotFlowEngine (reglas, estados, horarios, anti-bucle)
          ├─► ChatbotApiHttp (consulta a la API de EMC cuando hay sesión y red)
          ├─► ReplyFlowDatabase (SQLite WAL: replyflow.db)
          ├─► Delay humano aleatorio + multi-burbuja → RemoteInput.addResultsToIntent()
          └─► HandoffNotifier (alerta local con botón «Reanudar bot»)

Flutter UI (Material 3 · marca EXPOINCO)
   ├─► Servicios
   │     ├─► ApiClient        → API oficial /v1 (login, empresas, plano, ventas,
   │     │                      pagos, documentos, reportes, conocimiento, chatbot)
   │     ├─► SyncService      → sesión, sincronización y MODO SIN CONEXIÓN
   │     ├─► DatabaseService  → sqflite WAL: reglas del bot + caché local sync_*
   │     ├─► ChatbotService   → conocimiento oficial, mis conocimientos, estrategia
   │     ├─► AgenteService / IaRouter → agente IA del ejecutivo (claves cifradas)
   │     └─► NativeBridge     → MethodChannel: permisos, simulador, selector de
   │                            archivos nativo, cifrado de secretos
   └─► Tema y widgets de marca (aviso de sin conexión, liberación segura de
       controladores de diálogo)

API oficial de EMC (FastAPI)  ← única fuente de verdad del negocio
   └─► PostgreSQL · documentos PDF · enlaces temporales · correo oficial
```

### Base de datos local (SQLite v5)

- **Tablas del ChatBot** (herencia ReplyFlow): `rules`, `contact_filters`, `schedules`, `chat_sessions`, `reply_logs`, `settings`, `conversaciones_pendientes`, `chatbot_acciones_pendientes`.
- **Tablas de la app EXPOINCO:** `auth_session` (sesión), `sync_empresas`, `sync_operaciones`, `sync_notificaciones`, `sync_plano`, `sync_paquetes`, `sync_cuentas`, `sync_conocimiento`, `sync_chatbot_contexto` (caché para modo sin conexión), `mis_conocimientos`, `ia_proveedores` (sin claves: las claves van cifradas aparte).

### Seguridad local

- Las claves de IA del ejecutivo se cifran con **AES/GCM** en **Android Keystore** (`AlmacenSeguro.kt`): nunca se escriben en SQLite ni viajan a la API.
- La sesión (token) se guarda cifrada en el dispositivo (`almacen_seguro.dart`).
- La concurrencia Kotlin ↔ Dart está garantizada con `journal_mode=WAL`, `busy_timeout=5000` y `foreign_keys=ON`.

---

## 2. Estructura del Proyecto

```text
wa_replyflow/
├── android/app/
│   ├── build.gradle.kts                # compileSdk 36, targetSdk 35 (Android 15), minSdk 26
│   └── src/main/
│       ├── AndroidManifest.xml        # INTERNET activo (API de EMC) + NotificationListener
│       └── kotlin/com/replyflow/wa_replyflow/
│           ├── RuleEngine.kt · TextNormalizer.kt · Models.kt      # motor del bot
│           ├── NotificationParser.kt · ReplyFlowNotificationListener.kt
│           ├── ReplyFlowDatabase.kt · HandoffNotifier.kt · BootReceiver.kt
│           ├── QuickActionReceiver.kt · MainActivity.kt
│           ├── ChatbotFlowEngine.kt · ChatbotApiHttp.kt           # ChatBot EXPOINCO (A3)
│           ├── ChatbotApiContract.kt · ChatbotContexto.kt · ChatbotDatosLocales.kt
│           ├── AlmacenSeguro.kt       # AES/GCM con Android Keystore (claves de IA)
│           └── SelectorArchivos.kt    # selector nativo de comprobantes PDF/JPG/PNG
├── lib/
│   ├── main.dart                      # login, 5 pestañas, banner global de sin conexión
│   ├── models/                        # bot_models · sales_models · sync_models ·
│   │                                  # chatbot_models · agente_models
│   ├── services/
│   │   ├── api_client.dart            # todos los endpoints /v1
│   │   ├── sync_service.dart          # sesión + sincronización + respaldo local
│   │   ├── database_service.dart      # SQLite v5 (bot + caché sync_*)
│   │   ├── chatbot_service.dart       # conocimiento y estrategia del ChatBot
│   │   ├── agente_service.dart · ia_router.dart   # agente IA (A4)
│   │   ├── native_bridge.dart · almacen_seguro.dart
│   │   └── local_matcher.dart · rule_engine_dart.dart
│   ├── screens/
│   │   ├── login_screen.dart          # inicio de sesión contra la API
│   │   ├── portfolio_screen.dart      # Empresas (cartera, nueva empresa con KYC)
│   │   ├── company_detail_screen.dart # ficha de empresa (documentos, estrategia)
│   │   ├── floor_plan_screen.dart     # plano y selección de stands
│   │   ├── sales_screen.dart          # ventas + formulario de negociación 2 cuotas
│   │   ├── operacion_detalle_screen.dart  # ficha completa de la operación
│   │   ├── reports_screen.dart · notificaciones_screen.dart · perfil_screen.dart
│   │   ├── agente_screen.dart         # agente IA del ejecutivo
│   │   ├── dashboard_screen.dart · rules_screen.dart · rule_editor_screen.dart
│   │   ├── simulator_screen.dart · logs_screen.dart · settings_screen.dart
│   │   ├── conocimiento_oficial_screen.dart · mis_conocimientos_screen.dart
│   ├── theme/marca_expoinco.dart      # identidad visual EXPOINCO (A5)
│   └── widgets/
│       ├── aviso_sin_conexion.dart    # avisos de modo sin conexión (RNF-06)
│       └── liberar_controladores.dart # cierre seguro de diálogos
├── test/                              # 63 pruebas Dart, incluida la anti-desbordes
└── DOCUMENTO_IMPLEMENTACION.md        # este documento
```

---

## 3. Pantallas y flujos principales

Barra inferior: **Empresas · Plano · Ventas · Reportes · ChatBot**. Además: Inicio (alertas y «Hoy»), Agente IA, Notificaciones, Conocimiento oficial, Mis conocimientos y Perfil, accesibles desde el menú.

- **Empresas (cartera).** Solo las propias. Nueva empresa con datos de KYC (foto del carné por ambos lados, UI y captura disponibles). La ficha muestra documentos generados, estrategia del agente y seguimiento; **sin conexión se sirve desde la caché local** con aviso visible.
- **Plano.** Los cinco estados; se seleccionan stands Disponibles (sin máximo) y desde ahí se **inicia la negociación**.
- **Ventas.** Lista de operaciones propias con su etapa, totales y saldo.
- **Ficha de la operación** (`operacion_detalle_screen.dart`) — el centro del flujo comercial:
  - resumen con etapa, vencimiento, forma de pago, **primera cuota pactada**, **fecha de la segunda cuota** (en rojo si venció), fecha tope del saldo, pagado y saldo;
  - **Registrar pago con comprobante** (obligatorio): monto prellenado con lo pactado, moneda, forma de pago, n.º de transacción no repetido y adjunto PDF/JPG/PNG ≤ 5 MB con selector nativo (`SelectorArchivos.kt`) que se sube a `POST /v1/archivos`;
  - **Generar documento con detalles de la negociación** (stands, totales, cuotas y fechas, con membrete);
  - **Generar documento de contrato** desde la plantilla publicada;
  - **Compartir** cada documento por **WhatsApp** (enlace temporal, RF-56) o **enviarlo por el correo oficial de EMC**;
  - **Extender** la negociación 3 días y **cancelarla** con motivo.
- **ChatBot.** Panel (respuestas, reglas activas, chats pausados, ignorados hoy, permisos de Android, reglas más usadas) · Reglas · Logs (con **«quién respondió»** y **«Crear respuesta desde un mensaje recibido»**) · Ajustes (horarios, pausa, filtros, permisos, cuenta EMC, respaldo, simulador) · Conocimiento oficial y Mis conocimientos (sincronizados con la API).
- **Agente IA.** Bandeja de acciones, estrategia por empresa, nivel de autonomía (Sugerir / Preparar / Automático) y proveedores de IA con claves cifradas.

### Escritorio Windows

En Windows están **todos los menús** y el ChatBot es visible en **modo supervisión**: reglas, registros, ajustes y simulador funcionan, pero **responder WhatsApp ocurre solo en el teléfono**. Los **pagos con comprobante también se registran solo desde la app Android** (RF-32); en escritorio el resto de acciones de la operación están disponibles.

---

## 4. El flujo de negociación en 2 cuotas (paso a paso)

Así quedó implementado, a petición del propietario (docs/15, entrada 38):

1. **Desde el plano** se eligen uno o varios stands Disponibles → «Iniciar negociación».
2. **Formulario de negociación:** empresa, paquete, **forma de pago Contado o 2 cuotas**, contacto y cargo (opcionales) y **descuento permitido** — el formulario muestra el **«Máximo permitido por el Admin: X %»** y el backend valida y congela el precio final (docs/07).
3. **Con 2 cuotas** aparecen dos campos obligatorios:
   - **Monto de la primera cuota** — nunca menor al **50 %** del total estimado (validado en la app y en la API).
   - **Fecha de la segunda cuota o saldo** — con calendario; no puede ser pasada ni superar la **fecha tope del saldo** (15 días antes de la feria o la que fije el Admin).
4. Al confirmar se abre la **ficha de la negociación**, donde el ejecutivo puede:
   - **generar el documento con los detalles de la negociación** (empresa, contacto, stands, paquete, subtotal, descuento, total, primera cuota, fecha de la segunda cuota, pagado, saldo, fecha tope y validez) y **compartirlo por WhatsApp o correo**;
   - **registrar el pago de la primera cuota adjuntando el comprobante** — el monto viene prellenado con el pactado; al registrarlo la operación pasa a **Reservado**;
   - generar el **contrato** desde la plantilla publicada, extender o cancelar.
5. Cuando la empresa paga el saldo, se registra igual (el saldo debe cubrir exactamente lo pendiente) y la operación pasa a **Vendido**.

Reglas del backend que lo respaldan: `cuota_insuficiente` (< 50 %), `cuota_mayor_que_total`, `fecha_compromiso_pasada`, `fecha_compromiso_fuera_de_tope`, `cuotas_sin_forma_de_pago`, transacción repetida rechazada (RF-46) y comprobante validado contra los archivos subidos.

---

## 5. Modo sin conexión real (RNF-06, docs/04)

La app **no se bloquea sin internet**, pero tampoco inventa operaciones:

- **Global:** banner «Sin conexión: mostrando datos guardados el …» en todas las pantallas.
- **Se lee de la caché local** (tablas `sync_*`): cartera y ficha de empresas, operaciones, plano, paquetes, cuentas de pago, notificaciones y conocimiento oficial, con aviso de «datos guardados».
- **Se captura en local:** nuevas empresas con su KYC y conocimientos propios quedan pendientes de enviar y se sincronizan solos al volver la conexión.
- **Exige internet y se avisa con claridad** (no falla en silencio): iniciar ventas, registrar pagos, generar/compartir documentos, extender o cancelar.
- El ChatBot de WhatsApp **sigue respondiendo sin internet** con sus reglas locales; el contexto de la API se usa cuando hay sesión y red.

---

## 6. Requisitos, compilación e instalación

- **Flutter 3.50+** (Dart 3.14+) · **Android SDK 35/36** · **JDK 17 o 21**
- Teléfono con **Android 8.0 (API 26) o superior**; recomendado **Android 15**
- Para las funciones EXPOINCO: **cuenta de ejecutivo** dada de alta por el Admin y **conexión a internet**

```bash
cd wa_replyflow
flutter pub get

# 1. Análisis estático y 63 pruebas Dart (incluye la prueba anti-desbordes a 320 dp)
flutter analyze
flutter test

# 2. Pruebas unitarias Kotlin (motor RuleEngine y ChatbotFlowEngine)
./android/gradlew -p android testDebugUnitTest

# 3. Compilar APK Release (CON permiso INTERNET para la API de EMC)
flutter build apk --release
```

APK resultante: `build/app/outputs/flutter-apk/app-release.apk`. Versión actual: **1.0.0+1**.

> **Firma propia (recomendada para conservar datos al actualizar):**
> ```bash
> keytool -genkey -v -keystore ~/expoinco-release.jks -keyalg RSA -keysize 2048 \
>   -validity 10000 -alias expoinco
> ```
> y configura `signingConfigs.create("release")` en `android/app/build.gradle.kts`.

```bash
adb install -r build/app/outputs/flutter-apk/app-release.apk
```

---

## 7. Configuración obligatoria en Android 15 (Checklist)

Al instalar el APK fuera de Google Play, Android 13–15 restringe el acceso a notificaciones. Orden exacto (desde **ChatBot → Panel → Permisos**, también visible en **Ajustes**):

1. **Permitir ajustes restringidos** — *Info app → ⋮ → Permitir ajustes restringidos* (confirmar con huella/PIN).
2. **Acceso a notificaciones** — activar el servicio del bot para WhatsApp / WA Business.
3. **Batería sin restricciones** — exentar la app; en Xiaomi/HyperOS, Samsung, Oppo/Realme u Honor activar además *Inicio automático* y bloquear la app en Recientes.
4. **Alertas de asesor humano** (opcional) — para las derivaciones con botón «Reanudar bot».
5. **WhatsApp con notificaciones visibles** — sin silenciar y mostrando el contenido del mensaje (necesario para leer y responder).

En **escritorio Windows** estos pasos no aplican: el ChatBot solo supervisa.

---

## 8. El ChatBot: reglas, conocimiento y anti-bucle

- **Reglas locales** con 7 modos de coincidencia (exacta, contiene todas/alguna, empieza por, regex con captura `$1…$n`, **fuzzy** con fonética española y faltas de ortografía, fallback), menús con estado y TTL, multi-variante (`---`), multi-burbuja (`<<<SPLIT>>>`), variables dinámicas (`{first_name}`, `{time}`, …), horarios laborales y filtros de contactos/grupos (lista negra o blanca).
- **Anti-bucle completo:** deduplicación LRU + DB, cooldown global y por regla, máximo por hora, nombres propios a ignorar, delay humano 1200–2800 ms y derivación a asor humano con pausa temporal.
- **Conocimiento EXPOINCO (A3):** el ChatBot combina sus reglas con el **conocimiento oficial** publicado por el Admin y los **mis conocimientos** del ejecutivo, sincronizados desde la API; el motor de flujos (`ChatbotFlowEngine.kt`) y el contexto/cache viven en Kotlin para responder en segundo plano.
- **De mensaje real a regla:** en **Logs**, cada mensaje ignorado o sin coincidencia muestra quién respondió (bot, ejecutivo o nadie) y ofrece **«Crear respuesta desde este mensaje»**, que abre el editor de reglas con el texto ya cargado.
- **Simulador** conectado al motor real (Kotlin en Android, Dart en escritorio).

---

## 9. Limitaciones conocidas

1. **Chat abierto en pantalla:** si el chat está en primer plano, WhatsApp no emite notificación y el bot no responde ese mensaje.
2. **Solo texto plano:** notas de voz, fotos, stickers, documentos y llamadas se ignoran.
3. **Responder WhatsApp y registrar pagos con comprobante: solo en el teléfono Android.** En escritorio se supervisa y se hacen el resto de acciones (RF-32).
4. **Sin internet:** el ChatBot local sigue respondiendo con sus reglas, pero vender, cobrar y generar documentos requiere conexión, y la app lo avisa (RNF-06).
5. **Solo Android** para las funciones de WhatsApp (sandbox de Apple). El resto de la app compila también para escritorio.
6. **Revisión tras actualizaciones de WhatsApp:** si cambia `MessagingStyle`/`RemoteInput`, revisar `NotificationParser.kt`.

---

## 10. Solución de problemas rápida

| Síntoma | Causa probable / Solución |
|---|---|
| No puedo activar el acceso a notificaciones | Falta **Permitir ajustes restringidos** en *Info app → ⋮* (paso 1 del checklist). |
| El bot responde bien en el simulador pero no en WhatsApp real | Verifica: chat no abierto en pantalla, no silenciado, bot activo, app (WA/WA Business) marcada en el Panel y revisa **Logs** (motivos `ignored_filter`, `ignored_cooldown`…). |
| «Sin conexión» aunque hay internet | El banner indica la **fecha del último dato guardado**; desliza para sincronizar. Si persiste, revisa la sesión en **Ajustes → Cuenta y sincronización EMC**. |
| Al guardar una empresa aparecía un error de pantalla (`_dependents.isEmpty`) | **Corregido** (docs/15, entrada 37): los controladores de los diálogos se liberan al terminar la animación de cierre (`liberar_controladores.dart`). |
| Textos cortados o desbordes en pantallas angostas | **Corregido** (entradas 37 y 39): filas envueltas en `Wrap`/`Expanded`/`FittedBox` y **prueba automática** que dibuja las pantallas a 320 dp con texto grande y falla si algo desborda. |
| El selector de comprobante no adjunta nada | Debe ser PDF, JPG o PNG de **máximo 5 MB**; en escritorio el registro de pagos está reservado al teléfono (RF-32). |
| El documento no se genera | Debe existir **plantilla publicada** (contrato) y hay conexión; el de **detalles de negociación** no necesita plantilla. Si el PDF no cupiera en una hoja, la API lo rechaza en vez de recortarlo. |
| Responde dos veces al mismo mensaje | Sube la ventana de deduplicación (60 s) en Ajustes. |

---

## 11. Privacidad y seguridad

- El APK **sí declara `INTERNET`** (a diferencia del ReplyFlow original): lo usa **exclusivamente** para la API oficial de EMC con la sesión del ejecutivo. El tráfico va cifrado (HTTPS) y los documentos se comparten mediante **enlaces temporales** con vencimiento (RF-56).
- Reglas, contactos y historial del ChatBot **viven solo en el teléfono**; la API solo recibe lo que el flujo comercial requiere (empresas, operaciones, conocimiento, logs del bot cuando hay sesión).
- Las claves de IA se cifran con **Android Keystore (AES/GCM)** y **nunca** se escriben en SQLite ni se sincronizan.
- Nada de credenciales en el código: la sesión se guarda cifrada por dispositivo y el ejecutivo la cierra desde **Ajustes**.

---

## 12. Verificación y pruebas (estado actual)

| Comprobación | Resultado |
|---|---|
| `flutter analyze` | 0 incidencias |
| `flutter test` | **63/63**, incluida la prueba anti-desbordes (320 dp, texto 1,3×) |
| Compilación Kotlin (listener, motor, selector de archivos) | 0 errores |
| Backend (`ruff`, `mypy`, suite completa) | 0 fallos |
| Reglas de negocio del flujo 2 cuotas | 5 pruebas específicas (`test_25_negociacion_cuotas.py`) |

La bitácora completa de cada entrega, con fechas y detalles, está en `docs/15-registro-procesos.md` (entradas 36 a 39 para las correcciones más recientes).

---

## 13. Ideas de mejora futura (opcionales)

- Submenús de 3+ niveles con editor visual de estados en el ChatBot.
- Tile de Ajustes Rápidos para pausar/reanudar el bot desde la cortina de Android.
- Firma del contrato en pantalla y envío directo desde la ficha de la operación.
- Modo kiosco para el escritorio de atención al público en la feria.
