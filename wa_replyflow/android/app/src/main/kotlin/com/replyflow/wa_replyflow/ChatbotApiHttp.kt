package com.replyflow.wa_replyflow

import android.content.ContentValues
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

/**
 * Implementación HTTP del contrato `ChatbotApi` contra la API `/v1` de EXPOINCO.
 *
 * Lee el token de la sesión guardada por Flutter en la tabla compartida `auth_session`
 * y la URL base en `settings.api_base_url` (misma base `replyflow.db`, modo WAL).
 * Ante un `401` intenta renovar una vez con `/v1/auth/refresh` y guarda los tokens
 * nuevos, igual que hace `SyncService` en Dart. Todas las llamadas son síncronas:
 * el listener de notificaciones ya corre en su propio hilo de trabajo.
 *
 * Nunca registra pagos ni cambia precios: solo usa los servicios del ChatBot (docs/08).
 */
class ChatbotApiHttp(private val db: ReplyFlowDatabase) : ChatbotApi {

    override fun consulta(
        telefono: String,
        tipo: String,
        texto: String?,
    ): ResultadoApi<ConsultaChatbotResultado> {
        val cuerpo = JSONObject().apply {
            put("telefono", telefono)
            put("tipo", tipo)
            if (texto != null) put("texto", texto)
        }
        return post("/v1/chatbot/consulta", cuerpo) { json ->
            val opciones = mutableListOf<OpcionChatbot>()
            json.optJSONArray("opciones")?.let { arr ->
                for (i in 0 until arr.length()) {
                    val o = arr.optJSONObject(i) ?: continue
                    opciones.add(OpcionChatbot(o.optInt("id"), o.optString("texto")))
                }
            }
            val stands = mutableListOf<String>()
            json.optJSONArray("stands")?.let { arr ->
                for (i in 0 until arr.length()) stands.add(arr.optString(i))
            }
            ConsultaChatbotResultado(
                accion = json.optString("accion"),
                respuesta = json.optString("respuesta"),
                codigo = json.optString("codigo").takeIf { it.isNotEmpty() },
                empresa = json.optString("empresa").takeIf { it.isNotEmpty() },
                stands = stands,
                estado = json.optString("estado").takeIf { it.isNotEmpty() },
                total = json.optString("total").takeIf { it.isNotEmpty() },
                opciones = opciones,
                avisoEnviado = json.optBoolean("aviso_enviado", false),
            )
        }
    }

    override fun pago(
        codigo: String,
        telefono: String,
        formaPago: String,
    ): ResultadoApi<PagoChatbotResultado> {
        val cuerpo = JSONObject().apply {
            put("codigo", codigo)
            put("telefono", telefono)
            put("forma_pago", formaPago)
        }
        return post("/v1/chatbot/pago", cuerpo) { json ->
            val cuentas = mutableListOf<CuentaPagoTexto>()
            json.optJSONArray("cuentas")?.let { arr ->
                for (i in 0 until arr.length()) {
                    val c = arr.optJSONObject(i) ?: continue
                    cuentas.add(
                        CuentaPagoTexto(
                            banco = c.optString("banco"),
                            titular = c.optString("titular"),
                            numero = c.optString("numero"),
                            tipo = c.optString("tipo"),
                            moneda = c.optString("moneda"),
                            instrucciones = c.optString("instrucciones").takeIf { it.isNotEmpty() && it != "null" },
                        ),
                    )
                }
            }
            PagoChatbotResultado(
                codigo = json.optString("codigo"),
                estado = json.optString("estado"),
                formaPago = json.optString("forma_pago"),
                total = json.optString("total"),
                precioCongelado = json.optBoolean("precio_congelado", false),
                cuentas = cuentas,
                enlaceQr = json.optString("enlace_qr").takeIf { it.isNotEmpty() && it != "null" },
                enlaceModeloContrato = json.optString("enlace_modelo_contrato")
                    .takeIf { it.isNotEmpty() && it != "null" },
                nota = json.optString("nota").takeIf { it.isNotEmpty() && it != "null" },
            )
        }
    }

    override fun propuesta(empresaId: String): ResultadoApi<PropuestaChatbotResultado> {
        val cuerpo = JSONObject().apply { put("empresa_id", empresaId) }
        return post("/v1/chatbot/propuesta", cuerpo) { json ->
            val precios = mutableListOf<Pair<String, String>>()
            json.optJSONArray("precios_vigentes")?.let { arr ->
                for (i in 0 until arr.length()) {
                    val p = arr.optJSONObject(i) ?: continue
                    precios.add(p.optString("paquete") to p.optString("precio"))
                }
            }
            PropuestaChatbotResultado(
                enlacePropuesta = json.optString("enlace_propuesta"),
                plantilla = json.optString("plantilla"),
                preciosVigentes = precios,
            )
        }
    }

    override fun empresaDirecta(
        razonSocial: String,
        correo: String?,
        whatsapp: String,
        pais: String,
        contactoNombre: String?,
    ): ResultadoApi<EmpresaDirectaResultado> {
        val cuerpo = JSONObject().apply {
            put("razon_social", razonSocial)
            if (correo != null) put("correo", correo)
            put("whatsapp", whatsapp)
            put("pais", pais)
            if (contactoNombre != null) put("contacto_nombre", contactoNombre)
            put("origen", "whatsapp")
        }
        return post("/v1/chatbot/empresa", cuerpo) { json ->
            EmpresaDirectaResultado(
                accion = json.optString("accion"),
                mensaje = json.optString("mensaje"),
                empresaId = json.optString("empresa_id").takeIf { it.isNotEmpty() },
                urlPlano = json.optString("url_plano").takeIf { it.isNotEmpty() },
            )
        }
    }

