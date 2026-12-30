package com.replyflow.wa_replyflow

import java.security.MessageDigest
import java.text.Normalizer
import java.util.Calendar
import java.util.Locale
import kotlin.math.max
import kotlin.math.min
import kotlin.random.Random

object TextNormalizer {

    private val DIACRITICS_REGEX = Regex("\\p{InCombiningDiacriticalMarks}+")
    private val PUNCT_REGEX = Regex("[^\\p{L}\\p{N}\\s@#/+_-]+")
    private val MULTI_SPACE_REGEX = Regex("\\s+")
    private val VARIANT_SPLIT_REGEX = Regex("(?m)^\\s*---\\s*$")

    private val DAYS_ES = mapOf(
        Calendar.MONDAY to "lunes",
        Calendar.TUESDAY to "martes",
        Calendar.WEDNESDAY to "miércoles",
        Calendar.THURSDAY to "jueves",
        Calendar.FRIDAY to "viernes",
        Calendar.SATURDAY to "sábado",
        Calendar.SUNDAY to "domingo",
    )

    fun normalize(
        input: String,
        caseSensitive: Boolean = false,
        ignoreAccents: Boolean = true,
        stripPunctuation: Boolean = true,
    ): String {
        var result = input.trim()
        if (ignoreAccents) {
            result = Normalizer.normalize(result, Normalizer.Form.NFD)
                .replace(DIACRITICS_REGEX, "")
        }
        if (!caseSensitive) {
            result = result.lowercase(Locale.ROOT)
        }
        if (stripPunctuation) {
            result = result.replace(PUNCT_REGEX, " ")
        }
        return result.replace(MULTI_SPACE_REGEX, " ").trim()
    }

    fun splitPatterns(rawPattern: String): List<String> =
        rawPattern
            .split('\n', '|')
            .map { it.trim() }
            .filter { it.isNotEmpty() }

    fun fingerprint(chatKey: String, text: String): String {
        val canonical = "$chatKey|${normalize(text, caseSensitive = false, ignoreAccents = true)}"
        val digest = MessageDigest.getInstance("SHA-256").digest(canonical.toByteArray(Charsets.UTF_8))
        return digest.take(12).joinToString("") { "%02x".format(it) }
    }

    /**
     * Distancia Damerau-Levenshtein (OSP): una transposición adyacente (ej. "preico" ↔ "precio")
     * cuenta como 1 edición en lugar de 2.
     */
    fun levenshteinDistance(a: String, b: String): Int {
        if (a == b) return 0
        if (a.isEmpty()) return b.length
        if (b.isEmpty()) return a.length

        val dp = Array(a.length + 1) { IntArray(b.length + 1) }
        for (i in 0..a.length) dp[i][0] = i
        for (j in 0..b.length) dp[0][j] = j

        for (i in 1..a.length) {
            for (j in 1..b.length) {
                val cost = if (a[i - 1] == b[j - 1]) 0 else 1
                var best = min(
                    min(dp[i - 1][j] + 1, dp[i][j - 1] + 1),
                    dp[i - 1][j - 1] + cost,
                )
                if (i > 1 && j > 1 && a[i - 1] == b[j - 2] && a[i - 2] == b[j - 1]) {
                    best = min(best, dp[i - 2][j - 2] + 1)
                }
                dp[i][j] = best
            }
        }
        return dp[a.length][b.length]
    }

    fun levenshteinSimilarity(a: String, b: String): Double {
        if (a.isEmpty() && b.isEmpty()) return 1.0
        val maxLen = max(a.length, b.length)
        if (maxLen == 0) return 1.0
        return 1.0 - (levenshteinDistance(a, b).toDouble() / maxLen.toDouble())
    }

    /**
     * Normalización fonética ligera para errores típicos de ortografía en español:
     * - h muda ("orario" ↔ "horario")
     * - c(e/i)/z → s ("ubicasion" ↔ "ubicacion", "presio" ↔ "precio")
     * - v → b ("ber" ↔ "ver")
     * - ll → y ("alluda" ↔ "ayuda")
     * - qu → k, gu(e/i) → g
     */
    fun spanishPhonetic(input: String): String {
        return input
            .lowercase(Locale.ROOT)
            .replace("h", "")
            .replace("ll", "y")
            .replace("qu", "k")
            .replace("ce", "se")
            .replace("ci", "si")
            .replace("z", "s")
            .replace("v", "b")
            .replace(Regex("(.)\\1+"), "$1")
    }

