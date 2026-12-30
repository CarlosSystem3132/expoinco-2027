# ReplyFlow (`wa_replyflow`)

Bot local de respuestas automáticas (**\$0 · sin IA · sin servidor · sin permiso `INTERNET`**) para **WhatsApp** y **WhatsApp Business** en **Android 15**, construido con **Flutter 3.50 + Kotlin + SQLite (modo WAL)**.

Toda la arquitectura, requisitos, configuración obligatoria en Android 15 (Ajustes restringidos, Acceso a notificaciones, batería), firma de APK, solución de problemas y guía de uso están en:

👉 **[DOCUMENTO_IMPLEMENTACION.md](DOCUMENTO_IMPLEMENTACION.md)**

## Inicio rápido

```bash
flutter pub get
flutter analyze
flutter test
./android/gradlew -p android testDebugUnitTest
flutter build apk --release
```

APK resultante: `build/app/outputs/flutter-apk/app-release.apk`
