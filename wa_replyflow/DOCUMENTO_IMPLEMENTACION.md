# ReplyFlow — Documento de Implementación (Android 15 · \$0 · 100% Local)

**ReplyFlow** es un bot de respuestas automáticas para **WhatsApp (`com.whatsapp`)** y **WhatsApp Business (`com.whatsapp.w4b`)** construido con **Flutter 3.50 + Kotlin + SQLite (modo WAL)**. No utiliza IA, no depende de servidores, no requiere la API de pago de Meta y **no declara permiso `INTERNET` en el `AndroidManifest.xml` de release**: tus mensajes y reglas jamás salen de tu teléfono.

---

## 1. Arquitectura Técnica

El error más frecuente en apps Flutter de auto-respuesta es depender de `MethodChannel` llamando a Dart cada vez que llega una notificación. Cuando Android pone la app en *Doze* o cierra el proceso de UI, Dart deja de responder o drena batería.

**ReplyFlow** resuelve esto separando responsabilidades sobre un **único archivo SQLite compartido en modo WAL (`replyflow.db`)**:

```text
Notificación Android (WhatsApp / WA Business)
   └─► ReplyFlowNotificationListener (Kotlin, en segundo plano)
          ├─► NotificationParser (MessagingStyle + EXTRA_MESSAGES + RemoteInput)
          ├─► RuleEngine (Normalización, Fuzzy, Regex, Estados, Horarios, Cooldown, Rate-Limit)
          ├─► ReplyFlowDatabase (SQLite WAL: replyflow.db)
          ├─► ScheduledExecutorService (Delay humano aleatorio + multi-burbuja)
          ├─► RemoteInput.addResultsToIntent() + PendingIntent.send()
          └─► HandoffNotifier (Alerta local con botón "Reanudar bot")

Flutter UI (Material 3, 5 pestañas)
   ├─► DatabaseService (sqflite WAL sobre el mismo replyflow.db)
   └─► NativeBridge (MethodChannel) → Permisos, Android 15 checklist, Simulador Kotlin real, Backup SAF JSON
```

### Garantías de concurrencia
Tanto `ReplyFlowDatabase.kt` como `DatabaseService` (Dart) ejecutan:
- `PRAGMA journal_mode = WAL;`
- `PRAGMA busy_timeout = 5000;`
- `PRAGMA foreign_keys = ON;`

De esta forma, Kotlin lee reglas y escribe logs/estados mientras Flutter edita reglas sin errores `SQLITE_BUSY`.

---

## 2. ¿Por qué es más completo que AutoResponder?

| Capacidad | ReplyFlow |
|---|---|
| Dual App (`WhatsApp` + `WA Business`) con control global y por regla | ✅ Incluido |
| 7 modos de coincidencia (`exact`, `contains_any`, `contains_all`, `starts_with`, `regex`, `fuzzy`, `fallback`) | ✅ Incluido |
| **Matching Fuzzy (Damerau-Levenshtein + fonética española)** sin IA (`"preiso"`, `"ubicasion"`, `"orario"`) | ✅ Incluido |
| **Regex con captura de grupos** (`$1`, `$2`... en la respuesta) | ✅ Incluido |
| **Menús con estado multi-paso y TTL** (`required_state` → `next_state` → `__CLEAR__`) | ✅ Incluido |
| Palabras globales para reiniciar/salir del menú (`menu\|inicio\|salir\|cancelar\|volver`) | ✅ Incluido |
| **Multi-variante** (`---` en línea propia para rotar respuestas) | ✅ Incluido |
| **Multi-burbuja** (`<<<SPLIT>>>` con intervalo configurable entre mensajes) | ✅ Incluido |
| **Variables dinámicas offline** (`{first_name}`, `{name}`, `{chat}`, `{time}`, `{date}`, `{day}`, `{app}`, `{message}`) | ✅ Incluido |
| **Encadenado de reglas** (`stop_processing = 0` para disparar varias reglas en prioridad) | ✅ Incluido |
| **Horarios laborales semanales** (`always`, `business_hours`, `after_hours`) | ✅ Incluido |
| **Filtros avanzados** (modo lista negra o lista blanca, exact/contains/regex, DM/grupos, prefijo en grupos) | ✅ Incluido |
| **Anti-bucle completo** (dedup en memoria LRU + DB, cooldown global, cooldown por regla, máx. respuestas/hora, nombres propios a ignorar) | ✅ Incluido |
| **Handoff humano** (pausa automática del chat + alerta local Android con botón **Reanudar bot**) | ✅ Incluido |
| **Simulador integrado** que ejecuta el **mismo motor Kotlin real** | ✅ Incluido |
| **Respaldo JSON** mediante Storage Access Framework (sin permisos de almacenamiento) | ✅ Incluido |
| Costo, anuncios, rastreadores, permiso `INTERNET` en release | **\$0 / Ninguno** |

