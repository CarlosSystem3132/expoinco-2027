import 'dart:math';

/// Utilidades puras en Dart para normalización, similitud fuzzy y pruebas unitarias
/// alineadas con `TextNormalizer.kt` en Android.
class LocalTextMatcher {
  static const Map<String, String> _accentMap = {
    'á': 'a', 'à': 'a', 'ä': 'a', 'â': 'a', 'ã': 'a',
    'é': 'e', 'è': 'e', 'ë': 'e', 'ê': 'e',
    'í': 'i', 'ì': 'i', 'ï': 'i', 'î': 'i',
    'ó': 'o', 'ò': 'o', 'ö': 'o', 'ô': 'o', 'õ': 'o',
    'ú': 'u', 'ù': 'u', 'ü': 'u', 'û': 'u',
    'ñ': 'n', 'ç': 'c',
    'Á': 'A', 'À': 'A', 'Ä': 'A', 'Â': 'A', 'Ã': 'A',
    'É': 'E', 'È': 'E', 'Ë': 'E', 'Ê': 'E',
    'Í': 'I', 'Ì': 'I', 'Ï': 'I', 'Î': 'I',
    'Ó': 'O', 'Ò': 'O', 'Ö': 'O', 'Ô': 'O', 'Õ': 'O',
    'Ú': 'U', 'Ù': 'U', 'Ü': 'U', 'Û': 'U',
    'Ñ': 'N', 'Ç': 'C',
  };

  static final RegExp _punctRegex = RegExp(r'[^\p{L}\p{N}\s@#/+_-]+', unicode: true);
  static final RegExp _multiSpaceRegex = RegExp(r'\s+');

  static String normalize(
    String input, {
    bool caseSensitive = false,
    bool ignoreAccents = true,
    bool stripPunctuation = true,
  }) {
    var result = input.trim();
    if (ignoreAccents) {
      final buf = StringBuffer();
      for (final ch in result.split('')) {
        buf.write(_accentMap[ch] ?? ch);
      }
      result = buf.toString();
    }
    if (!caseSensitive) {
      result = result.toLowerCase();
    }
    if (stripPunctuation) {
      result = result.replaceAll(_punctRegex, ' ');
    }
    return result.replaceAll(_multiSpaceRegex, ' ').trim();
  }

  static int levenshteinDistance(String a, String b) {
    if (a == b) return 0;
    if (a.isEmpty) return b.length;
    if (b.isEmpty) return a.length;

    final dp = List.generate(a.length + 1, (_) => List<int>.filled(b.length + 1, 0));
    for (var i = 0; i <= a.length; i++) {
      dp[i][0] = i;
    }
    for (var j = 0; j <= b.length; j++) {
      dp[0][j] = j;
    }

    for (var i = 1; i <= a.length; i++) {
      for (var j = 1; j <= b.length; j++) {
        final cost = a[i - 1] == b[j - 1] ? 0 : 1;
        var best = min(min(dp[i - 1][j] + 1, dp[i][j - 1] + 1), dp[i - 1][j - 1] + cost);
        if (i > 1 && j > 1 && a[i - 1] == b[j - 2] && a[i - 2] == b[j - 1]) {
          best = min(best, dp[i - 2][j - 2] + 1);
        }
        dp[i][j] = best;
      }
    }
    return dp[a.length][b.length];
  }

  static double levenshteinSimilarity(String a, String b) {
    if (a.isEmpty && b.isEmpty) return 1.0;
    final maxLen = max(a.length, b.length);
    if (maxLen == 0) return 1.0;
    return 1.0 - (levenshteinDistance(a, b) / maxLen);
  }

  static String spanishPhonetic(String input) {
    return input
        .toLowerCase()
        .replaceAll('h', '')
        .replaceAll('ll', 'y')
        .replaceAll('qu', 'k')
        .replaceAll('ce', 'se')
        .replaceAll('ci', 'si')
        .replaceAll('z', 's')
        .replaceAll('v', 'b')
        .replaceAllMapped(RegExp(r'(.)\1+'), (m) => m.group(1)!);
  }

  static double fuzzySimilarity(String rawMessage, String rawCandidate) {
    final msg = normalize(rawMessage);
    final cand = normalize(rawCandidate);
    if (msg.isEmpty || cand.isEmpty) return 0.0;
    if (msg == cand) return 1.0;
    if (' $msg '.contains(' $cand ')) return 0.99;

    final rawScore = _tokenWindowSimilarity(msg, cand);
    final phonScore = _tokenWindowSimilarity(spanishPhonetic(msg), spanishPhonetic(cand)) * 0.96;
    return max(rawScore, phonScore);
  }

  static double _tokenWindowSimilarity(String msg, String cand) {
    if (msg.isEmpty || cand.isEmpty) return 0.0;
    if (msg == cand) return 1.0;
    if (' $msg '.contains(' $cand ')) return 0.99;

    final fullSim = levenshteinSimilarity(msg, cand);
    final msgTokens = msg.split(' ').where((t) => t.isNotEmpty).toList();
    final candTokens = cand.split(' ').where((t) => t.isNotEmpty).toList();
    if (msgTokens.isEmpty || candTokens.isEmpty) return fullSim;

    var bestWindowSim = fullSim;
    final windowSize = candTokens.length;
    if (msgTokens.length >= windowSize) {
      for (var start = 0; start <= msgTokens.length - windowSize; start++) {
        final window = msgTokens.sublist(start, start + windowSize).join(' ');
        final sim = levenshteinSimilarity(window, cand);
        if (sim > bestWindowSim) bestWindowSim = sim;
      }
    }

    var tokenScoreSum = 0.0;
    for (final ct in candTokens) {
      var bestToken = 0.0;
      for (final mt in msgTokens) {
        final sim = levenshteinSimilarity(mt, ct);
        if (sim > bestToken) bestToken = sim;
      }
      tokenScoreSum += bestToken;
    }
    final avgTokenSim = tokenScoreSum / candTokens.length;
    return max(bestWindowSim, candTokens.length == 1 ? avgTokenSim : avgTokenSim * 0.95);
  }
}