    /**
     * Similitud híbrida sin IA:
     * - Si la frase patrón aparece contenida tal cual: 1.0 / 0.99
     * - Combina Damerau-Levenshtein literal y fonética española sobre ventana de tokens.
     * Tolera errores como "preiso"→"precio", "ubicasion"→"ubicacion", "orarios"→"horarios".
     */
    fun fuzzySimilarity(normalizedMessage: String, normalizedCandidate: String): Double {
        if (normalizedMessage.isEmpty() || normalizedCandidate.isEmpty()) return 0.0
        if (normalizedMessage == normalizedCandidate) return 1.0
        if (containsWholePhrase(normalizedMessage, normalizedCandidate)) return 0.99

        val rawScore = tokenWindowSimilarity(normalizedMessage, normalizedCandidate)
        val phonScore = tokenWindowSimilarity(
            spanishPhonetic(normalizedMessage),
            spanishPhonetic(normalizedCandidate),
        ) * 0.96

        return max(rawScore, phonScore)
    }

    private fun tokenWindowSimilarity(msg: String, cand: String): Double {
        if (msg.isEmpty() || cand.isEmpty()) return 0.0
        if (msg == cand) return 1.0
        if (containsWholePhrase(msg, cand)) return 0.99

        val fullSim = levenshteinSimilarity(msg, cand)
        val msgTokens = msg.split(' ').filter { it.isNotEmpty() }
        val candTokens = cand.split(' ').filter { it.isNotEmpty() }

        if (msgTokens.isEmpty() || candTokens.isEmpty()) return fullSim

        var bestWindowSim = fullSim
        val windowSize = candTokens.size
        if (msgTokens.size >= windowSize) {
            for (start in 0..(msgTokens.size - windowSize)) {
                val window = msgTokens.subList(start, start + windowSize).joinToString(" ")
                val sim = levenshteinSimilarity(window, cand)
                if (sim > bestWindowSim) bestWindowSim = sim
            }
        }

        var tokenScoreSum = 0.0
        for (ct in candTokens) {
            var bestToken = 0.0
            for (mt in msgTokens) {
                val sim = levenshteinSimilarity(mt, ct)
                if (sim > bestToken) bestToken = sim
            }
            tokenScoreSum += bestToken
        }
        val avgTokenSim = tokenScoreSum / candTokens.size.toDouble()

        return max(bestWindowSim, if (candTokens.size == 1) avgTokenSim else avgTokenSim * 0.95)
    }

    fun containsWholePhrase(normalizedMessage: String, normalizedPhrase: String): Boolean {
        if (normalizedPhrase.isEmpty()) return false
        val paddedMsg = " $normalizedMessage "
        val paddedPhrase = " $normalizedPhrase "
        return paddedMsg.contains(paddedPhrase)
    }

    fun pickVariant(rawResponse: String, random: Random = Random.Default): String {
        val variants = rawResponse
            .split(VARIANT_SPLIT_REGEX)
            .map { it.trim() }
            .filter { it.isNotEmpty() }
        if (variants.isEmpty()) return ""
        return if (variants.size == 1) variants[0] else variants[random.nextInt(variants.size)]
    }

    fun splitBubbles(renderedText: String, delimiter: String): List<String> {
        val safeDelimiter = delimiter.ifEmpty { "<<<SPLIT>>>" }
        return renderedText
            .split(safeDelimiter)
            .map { it.trim() }
            .filter { it.isNotEmpty() }
    }

    fun renderTemplate(
        template: String,
        message: IncomingMessage,
        captureGroups: List<String> = emptyList(),
        nowMs: Long = message.timestampMs,
    ): String {
        val cal = Calendar.getInstance().apply { timeInMillis = nowMs }
        val day = cal.get(Calendar.DAY_OF_MONTH).toString().padStart(2, '0')
        val month = (cal.get(Calendar.MONTH) + 1).toString().padStart(2, '0')
        val year = cal.get(Calendar.YEAR)
        val hour = cal.get(Calendar.HOUR_OF_DAY).toString().padStart(2, '0')
        val minute = cal.get(Calendar.MINUTE).toString().padStart(2, '0')
        val weekday = DAYS_ES[cal.get(Calendar.DAY_OF_WEEK)] ?: ""

        val cleanSender = message.senderName.trim().ifEmpty { message.chatName.trim() }
        val firstName = cleanSender.split(MULTI_SPACE_REGEX).firstOrNull().orEmpty().ifEmpty { "amigo/a" }

        var out = template
            .replace("{name}", cleanSender.ifEmpty { "cliente" })
            .replace("{first_name}", firstName)
            .replace("{chat}", message.chatName)
            .replace("{message}", message.text)
            .replace("{date}", "$day/$month/$year")
            .replace("{time}", "$hour:$minute")
            .replace("{day}", weekday)
            .replace("{app}", WaPackages.displayName(message.packageName))

        for (i in 1..captureGroups.size) {
            out = out.replace("$$i", captureGroups[i - 1])
        }
        return out
    }
}
