import 'package:flutter_test/flutter_test.dart';
import 'package:wa_replyflow/models/bot_models.dart';
import 'package:wa_replyflow/services/local_matcher.dart';

void main() {
  group('LocalTextMatcher', () {
    test('normalizes accents, uppercase and punctuation', () {
      expect(
        LocalTextMatcher.normalize('  ¡Hola, ¿Dónde ESTÁN ubicados?!  '),
        'hola donde estan ubicados',
      );
    });

    test('computes Levenshtein distance accurately', () {
      expect(LocalTextMatcher.levenshteinDistance('precio', 'preiso'), 2);
      expect(LocalTextMatcher.levenshteinDistance('horario', 'orario'), 1);
      expect(LocalTextMatcher.levenshteinDistance('ubicacion', 'ubicacion'), 0);
    });

    test('fuzzy similarity detects typos inside full sentences', () {
      final scorePrice = LocalTextMatcher.fuzzySimilarity(
        'Hola, cual es el preiso del servicio?',
        'precio',
      );
      expect(scorePrice, greaterThanOrEqualTo(0.65));

      final scoreSchedule = LocalTextMatcher.fuzzySimilarity(
        'que orario atienden hoy',
        'horario',
      );
      expect(scoreSchedule, greaterThanOrEqualTo(0.80));

      final scoreUnrelated = LocalTextMatcher.fuzzySimilarity(
        'nos vemos en la cancha mañana',
        'factura',
      );
      expect(scoreUnrelated, lessThan(0.55));
    });
  });

  group('Bot models serialization', () {
    test('RuleItem round-trips via Map', () {
      final rule = RuleItem(
        id: 7,
        name: 'FAQ Precios',
        category: 'FAQs',
        pattern: 'precio|costo',
        matchType: 'fuzzy',
        fuzzyThreshold: 0.72,
        responseText: 'Desde \$150',
        priority: 80,
        requiredState: 'main_menu',
        nextState: RuleItem.clearStateToken,
        pauseChatSec: 3600,
        notifyHuman: true,
        stopProcessing: false,
        createdAt: 1000,
        updatedAt: 2000,
      );

      final restored = RuleItem.fromMap(rule.toMap());
      expect(restored.id, 7);
      expect(restored.name, 'FAQ Precios');
      expect(restored.matchType, 'fuzzy');
      expect(restored.fuzzyThreshold, 0.72);
      expect(restored.requiredState, 'main_menu');
      expect(restored.nextState, RuleItem.clearStateToken);
      expect(restored.pauseChatSec, 3600);
      expect(restored.notifyHuman, isTrue);
      expect(restored.stopProcessing, isFalse);
    });

    test('ScheduleWindowItem formats minutes and Spanish weekday names', () {
      expect(ScheduleWindowItem.formatMinute(8 * 60 + 30), '08:30');
      expect(ScheduleWindowItem.formatMinute(18 * 60), '18:00');
      expect(ScheduleWindowItem.dayName(1), 'Lunes');
      expect(ScheduleWindowItem.dayName(7), 'Domingo');
    });
  });
}