---

## 3. Estructura del Proyecto

```text
wa_replyflow/
├── android/app/
│   ├── build.gradle.kts                     # compileSdk 36, targetSdk 35 (Android 15), minSdk 26
│   └── src/
│       ├── main/
│       │   ├── AndroidManifest.xml          # SIN INTERNET; NotificationListener + BootReceiver + queries WA
│       │   └── kotlin/com/replyflow/wa_replyflow/
│       │       ├── Models.kt                # Modelos de datos y constantes
│       │       ├── TextNormalizer.kt        # Normalización, Levenshtein/fuzzy, variables, variantes, burbujas
│       │       ├── ReplyFlowDatabase.kt     # SQLiteOpenHelper (WAL), esquema canónico y datos seed
│       │       ├── RuleEngine.kt            # Motor determinista puro (testeable con JUnit)
│       │       ├── NotificationParser.kt    # Parser MessagingStyle + WearableExtender RemoteInput
│       │       ├── HandoffNotifier.kt       # Canal de notificaciones locales para derivación a humano
│       │       ├── ReplyFlowNotificationListener.kt  # Servicio Android + executor con delay/multi-burbuja
│       │       ├── BootReceiver.kt          # Solicita rebind tras reinicio o actualización
│       │       ├── QuickActionReceiver.kt   # Acción "Reanudar bot" desde la notificación
│       │       └── MainActivity.kt          # MethodChannel (estado, permisos, simulador, SAF JSON)
│       └── test/kotlin/com/replyflow/wa_replyflow/
│           └── RuleEngineTest.kt            # Pruebas unitarias JUnit 4 del motor
├── lib/
│   ├── main.dart                            # Shell Material 3 con 5 pestañas
│   ├── models/bot_models.dart               # Modelos Dart alineados con SQLite
│   ├── services/
│   │   ├── database_service.dart            # Acceso sqflite WAL + stats + export/import JSON
│   │   ├── native_bridge.dart               # Wrapper MethodChannel
│   │   └── local_matcher.dart               # Normalizador/fuzzy Dart (pruebas y preview)
│   └── screens/
│       ├── dashboard_screen.dart            # Control maestro, dual app, checklist Android 15, chats pausados
│       ├── rules_screen.dart                # Lista, búsqueda, categorías, duplicar, eliminar
│       ├── rule_editor_screen.dart          # Editor completo con chips de variables y flujo de estados
│       ├── simulator_screen.dart            # Chat simulador conectado al motor Kotlin real
│       ├── logs_screen.dart                 # Auditoría con filtros y botón "Pausar 2h"
│       └── settings_screen.dart             # Anti-bucle, filtros, horarios, backup JSON
├── test/widget_test.dart                    # Pruebas unitarias Dart
└── DOCUMENTO_IMPLEMENTACION.md              # Esta guía
```

---

## 4. Requisitos e Instalación en tu PC

