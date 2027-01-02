import 'dart:io';

import 'package:flutter/services.dart';

import '../models/bot_models.dart';

class NativeBridge {
  NativeBridge._();
  static final NativeBridge instance = NativeBridge._();

  static const MethodChannel _channel = MethodChannel('com.replyflow.wa_replyflow/native');

  /// El puente nativo (ChatBot, notificaciones, Keystore) solo existe en Android.
  /// En escritorio Windows la app configura y supervisa; responder WhatsApp ocurre
  /// en el teléfono (RF-24, docs/03 §3).
  bool get esAndroid => !kIsWebSeguro && Platform.isAndroid;
  static bool get kIsWebSeguro => false; // la app no se compila para web

  Future<SystemStatus> getSystemStatus() async {
    try {
      final result = await _channel.invokeMapMethod<Object?, Object?>('getSystemStatus');
      if (result == null) return const SystemStatus();
      return SystemStatus.fromMap(result);
    } on MissingPluginException {
      return const SystemStatus();
    } on PlatformException {
      return const SystemStatus();
    }
  }

  Future<void> openNotificationListenerSettings() async {
    await _channel.invokeMethod('openNotificationListenerSettings');
  }

  Future<void> openAppDetailsSettings() async {
    await _channel.invokeMethod('openAppDetailsSettings');
  }

  Future<void> requestIgnoreBatteryOptimization() async {
    await _channel.invokeMethod('requestIgnoreBatteryOptimization');
  }

  Future<bool> requestPostNotificationsPermission() async {
    final result = await _channel.invokeMethod<bool>('requestPostNotificationsPermission');
    return result ?? false;
  }

  Future<void> rebindListener() async {
    await _channel.invokeMethod('rebindListener');
  }

  Future<String?> getDatabasePath() async {
    return _channel.invokeMethod<String>('getDatabasePath');
  }

  Future<SimulationResult> simulateMessage({
    required String packageName,
    required String chatName,
    required String senderName,
    required String text,
    required bool isGroup,
    bool persistState = true,
    bool bypassTiming = true,
    bool esArchivo = false,
  }) async {
    final map = await _channel.invokeMapMethod<Object?, Object?>('simulateMessage', {
      'packageName': packageName,
      'chatName': chatName,
      'senderName': senderName,
      'text': text,
      'isGroup': isGroup,
      'persistState': persistState,
      'bypassTiming': bypassTiming,
      'esArchivo': esArchivo,
      'timestampMs': DateTime.now().millisecondsSinceEpoch,
    });
    if (map == null) {
      return const SimulationResult(
        shouldReply: false,
        status: 'error',
        reason: 'El motor nativo no devolvió resultado',
      );
    }
    return SimulationResult.fromMap(map);
  }

  Future<bool> exportJsonToFile({required String fileName, required String content}) async {
    final result = await _channel.invokeMethod<bool>('exportJsonToFile', {
      'fileName': fileName,
      'content': content,
    });
    return result ?? false;
  }

  Future<String?> importJsonFromFile() async {
    return _channel.invokeMethod<String>('importJsonFromFile');
  }

  Future<void> sendTestHandoffNotification() async {
    await _channel.invokeMethod('sendTestHandoffNotification');
  }

  // -------------------- A4: secretos y apertura de enlaces --------------------

  /// Guarda un secreto cifrado con Android Keystore (RNF-04). False si no hay soporte.
  Future<bool> guardarSecreto(String nombre, String valor) async {
    try {
      final ok = await _channel.invokeMethod<bool>('guardarSecreto', {
        'nombre': nombre,
        'valor': valor,
      });
      return ok ?? false;
    } on MissingPluginException {
      return false;
    } on PlatformException {
      return false;
    }
  }

  Future<String?> leerSecreto(String nombre) async {
    try {
      return await _channel.invokeMethod<String>('leerSecreto', {'nombre': nombre});
    } on MissingPluginException {
      return null;
    } on PlatformException {
      return null;
    }
  }

  Future<bool> borrarSecreto(String nombre) async {
    try {
      final ok = await _channel.invokeMethod<bool>('borrarSecreto', {'nombre': nombre});
      return ok ?? false;
    } on MissingPluginException {
      return false;
    } on PlatformException {
      return false;
    }
  }

  /// Abre una URL externa (p. ej. `wa.me` con el mensaje del recordatorio, RF-31).
  Future<bool> abrirUrl(String url) async {
    try {
      final ok = await _channel.invokeMethod<bool>('abrirUrl', {'url': url});
      return ok ?? false;
    } on MissingPluginException {
      return false;
    } on PlatformException {
      return false;
    }
  }

  /// Abre el selector de archivos del sistema para adjuntar un comprobante de pago
  /// (PDF, JPG o PNG ≤ 5 MB). Devuelve {'ruta','nombre'} o null si se cancela o no
  /// hay soporte (escritorio). RF-36, RNF-10.
  Future<Map<String, String>?> elegirArchivo() async {
    if (!esAndroid) return null;
    try {
      final abierto = await _channel.invokeMethod<bool>('elegirArchivo') ?? false;
      if (!abierto) return null;
      // El selector es asíncrono: se espera el resultado con sondeo breve.
      for (var i = 0; i < 600; i++) {
        await Future<void>.delayed(const Duration(milliseconds: 300));
        final r = await _channel.invokeMapMethod<String, String>('resultadoArchivo');
        if (r != null) return r;
      }
      return null;
    } on MissingPluginException {
      return null;
    } on PlatformException {
      return null;
    }
  }

  /// Aviso local genérico en Android (acciones aprobadas pendientes de envío, RF-32).
  Future<bool> mostrarAviso({required String titulo, required String detalle}) async {
    if (!esAndroid) return false;
    try {
      final ok = await _channel.invokeMethod<bool>('mostrarAviso', {
        'titulo': titulo,
        'detalle': detalle,
      });
      return ok ?? false;
    } on MissingPluginException {
      return false;
    } on PlatformException {
      return false;
    }
  }
}
