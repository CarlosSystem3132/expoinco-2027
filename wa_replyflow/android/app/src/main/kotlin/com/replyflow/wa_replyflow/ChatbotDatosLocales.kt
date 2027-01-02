package com.replyflow.wa_replyflow

import org.json.JSONObject

/**
 * Implementación Android de `ChatbotDatos`: lee el contexto sincronizado y la cartera
 * local de la base compartida `replyflow.db`. El JSON del contexto lo escribe Flutter
 * (`ChatbotService.sincronizarContexto`) tal como lo devolvió `GET /v1/chatbot/contexto`.
 */
class ChatbotDatosLocales(private val db: ReplyFlowDatabase) : ChatbotDatos {

    override fun contexto(): ContextoChatbot? {
        val (json, _) = db.getContextoJson() ?: return null
        return runCatching { parsearContexto(JSONObject(json)) }.getOrNull()
    }

    override fun contextoActualizadoEnMs(): Long? {
        val (_, actualizadoEn) = db.getContextoJson() ?: return null
        return parsearIsoUtc(actualizadoEn)
    }

    override fun empresaPorNombreOCelular(chatName: String): EmpresaLocal? =
        db.buscarEmpresaLocalPorNombreOCelular(chatName)

    override fun empresaPorRazonSocial(razonSocial: String): EmpresaLocal? =
        db.buscarEmpresaLocalPorRazonSocial(razonSocial)

    override fun standsDisponibles(): Int = db.getStandsDisponiblesCount()

    override fun ultimoSyncMs(): Long? = parsearIsoUtc(db.getLastSyncIso())

    /** Las fechas de la API y de Dart se guardan en UTC (docs/14 T6). */
    private fun parsearIsoUtc(iso: String?): Long? {
        if (iso.isNullOrBlank()) return null
        return runCatching {
            java.text.SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss", java.util.Locale.ROOT)
                .apply { timeZone = java.util.TimeZone.getTimeZone("UTC") }
                .parse(iso.take(19))?.time
        }.getOrNull()
    }

    override fun pausaDerivacionHoras(): Int =
        db.getSettingValue("pausa_derivacion_horas")?.trim()?.toIntOrNull()?.coerceIn(1, 48) ?: 2

    override fun urlBase(): String? = db.getApiBaseUrl()

    override fun ultimoRespuestaFijaMs(chatKey: String): Long? =
        db.getLastFlowFallbackTime(chatKey)

    companion object {
        /** Parsea la forma exacta que devuelve `/v1/chatbot/contexto`. */
        fun parsearContexto(json: JSONObject): ContextoChatbot {
            val reglas = mutableListOf<TextoOficial>()
            json.optJSONArray("reglas_obligatorias")?.let { arr ->
                for (i in 0 until arr.length()) {
                    val o = arr.optJSONObject(i) ?: continue
                    reglas.add(TextoOficial(o.optString("titulo"), o.optString("texto")))
                }
            }
            val conocimientos = mutableListOf<TextoOficial>()
            json.optJSONArray("conocimiento_oficial")?.let { arr ->
                for (i in 0 until arr.length()) {
                    val o = arr.optJSONObject(i) ?: continue
                    conocimientos.add(TextoOficial(o.optString("titulo"), o.optString("texto")))
                }
            }
            val guiones = json.optJSONObject("guiones")
            val evento = guiones?.optJSONObject("evento")?.let { e ->
                GuionEvento(
                    nombre = e.optString("nombre"),
                    fechaInicio = e.optString("fecha_inicio"),
                    fechaFin = e.optString("fecha_fin"),
                    lugar = e.optString("lugar"),
                )
            }
            val stands = mutableListOf<GuionStand>()
            guiones?.optJSONArray("stands")?.let { arr ->
                for (i in 0 until arr.length()) {
                    val s = arr.optJSONObject(i) ?: continue
                    stands.add(
                        GuionStand(
                            codigo = s.optString("codigo"),
                            sector = s.optString("sector"),
                            areaM2 = s.optString("area_m2"),
                        ),
                    )
                }
            }
            val paquetes = mutableListOf<GuionPaquete>()
            guiones?.optJSONArray("paquetes")?.let { arr ->
                for (i in 0 until arr.length()) {
                    val p = arr.optJSONObject(i) ?: continue
                    val beneficios = mutableListOf<String>()
                    p.optJSONArray("beneficios")?.let { b ->
                        for (j in 0 until b.length()) beneficios.add(b.optString(j))
                    }
                    paquetes.add(
                        GuionPaquete(
                            nombre = p.optString("nombre"),
                            precio = p.optString("precio"),
                            standsIncluidos = p.optInt("stands_incluidos", 1),
                            beneficios = beneficios,
                        ),
                    )
                }
            }
            val promociones = mutableListOf<GuionPromocion>()
            guiones?.optJSONArray("promociones")?.let { arr ->
                for (i in 0 until arr.length()) {
                    val p = arr.optJSONObject(i) ?: continue
                    promociones.add(
                        GuionPromocion(
                            nombre = p.optString("nombre"),
                            tipo = p.optString("tipo"),
                            valor = p.optString("valor"),
                        ),
                    )
                }
            }
            return ContextoChatbot(
                reglasObligatorias = reglas,
                conocimientoOficial = conocimientos,
                evento = evento,
                stands = stands,
                paquetes = paquetes,
                promociones = promociones,
            )
        }
    }
}