- **Flutter 3.50+** (Dart 3.14+)
- **Android SDK 35/36** y **Build-Tools 35.0.0**
- **JDK 17 o 21**
- Teléfono físico con **Android 15** (compatible desde Android 8.0 / API 26)

### Pasos para compilar

```bash
cd wa_replyflow
flutter pub get

# 1. Análisis estático y pruebas Dart
flutter analyze
flutter test

# 2. Pruebas unitarias Kotlin (motor RuleEngine)
cd android
./gradlew testDebugUnitTest
cd ..

# 3. Compilar APK Release (optimizado, sin permiso INTERNET)
flutter build apk --release
```

El APK generado quedará en:
`build/app/outputs/flutter-apk/app-release.apk`

> **Firma propia (opcional pero recomendada):**  
> Por defecto `android/app/build.gradle.kts` usa la llave `debug` en `release` para compilar directo. Si deseas conservar tus datos al actualizar con tu propia firma:
> ```bash
> keytool -genkey -v -keystore ~/replyflow-release.jks \
>   -keyalg RSA -keysize 2048 -validity 10000 -alias replyflow
> ```
> Luego configura `signingConfigs.create("release")` en `android/app/build.gradle.kts`.

### Instalar por ADB (recomendado en desarrollo)

```bash
adb install -r build/app/outputs/flutter-apk/app-release.apk
```

---

## 5. Configuración Obligatoria en Android 15 (Checklist)

Cuando instalas un APK fuera de Google Play (*sideload*), Android 13–15 bloquea inicialmente el acceso a notificaciones por seguridad. **Sigue este orden exacto:**

1. **Permitir ajustes restringidos (Android 13–15):**
   - Abre **ReplyFlow → Panel → 1. Ajustes restringidos → Info app**.
   - Toca el menú de tres puntos (`⋮`) arriba a la derecha.
   - Selecciona **Permitir ajustes restringidos** (confirma con huella/PIN).
   - *(Si no aparece esa opción aún, primero intenta activar el acceso en el paso 2 y vuelve aquí).*
2. **Activar Acceso a notificaciones:**
   - **ReplyFlow → Panel → 2. Acceso a notificaciones → Activar**.
   - Marca **ReplyFlow Bot Service** como permitido.
3. **Desactivar optimización de batería:**
   - **ReplyFlow → Panel → 3. Batería sin restricciones → Exentar**.
   - En **Xiaomi/HyperOS**, **Samsung**, **Oppo/Realme** o **Honor**: también activa *Inicio automático* / *Sin restricciones en segundo plano* y bloquea la app con el candado en la vista de Recientes.
4. **Permitir alertas locales de asesor humano (opcional):**
   - **ReplyFlow → Panel → 4. Alertas de asesor humano → Permitir**.
5. **Verificar notificaciones de WhatsApp / WA Business:**
   - Asegúrate de que WhatsApp tenga **notificaciones activas** y **no silenciadas** para los chats que deseas atender.
   - En *Ajustes → Notificaciones* de WhatsApp, evita ocultar el contenido del mensaje en notificaciones (se necesita el texto visible para `RemoteInput`).

---

## 6. Cómo configurar tus FAQs y flujos

ReplyFlow incluye **13 reglas de ejemplo** en español listas para editar desde la pestaña **Reglas**:

- **Menú con estado:** `"hola"` → envía menú y guarda `next_state = main_menu` (TTL 15 min). Luego `"1"` muestra precios, `"4"` deriva a asesor y pausa el chat 2 horas.
- **FAQs Fuzzy:** Toleran faltas de ortografía (`"preiso"`, `"orario"`, `"ubicasion"`). Ajusta el slider de umbral (`70–75%` suele ser el punto óptimo en español).
- **Regex con captura:** `pedido\s+#?(\d{3,8})` captura el número en `$1`.
- **Variantes aleatorias:** Separa dos o más respuestas con una línea que contenga solo `---`.
- **Múltiples burbujas:** Separa partes con `<<<SPLIT>>>` (se envían con un intervalo humano configurable).
- **Fuera de horario:** Se activa automáticamente fuera de las franjas definidas en **Ajustes → Horarios laborales**.
- **Fallback:** Desactivado por defecto para no molestar en chats cotidianos; actívalo solo si quieres respuesta por defecto.

