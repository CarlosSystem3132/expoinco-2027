import 'package:flutter/services.dart';

import '../models/bot_models.dart';

class NativeBridge {
  NativeBridge._();
  static final NativeBridge instance = NativeBridge._();

  static const MethodChannel _channel = MethodChannel('com.replyflow.wa_replyflow/native');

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
  }) async {
    final map = await _channel.invokeMapMethod<Object?, Object?>('simulateMessage', {
      'packageName': packageName,
      'chatName': chatName,
      'senderName': senderName,
      'text': text,
      'isGroup': isGroup,
      'persistState': persistState,
      'bypassTiming': bypassTiming,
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
}
