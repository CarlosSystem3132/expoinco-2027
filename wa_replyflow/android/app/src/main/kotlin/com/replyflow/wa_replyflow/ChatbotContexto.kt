package com.replyflow.wa_replyflow

/**
 * Contexto oficial del ChatBot sincronizado desde `GET /v1/chatbot/contexto` (docs/08):
 * reglas obligatorias, conocimiento oficial y guiones con datos en vivo (evento, stands,
 * paquetes y promociones). Dart lo guarda como JSON crudo en `sync_chatbot_contexto` y este
 * archivo lo convierte en datos puros que el motor de flujo consulta sin tocar la red.
 *
 * «La respuesta con cifras o disponibilidad que no coincidan con la API se descarta»
 * (docs/08): el motor solo cita cifras que vengan de este contexto sincronizado.
 */
data class TextoOficial(
    val titulo: String,
    val texto: String,
)

data class GuionEvento(
    val nombre: String,
    val fechaInicio: String,
    val fechaFin: String,
    val lugar: String,
)

data class GuionStand(
    val codigo: String,
    val sector: String,
    val areaM2: String,
)

data class GuionPaquete(
    val nombre: String,
    val precio: String,
    val standsIncluidos: Int,
    val beneficios: List<String>,
)

data class GuionPromocion(
    val nombre: String,
    val tipo: String,
    val valor: String,
)

data class ContextoChatbot(
    val reglasObligatorias: List<TextoOficial> = emptyList(),
    val conocimientoOficial: List<TextoOficial> = emptyList(),
    val evento: GuionEvento? = null,
    val stands: List<GuionStand> = emptyList(),
    val paquetes: List<GuionPaquete> = emptyList(),
    val promociones: List<GuionPromocion> = emptyList(),
) {
    companion object {
        /** Días máximos de antigüedad del contexto para citar cifras oficiales. */
        const val FRESCURA_MAXIMA_MS = 7 * 86_400_000L
    }

    fun estaFresco(actualizadoEnMs: Long?, nowMs: Long): Boolean {
        if (actualizadoEnMs == null || actualizadoEnMs <= 0L) return false
        return (nowMs - actualizadoEnMs) <= FRESCURA_MAXIMA_MS
    }
}

/**
 * Datos locales que el motor de flujo necesita, sin depender de Android para poder
 * probarse con JUnit (docs/08 «Principio»: el código decide qué hay que hacer).
 */
data class EmpresaLocal(
    val id: String,
    val razonSocial: String,
    val whatsapp: String,
)

interface ChatbotDatos {
    /** Contexto sincronizado, o null si nunca se sincronizó. */
    fun contexto(): ContextoChatbot?

    /** Momento (epoch ms) de la última sincronización del contexto, o null. */
    fun contextoActualizadoEnMs(): Long?

    /** Empresa registrada que coincide con el nombre del chat o su número. */
    fun empresaPorNombreOCelular(chatName: String): EmpresaLocal?

    /** Empresa registrada por razón social exacta (devuelta por la API). */
    fun empresaPorRazonSocial(razonSocial: String): EmpresaLocal?

    /** Stands disponibles según el último plano sincronizado. */
    fun standsDisponibles(): Int

    /** Momento (epoch ms) de la última sincronización con la API, o null. */
    fun ultimoSyncMs(): Long?

    /** Horas de pausa al derivar, publicadas por el Admin (defecto 2, docs/08). */
    fun pausaDerivacionHoras(): Int

    /** URL base de la API para completar enlaces temporales (`/v1/public/enlaces/…`). */
    fun urlBase(): String?

    /** Última vez (epoch ms) que se envió la respuesta fija «sin respuesta segura» en un chat. */
    fun ultimoRespuestaFijaMs(chatKey: String): Long?
}

/**
 * Resuelve el teléfono del cliente a partir de lo que la notificación de WhatsApp ofrece.
 * La API oficial de WhatsApp no se usa (docs/01, docs/08 «Limitación»): la notificación
 * muestra el número solo si el contacto no está guardado; si está guardado, se busca la
 * empresa por nombre en la cartera sincronizada.
 */
object TelefonoResolver {

    private val SECUENCIA_TELEFONO = Regex("\\+?\\d[\\d\\s-]{6,}\\d")

    /** Extrake un teléfono del texto (título del chat o mensaje). Devuelve dígitos o null. */
    fun desdeTexto(texto: String?): String? {
        if (texto.isNullOrBlank()) return null
        val match = SECUENCIA_TELEFONO.find(texto) ?: return null
        val digitos = match.value.filter { it.isDigit() }
        if (digitos.length < 7) return null
        return normalizar(digitos)
    }

    /**
     * Normaliza a dígitos con código de país. Un número boliviano de 8 dígitos se
     * completa con +591; si ya viene con código de país (10 a 15 dígitos) se respeta.
     */
    fun normalizar(raw: String?): String? {
        if (raw.isNullOrBlank()) return null
        var digitos = raw.filter { it.isDigit() }
        if (digitos.isEmpty()) return null
        digitos = digitos.trimStart('0')
        return when {
            digitos.length == 8 -> "591$digitos"          // celular/fijo boliviano
            digitos.length in 9..15 -> digitos             // ya con código de país
            else -> null
        }
    }

    /** Compara dos teléfonos por sus últimos 8 dígitos (tolerante al código de país). */
    fun mismoTelefono(a: String?, b: String?): Boolean {
        val na = a?.filter { it.isDigit() } ?: return false
        val nb = b?.filter { it.isDigit() } ?: return false
        if (na.length < 7 || nb.length < 7) return false
        return na.takeLast(8) == nb.takeLast(8)
    }
}