### Recomendaciones anti-bucle y seguridad
- Configura **Ajustes → Mis nombres propios** con tu nombre de perfil de WhatsApp.
- Mantén **Respuestas en grupos** desactivado (o exige un prefijo como `!bot` si lo activas).
- Añade familia, amigos o grupos personales a **Contactos y grupos** en modo *Lista negra* (o usa *Lista blanca* si solo quieres atender ciertos clientes).
- Deja un **delay humano** de `1200–2800 ms` y un **límite por hora** (`25` respuestas/hora por chat).

---

## 7. Limitaciones Conocidas (Inherentes a Android / WhatsApp)

1. **Chat abierto en pantalla:** Si estás viendo un chat en primer plano, WhatsApp no emite notificación y el bot no se entera del mensaje.
2. **Solo texto plano:** Notas de voz, fotos, stickers, documentos y llamadas perdidas son ignorados automáticamente por `NotificationParser.kt`.
3. **Solo Android:** No es portable a iOS debido a las restricciones del sandbox de Apple.
4. **Móvil encendido y con internet:** Al no existir servidor externo, si el teléfono se apaga o queda sin datos, no responderá hasta volver a conectarse.
5. **Revisión tras actualizaciones de WhatsApp:** Si alguna actualización futura de WhatsApp cambia el formato de `MessagingStyle` o `RemoteInput`, revisa `NotificationParser.kt`.

---

## 8. Solución de Problemas Rápida

| Síntoma | Causa probable / Solución |
|---|---|
| No puedo activar el switch en *Acceso a notificaciones* | Falta el paso **Permitir ajustes restringidos** en *Info app → ⋮*. |
| Funciona unos minutos y luego deja de responder | El ahorro de batería del fabricante mató el servicio. Exenta batería y pulsa **Reconectar** en *Panel*. |
| En el simulador responde bien, pero en WhatsApp real no | Verifica: (1) chat no está abierto en pantalla, (2) chat no está silenciado, (3) `bot_enabled` activo, (4) app (WA o WA Business) marcada en el Panel, (5) revisa la pestaña **Logs** para ver el motivo exacto (`ignored_filter`, `ignored_cooldown`, etc.). |
| Responde dos veces al mismo mensaje | Sube la **Ventana de deduplicación** (ej. `60` s) en **Ajustes**. |
| Error de *Regex inválida* | Prueba la expresión sin barras delimitadoras `/.../`. Usa `\d`, `\s`, etc. directamente. |
| Quiero migrar mis reglas a otro teléfono | **Ajustes → Exportar JSON** e importa ese archivo en el otro dispositivo (cero servidor). |

---

## 9. Verificación de Privacidad (Release APK)

Puedes confirmar que el APK final **no incluye `INTERNET`** ejecutando:

```bash
aapt dump permissions build/app/outputs/flutter-apk/app-release.apk
```

Solo verás `POST_NOTIFICATIONS`, `RECEIVE_BOOT_COMPLETED` y `REQUEST_IGNORE_BATTERY_OPTIMIZATIONS`.

---

## 10. Ideas de Mejora Futura (Opcionales, \$0)

- **Importar/exportar CSV** para cargar cientos de preguntas/precios desde una hoja de cálculo.
- **Submenús de 3+ niveles** con editor visual de árbol de estados.
- **Tile de Ajustes Rápidos (`TileService`)** para activar/pausar el bot desde la cortina de notificaciones de Android 15.
- **Respuestas rápidas por horario festivo** (tabla de excepciones por fecha exacta).
