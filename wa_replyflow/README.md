# EXPOINCO Ejecutivo (`wa_replyflow`)

App del ejecutivo comercial de **EXPOINCO 2027** con sincronización a la API oficial de EMC (permiso `INTERNET` activo) y ChatBot local para **WhatsApp** y **WhatsApp Business** en **Android**, construida con **Flutter 3.50 + Kotlin + SQLite (modo WAL)**.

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