    override fun derivar(motivo: String?, empresaId: String?): ResultadoApi<DerivarResultado> {
        val cuerpo = JSONObject().apply {
            if (motivo != null) put("motivo", motivo)
            if (empresaId != null) put("empresa_id", empresaId)
        }
        return post("/v1/chatbot/derivar", cuerpo) { json ->
            DerivarResultado(
                derivado = json.optBoolean("derivado", true),
                pausaHoras = json.optInt("pausa_horas", 2),
            )
        }
    }

    // ------------------------------------------------------------------ plumbing HTTP

    private fun <T> post(
        ruta: String,
        cuerpo: JSONObject,
        parse: (JSONObject) -> T,
    ): ResultadoApi<T> {
        val base = db.getApiBaseUrl() ?: return ResultadoApi.Error(
            "sin_configuracion",
            "Falta la dirección de la API en la app.",
        )
        val token = db.getAccessToken() ?: return ResultadoApi.Error(
            "no_autenticado",
            "No hay sesión del ejecutivo en este teléfono.",
        )

        var respuesta = ejecutarPost("$base$ruta", cuerpo, token)
        if (respuesta.codigoHttp == 401) {
            val renovado = renovarToken(base)
            if (renovado != null) {
                respuesta = ejecutarPost("$base$ruta", cuerpo, renovado)
            }
        }
        return when {
            respuesta.codigoHttp in 200..299 -> {
                val json = runCatching { JSONObject(respuesta.cuerpo) }.getOrNull()
                    ?: return ResultadoApi.Error("respuesta_invalida", "La respuesta del servidor no es válida.")
                runCatching { parse(json) }.fold(
                    onSuccess = { ResultadoApi.Ok(it) },
                    onFailure = { ResultadoApi.Error("respuesta_invalida", "No se pudo leer la respuesta: ${it.javaClass.simpleName}") },
                )
            }
            respuesta.codigoHttp == 0 -> ResultadoApi.Error(
                "sin_conexion",
                "Sin conexión con la API (docs RNF-06: sin internet no se afirma disponibilidad).",
            )
            else -> {
                val codigo = runCatching { JSONObject(respuesta.cuerpo).optString("codigo") }
                    .getOrNull().orEmpty().ifEmpty { "error_http" }
                val mensaje = runCatching { JSONObject(respuesta.cuerpo).optString("mensaje") }
                    .getOrNull().orEmpty().ifEmpty { "Error del servidor (${respuesta.codigoHttp})." }
                ResultadoApi.Error(codigo, mensaje)
            }
        }
    }

    private data class RespuestaHttp(val codigoHttp: Int, val cuerpo: String)

    private fun ejecutarPost(urlTexto: String, cuerpo: JSONObject, token: String): RespuestaHttp {
        return try {
            val conexion = (URL(urlTexto).openConnection() as HttpURLConnection).apply {
                requestMethod = "POST"
                connectTimeout = 12_000
                readTimeout = 20_000
                doOutput = true
                setRequestProperty("Content-Type", "application/json; charset=utf-8")
                setRequestProperty("Accept", "application/json")
                setRequestProperty("Authorization", "Bearer $token")
            }
            conexion.outputStream.use { it.write(cuerpo.toString().toByteArray(Charsets.UTF_8)) }
            val codigo = conexion.responseCode
            val stream = if (codigo in 200..299) conexion.inputStream else conexion.errorStream
            val texto = stream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() }.orEmpty()
            conexion.disconnect()
            RespuestaHttp(codigo, texto)
        } catch (_: Exception) {
            RespuestaHttp(0, "")
        }
    }

    /** Renueva el access token con el refresh guardado; persiste los nuevos tokens. */
    private fun renovarToken(base: String): String? {
        val refresh = db.getRefreshToken() ?: return null
        val cuerpo = JSONObject().apply { put("refresh_token", refresh) }
        val respuesta = ejecutarPost("$base/v1/auth/refresh", cuerpo, token = "")
        if (respuesta.codigoHttp !in 200..299) return null
        val json = runCatching { JSONObject(respuesta.cuerpo) }.getOrNull() ?: return null
        val access = json.optString("access_token")
        val nuevoRefresh = json.optString("refresh_token")
        if (access.isEmpty()) return null
        db.saveAuthTokens(access, nuevoRefresh.ifEmpty { refresh })
        return access
    }

    companion object {
        /** Convierte un JSONArray de strings (para reutilizar donde haga falta). */
        fun listaDeTextos(arr: JSONArray?): List<String> {
            if (arr == null) return emptyList()
            val salida = mutableListOf<String>()
            for (i in 0 until arr.length()) salida.add(arr.optString(i))
            return salida
        }

        /** ContentValues helper usado por la BD al guardar tokens renovados. */
        fun tokensValues(access: String, refresh: String): ContentValues =
            ContentValues().apply {
                put("access_token", access)
                put("refresh_token", refresh)
            }
    }
}
