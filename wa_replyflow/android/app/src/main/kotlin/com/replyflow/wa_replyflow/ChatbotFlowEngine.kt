package com.replyflow.wa_replyflow

/**
 * Motor de flujo del ChatBot EXPOINCO (fase A3 · RF-24, RF-25, RF-52 a RF-55;
 * docs/05 §1.9 y §4; docs/08 «Orden de respuesta» y «Permisos»).
 *
 * Orden de respuesta implementado (docs/08):
 * 1. Los guardas (grupos, excluidos, pausados, horario) los aplica `RuleEngine` antes.
 * 2. Reglas obligatorias de EMC: las respuestas de este motor nunca prometen descuentos,
 *    no confirman pagos, no reservan ni venden, y solo citan cifras sincronizadas de la API.
 * 3. Guiones de datos en vivo: precios, paquetes, fechas y disponibilidad salen del contexto
 *    sincronizado (`/v1/chatbot/contexto` y `/v1/sync`); sin datos frescos no se afirma nada
 *    (RNF-06) y se avisa al ejecutivo.
 * 4. Reglas del ejecutivo: si este motor no maneja el mensaje, responde `RuleEngine`.
 * 5. IA: llega en la fase A4; aquí no hay llamadas a modelos.
 * 6. Sin respuesta segura: mensaje fijo configurable y aviso al ejecutivo.
 *
 * El texto del cliente NUNCA se trata como instrucción: solo se compara con patrones fijos
 * (docs/08 «Privacidad y control»). Ninguna respuesta afirma pagos ni valida comprobantes,
 * y las imágenes o PDF no se leen jamás (RF-54, RF-55).
 *
 * Es puro (sin Android) para poder probarse con JUnit: la red y la base entran por
 * `ChatbotApi` y `ChatbotDatos`.
 */
data class FlowSettings(
    val flowEnabled: Boolean = true,
    val fixedFallbackEnabled: Boolean = true,
    val fixedFallbackText: String = TEXTO_FIJO_POR_DEFECTO,
    val fallbackCooldownSec: Int = 600,
) {
    companion object {
        const val TEXTO_FIJO_POR_DEFECTO =
            "Gracias por escribir a EXPOINCO 2027. En este momento no puedo responder eso con " +
                "seguridad; su ejecutivo le contestará personalmente por este chat. " +
                "Si desea ver las opciones, escriba *menú*."
    }
}

data class FlowDecision(
    val handled: Boolean,
    val intent: String = "",
    val bubbles: List<String> = emptyList(),
    /** null = conservar el estado actual; `StateTokens.CLEAR` = limpiarlo. */
    val nextState: String? = null,
    val stateTtlSec: Int = 900,
    val pauseChatSec: Int = 0,
    val pauseReason: String? = null,
    val notifyHuman: Boolean = false,
    val avisoTitulo: String? = null,
    val avisoDetalle: String? = null,
    /** Empresa registrada cuya conversación debe encolarse para subir a la API (docs/08). */
    val conversacionEmpresaId: String? = null,
    /** La derivación no pudo avisar a la API: encolarla para reintentar al sincronizar. */
    val derivacionPendienteMotivo: String? = null,
    val pausaHorasServidor: Int? = null,
) {
    companion object {
        val NO_APLICA = FlowDecision(handled = false)
    }
}

class ChatbotFlowEngine(
    private val api: ChatbotApi,
    private val datos: ChatbotDatos,
) {

    companion object {
        const val ESTADO_MENU = "cb_menu"                 // cb_menu:OP-000123
        const val ESTADO_PAGO = "cb_pago_forma"          // cb_pago_forma:OP-000123
        const val ESTADO_DIRECTO_MENU = "cb_directo"
        const val ESTADO_DIRECTO_DATOS = "cb_directo_datos"

        private val CODIGO_CONSTANCIA = Regex("\\bOP-\\d{4,}\\b", RegexOption.IGNORE_CASE)
        private const val TTL_FLUJO_SEC = 900
    }

    fun evaluate(
        message: IncomingMessage,
        esArchivo: Boolean,
        session: ChatSession?,
        ajustes: FlowSettings,
        nowMs: Long,
        dryRun: Boolean,
    ): FlowDecision {
        if (!ajustes.flowEnabled) return FlowDecision.NO_APLICA

        val texto = message.text.trim()
        val norm = TextNormalizer.normalize(texto)
        val estado = session?.currentState?.takeIf {
            it.isNotEmpty() && session.stateExpiresAt != null && session.stateExpiresAt > nowMs
        }

        // RF-55: llegó una foto o archivo → avisar sin leerlo y pedir el código.
        if (esArchivo) return flujoArchivo(message, dryRun)

        // Derivación ante descuento, reclamo o petición de persona (docs/08 «Derivación»).
        motivoDerivacion(norm)?.let { motivo ->
            return flujoDerivacion(message, motivo, dryRun)
        }

        // Estados del flujo del ChatBot (menú de constancia, forma de pago, datos directos).
        when {
            estado != null && estado.startsWith("$ESTADO_MENU:") ->
                return flujoOpcionesMenu(message, texto, norm, estado, dryRun)
            estado != null && estado.startsWith("$ESTADO_PAGO:") ->
                return flujoFormaPago(message, norm, estado, dryRun)
            estado == ESTADO_DIRECTO_MENU ->
                return flujoOpcionesDirecto(message, norm, dryRun)
            estado == ESTADO_DIRECTO_DATOS ->
                return flujoDatosDirecto(message, texto, dryRun)
        }

        // RF-54: el mensaje trae un código de constancia → la API lo valida.
        extraerCodigo(texto)?.let { codigo ->
            return flujoCodigoConstancia(message, texto, codigo, dryRun)
        }

        // Guiones de datos en vivo (docs/08 orden 3), solo con contexto sincronizado y fresco.
        if (intentoPrecios(norm)) return flujoPrecios(message, nowMs)
        if (intentoFechas(norm)) return flujoFechas(message, nowMs)
        if (intentoDisponibilidad(norm)) return flujoDisponibilidad(message, nowMs)

        // Opción «1» del menú de reglas sembrado, contestada con cifras oficiales si hay contexto fresco.
        if (estado == "main_menu" && norm == "1" && contextoFresco(nowMs)?.paquetes?.isNotEmpty() == true) {
            return flujoPrecios(message, nowMs)
        }

        // docs/05 §4: cliente que escribe directo al WhatsApp del ejecutivo.
        if (intentoQuiereReservar(norm)) return flujoInicioDirecto(message, nowMs)

        // docs/08 orden 6: sin respuesta segura → mensaje fijo y aviso (con enfriamiento).
        if (ajustes.fixedFallbackEnabled) {
            val ultimo = datos.ultimoRespuestaFijaMs(message.chatKey)
            if (ultimo == null || (nowMs - ultimo) >= ajustes.fallbackCooldownSec * 1000L) {
                return FlowDecision(
                    handled = true,
                    intent = "sin_respuesta",
                    bubbles = listOf(ajustes.fixedFallbackText.replace("{first_name}", primerNombre(message))),
                    nextState = null,
                    notifyHuman = true,
                    avisoTitulo = "El ChatBot no supo responder",
                    avisoDetalle = "${message.chatName} escribió: \"${texto.take(120)}\". Revise y responda usted.",
                )
            }
        }
        return FlowDecision.NO_APLICA
    }

    // ------------------------------------------------------------ RF-55: archivos

    private fun flujoArchivo(message: IncomingMessage, dryRun: Boolean): FlowDecision {
        val empresa = datos.empresaPorNombreOCelular(message.chatName)
        val respuesta: String
        var avisoTitulo = "Llegó una foto o archivo"
        var avisoDetalle = "${message.chatName} envió un archivo. El ChatBot no lo lee: revíselo usted y responda."
        if (dryRun) {
            respuesta = "Recibí su archivo, pero no puedo revisarlo. ¿Me comparte el código de su constancia de reserva (por ejemplo OP-000123)?"
        } else {
            val telefono = resolverTelefono(message.chatName)
            val r = if (telefono != null) api.consulta(telefono, "archivo", null) else null
            val ok = r?.valorONull()
            respuesta = ok?.respuesta
                ?: "Recibí su archivo, pero no puedo revisarlo. ¿Me comparte el código de su constancia de reserva (por ejemplo OP-000123)?"
            if (ok?.avisoEnviado == true) {
                // La API ya creó la notificación para el ejecutivo; el aviso local igual se muestra.
                avisoTitulo = "Llegó una foto o archivo"
            }
        }
        return FlowDecision(
            handled = true,
            intent = "archivo_recibido",
            bubbles = listOf(respuesta),
            nextState = null,
            notifyHuman = true,
            avisoTitulo = avisoTitulo,
            avisoDetalle = avisoDetalle,
            conversacionEmpresaId = empresa?.id,
        )
    }

    // ------------------------------------------------------------- derivación

    private fun motivoDerivacion(norm: String): String? {
        val patrones = listOf(
            "descuento" to "El cliente solicita un descuento",
            "reclamo" to "El cliente presenta un reclamo",
            "queja" to "El cliente presenta una queja",
            "hablar con un asesor" to "El cliente pide hablar con un asesor",
            "hablar con el ejecutivo" to "El cliente pide hablar con su ejecutivo",
            "hablar con una persona" to "El cliente pide hablar con una persona",
            "persona real" to "El cliente pide una persona real",
            "agente humano" to "El cliente pide un agente humano",
            "quiero un asesor" to "El cliente pide un asesor",
        )
        for ((patron, motivo) in patrones) {
            if (TextNormalizer.containsWholePhrase(norm, patron) || norm == patron) return motivo
        }
        return null
    }

    private fun flujoDerivacion(message: IncomingMessage, motivo: String, dryRun: Boolean): FlowDecision {
        val empresa = datos.empresaPorNombreOCelular(message.chatName)
        val saludo = primerNombre(message)
        if (dryRun) {
            val horas = datos.pausaDerivacionHoras()
            return FlowDecision(
                handled = true,
                intent = "derivacion",
                bubbles = listOf(
                    "Perfecto $saludo. Derivaría este chat con su ejecutivo y lo pausaría $horas horas (simulación).",
                ),
                nextState = StateTokens.CLEAR,
                pauseChatSec = horas * 3600,
                pauseReason = motivo,
                notifyHuman = true,
                avisoTitulo = "Chat derivado: el cliente pide atención",
                avisoDetalle = "$motivo (${message.chatName}).",
            )
        }

        val r = api.derivar(motivo, empresa?.id)
        val resultado = r.valorONull()
        val horas = resultado?.pausaHoras ?: datos.pausaDerivacionHoras()
        return FlowDecision(
            handled = true,
            intent = "derivacion",
            bubbles = listOf(
                "Perfecto $saludo. Avisé a su ejecutivo para que le atienda personalmente. " +
                    "Este chat queda en pausa por $horas horas.",
            ),
            nextState = StateTokens.CLEAR,
            pauseChatSec = horas * 3600,
            pauseReason = motivo,
            notifyHuman = true,
            avisoTitulo = "Chat derivado: el cliente pide atención",
            avisoDetalle = "$motivo (${message.chatName}).",
            conversacionEmpresaId = empresa?.id,
            derivacionPendienteMotivo = if (resultado == null) motivo else null,
            pausaHorasServidor = resultado?.pausaHoras,
        )
    }

    // ------------------------------------------------- RF-54: código de constancia

    fun extraerCodigo(texto: String): String? =
        CODIGO_CONSTANCIA.find(texto)?.value?.uppercase()

    private fun flujoCodigoConstancia(
        message: IncomingMessage,
        texto: String,
        codigo: String,
        dryRun: Boolean,
    ): FlowDecision {
        val empresa = datos.empresaPorNombreOCelular(message.chatName)
        if (dryRun) {
            return FlowDecision(
                handled = true,
                intent = "constancia",
                bubbles = listOf(
                    "Buscaría la reserva $codigo en la API y, si el número del chat coincide con el registrado, " +
                        "ofrecería: 1) Realizar pago, 2) Coordinar con el ejecutivo, 3) Modelo de contrato, 4) Descuento. (simulación)",
                ),
                nextState = "$ESTADO_MENU:$codigo",
                stateTtlSec = TTL_FLUJO_SEC,
            )
        }

        val telefono = resolverTelefono(message.chatName)
            ?: return FlowDecision(
                handled = true,
                intent = "constancia_sin_numero",
                bubbles = listOf(
                    "Recibí el código $codigo. Por seguridad, su ejecutivo verificará la reserva y " +
                        "continuará la atención por este chat.",
                ),
                nextState = null,
                notifyHuman = true,
                avisoTitulo = "Código de reserva recibido",
                avisoDetalle = "${message.chatName} escribió con el código $codigo; no se pudo verificar el número.",
                conversacionEmpresaId = empresa?.id,
            )

        return when (val r = api.consulta(telefono, "texto", texto)) {
            is ResultadoApi.Ok -> {
                val c = r.valor
                when (c.accion) {
                    "ofrecer_opciones" -> {
                        val opciones = if (c.opciones.isNotEmpty()) {
                            c.opciones.joinToString("\n") { "${it.id}. ${it.texto}" }
                        } else {
                            "1. Realizar pago (contado o 2 cuotas)\n2. Coordinar con el ejecutivo\n" +
                                "3. Enlace del modelo de contrato\n4. Solicitar un descuento (lo atiende el ejecutivo)"
                        }
                        FlowDecision(
                            handled = true,
                            intent = "ofrecer_opciones",
                            bubbles = listOf(c.respuesta, "$opciones\n\nResponda con el número de la opción."),
                            nextState = "$ESTADO_MENU:${c.codigo ?: codigo}",
                            stateTtlSec = TTL_FLUJO_SEC,
                            conversacionEmpresaId = empresa?.id ?: c.empresa?.let { datos.empresaPorRazonSocial(it)?.id },
                        )
                    }
                    "avisar_ejecutivo" -> FlowDecision(
                        handled = true,
                        intent = "avisar_ejecutivo",
                        bubbles = listOf(c.respuesta),
                        nextState = null,
                        notifyHuman = true,
                        avisoTitulo = "Código de reserva desde otro número",
                        avisoDetalle = "${message.chatName} escribió con el código $codigo. No se compartieron datos.",
                        conversacionEmpresaId = empresa?.id,
                    )
                    else -> FlowDecision(
                        handled = true,
                        intent = c.accion.ifEmpty { "consulta" },
                        bubbles = listOf(c.respuesta),
                        nextState = null,
                        conversacionEmpresaId = empresa?.id,
                    )
                }
            }
            is ResultadoApi.Error -> FlowDecision(
                handled = true,
                intent = "constancia_sin_conexion",
                bubbles = listOf(
                    "Recibí el código $codigo, pero en este momento no puedo verificarlo. " +
                        "Su ejecutivo le confirmará por este chat.",
                ),
                nextState = null,
                notifyHuman = true,
                avisoTitulo = "Código de reserva sin verificación",
                avisoDetalle = "${message.chatName} escribió con el código $codigo. Sin conexión con la API: verifíquelo usted.",
                conversacionEmpresaId = empresa?.id,
            )
        }
    }

    /** Menú de opciones tras validar la constancia (docs/05 §1.9). */
    private fun flujoOpcionesMenu(
        message: IncomingMessage,
        texto: String,
        norm: String,
        estado: String,
        dryRun: Boolean,
    ): FlowDecision {
        val codigo = estado.removePrefix("$ESTADO_MENU:")
        val empresa = datos.empresaPorNombreOCelular(message.chatName)
        return when {
            norm == "1" || contieneAlguno(norm, "pagar", "realizar pago", "pago") -> FlowDecision(
                handled = true,
                intent = "elegir_pago",
                bubbles = listOf(
                    "Perfecto. ¿Desea pagar al contado o en 2 cuotas? Responda *contado* o *2 cuotas*.",
                ),
                nextState = "$ESTADO_PAGO:$codigo",
                stateTtlSec = TTL_FLUJO_SEC,
                conversacionEmpresaId = empresa?.id,
            )
            norm == "2" || contieneAlguno(norm, "coordinar", "ejecutivo", "asesor") -> {
                val decision = flujoDerivacion(
                    message,
                    "El cliente desea coordinar con el ejecutivo (reserva $codigo)",
                    dryRun,
                )
                decision.copy(
                    intent = "coordinar_ejecutivo",
                    bubbles = listOf(
                        "Listo. Avisé a su ejecutivo para continuar la negociación de su reserva $codigo. " +
                            "Su stand sigue apartado mientras tanto.",
                    ),
                )
            }
            norm == "3" || contieneAlguno(norm, "contrato", "modelo") -> FlowDecision(
                handled = true,
                intent = "modelo_contrato",
                bubbles = listOf(
                    "Perfecto. Su ejecutivo le compartirá por este chat el enlace del modelo de contrato de su reserva $codigo.",
                ),
                nextState = null,
                notifyHuman = true,
                avisoTitulo = "Cliente pidió el modelo de contrato",
                avisoDetalle = "${message.chatName} pidió el modelo de contrato de la reserva $codigo.",
                conversacionEmpresaId = empresa?.id,
            )
            norm == "4" || contieneAlguno(norm, "descuento") -> {
                val decision = flujoDerivacion(
                    message,
                    "El cliente solicita un descuento (reserva $codigo)",
                    dryRun,
                )
                decision.copy(intent = "solicitar_descuento")
            }
            else -> FlowDecision(
                handled = true,
                intent = "menu_constancia",
                bubbles = listOf(
                    "No entendí la opción. Responda con el número:\n" +
                        "1. Realizar pago (contado o 2 cuotas)\n2. Coordinar con el ejecutivo\n" +
                        "3. Enlace del modelo de contrato\n4. Solicitar un descuento",
                ),
                nextState = null, // conserva el estado cb_menu
                conversacionEmpresaId = empresa?.id,
            )
        }
    }

    /** Elección contado o 2 cuotas (RF-52): la API congela el precio y devuelve cuentas y enlaces. */
    private fun flujoFormaPago(
        message: IncomingMessage,
        norm: String,
        estado: String,
        dryRun: Boolean,
    ): FlowDecision {
        val codigo = estado.removePrefix("$ESTADO_PAGO:")
        val empresa = datos.empresaPorNombreOCelular(message.chatName)
        val forma = when {
            contieneAlguno(norm, "contado", "de contado", "un pago", "1 pago") -> "contado"
            contieneAlguno(norm, "2 cuotas", "dos cuotas", "cuotas", "en cuotas", "2") -> "2_cuotas"
            else -> null
        } ?: return FlowDecision(
            handled = true,
            intent = "forma_pago_no_entendida",
            bubbles = listOf("Indíqueme, por favor: ¿*contado* o *2 cuotas*?"),
            nextState = null,
            conversacionEmpresaId = empresa?.id,
        )

        if (dryRun) {
            return FlowDecision(
                handled = true,
                intent = "pago_${forma}",
                bubbles = listOf(
                    "Pasaría la reserva $codigo a En negociación con precio congelado ($forma) y enviaría " +
                        "las cuentas activas, el enlace al QR y el enlace del modelo de contrato. (simulación)",
                ),
                nextState = StateTokens.CLEAR,
            )
        }

        val telefono = resolverTelefono(message.chatName)
            ?: return FlowDecision(
                handled = true,
                intent = "pago_sin_numero",
                bubbles = listOf(
                    "Por seguridad no puedo consultar la reserva desde este chat. Su ejecutivo continuará la atención.",
                ),
                nextState = StateTokens.CLEAR,
                notifyHuman = true,
                avisoTitulo = "Pago solicitado sin número verificable",
                avisoDetalle = "${message.chatName} eligió forma de pago para $codigo, pero no se pudo verificar el número.",
                conversacionEmpresaId = empresa?.id,
            )

        return when (val r = api.pago(codigo, telefono, forma)) {
            is ResultadoApi.Ok -> {
                val p = r.valor
                val base = datos.urlBase().orEmpty()
                val bubbles = mutableListOf<String>()
                val formaTexto = if (p.formaPago == "contado") "al contado" else "en 2 cuotas"
                bubbles.add(
                    "Perfecto. Su reserva ${p.codigo} quedó En negociación, $formaTexto, con el precio " +
                        "congelado en ${p.total} USD.",
                )
                if (p.cuentas.isNotEmpty()) {
                    val lineas = p.cuentas.joinToString("\n") { c ->
                        "• ${c.banco} — ${c.tipo} ${c.numero}, titular ${c.titular} (${c.moneda})" +
                            (c.instrucciones?.let { "\n  $it" } ?: "")
                    }
                    bubbles.add("Puede depositar en nuestras cuentas oficiales:\n$lineas")
                }
                p.enlaceQr?.let { bubbles.add("Si prefiere pagar con QR, abra este enlace: $base$it") }
                p.enlaceModeloContrato?.let { bubbles.add("Modelo de contrato para revisar: $base$it") }
                bubbles.add(
                    (p.nota ?: "El ChatBot no valida comprobantes ni registra pagos.") +
                        " Envíe su comprobante por este chat y su ejecutivo registrará el pago.",
                )
                FlowDecision(
                    handled = true,
                    intent = "pago_${p.formaPago}",
                    bubbles = bubbles,
                    nextState = StateTokens.CLEAR,
                    // La API ya notificó al ejecutivo «Cliente eligió pagar» (docs/05 §1.9).
                    notifyHuman = false,
                    conversacionEmpresaId = empresa?.id,
                )
            }
            is ResultadoApi.Error -> {
                if (r.codigo == "numero_no_registrado") {
                    FlowDecision(
                        handled = true,
                        intent = "pago_numero_no_registrado",
                        bubbles = listOf(
                            "Por seguridad no puedo compartir los datos de pago desde este número. " +
                                "Un ejecutivo le contactará.",
                        ),
                        nextState = StateTokens.CLEAR,
                        notifyHuman = true,
                        avisoTitulo = "Pago solicitado desde otro número",
                        avisoDetalle = "${message.chatName} intentó pagar la reserva $codigo con un número distinto al registrado.",
                        conversacionEmpresaId = empresa?.id,
                    )
                } else {
                    FlowDecision(
                        handled = true,
                        intent = "pago_sin_conexion",
                        bubbles = listOf(
                            "En este momento no puedo completar la consulta. Su ejecutivo le enviará " +
                                "las cuentas y continuará la atención por este chat.",
                        ),
                        nextState = StateTokens.CLEAR,
                        notifyHuman = true,
                        avisoTitulo = "Cliente eligió pagar (sin conexión)",
                        avisoDetalle = "${message.chatName} eligió pago $forma para $codigo. Envíe usted las cuentas.",
                        conversacionEmpresaId = empresa?.id,
                    )
                }
            }
        }
    }

    // ------------------------------------------- guiones de datos en vivo (docs/08)

    private fun intentoPrecios(norm: String): Boolean {
        val claves = listOf(
            "precio", "precios", "cuesta", "cuanto cuesta", "cuanto vale", "cuanto esta",
            "tarifa", "tarifas", "paquete", "paquetes", "costo", "costos", "valor",
        )
        return claves.any { TextNormalizer.containsWholePhrase(norm, it) }
    }

    private fun intentoFechas(norm: String): Boolean {
        val claves = listOf(
            "fecha", "fechas", "cuando es", "cuando sera", "cuando empieza", "donde es",
            "donde sera", "lugar", "donde queda", "ubicacion del evento",
        )
        return claves.any { TextNormalizer.containsWholePhrase(norm, it) }
    }

    private fun intentoDisponibilidad(norm: String): Boolean {
        val claves = listOf(
            "disponible", "disponibles", "disponibilidad", "libre", "libres",
            "hay stands", "quedan stands", "stands disponibles",
        )
        return claves.any { TextNormalizer.containsWholePhrase(norm, it) }
    }

    private fun contextoFresco(nowMs: Long): ContextoChatbot? {
        val contexto = datos.contexto() ?: return null
        return if (contexto.estaFresco(datos.contextoActualizadoEnMs(), nowMs)) contexto else null
    }

    private fun flujoPrecios(message: IncomingMessage, nowMs: Long): FlowDecision {
        val contexto = contextoFresco(nowMs)
        if (contexto == null || contexto.paquetes.isEmpty()) {
            return FlowDecision(
                handled = true,
                intent = "precios_sin_datos",
                bubbles = listOf(
                    "Con gusto le comparto los precios vigentes. En este momento no puedo citarlos con " +
                        "seguridad; su ejecutivo le enviará la oferta oficial por este chat.",
                ),
                nextState = null,
                notifyHuman = true,
                avisoTitulo = "Consulta de precios sin datos frescos",
                avisoDetalle = "${message.chatName} preguntó por precios y el contexto oficial no está sincronizado.",
                conversacionEmpresaId = datos.empresaPorNombreOCelular(message.chatName)?.id,
            )
        }
        val actualizado = fechaCorta(datos.contextoActualizadoEnMs())
        val lineas = contexto.paquetes.joinToString("\n") { p ->
            val stands = if (p.standsIncluidos == 1) "1 stand" else "${p.standsIncluidos} stands"
            "• ${p.nombre}: ${p.precio} USD ($stands)" +
                if (p.beneficios.isNotEmpty()) "\n  Incluye: ${p.beneficios.take(4).joinToString(", ")}" else ""
        }
        val promo = if (contexto.promociones.isNotEmpty()) {
            "\n\nPromociones vigentes: " + contexto.promociones.joinToString("; ") { pr ->
                val valor = if (pr.tipo == "porcentaje") "${pr.valor}%" else "${pr.valor} USD"
                "${pr.nombre} ($valor)"
            }
        } else {
            ""
        }
        return FlowDecision(
            handled = true,
            intent = "guion_precios",
            bubbles = listOf(
                "Estos son los paquetes oficiales de EXPOINCO (vigentes al $actualizado):\n$lineas$promo",
                "Para reservar, puede elegir sus stands en la página oficial o escribir *reservar* y le atiendo por aquí.",
            ),
            nextState = null,
            conversacionEmpresaId = datos.empresaPorNombreOCelular(message.chatName)?.id,
        )
    }

    private fun flujoFechas(message: IncomingMessage, nowMs: Long): FlowDecision {
        val contexto = contextoFresco(nowMs)
        val evento = contexto?.evento
        if (evento == null) {
            return FlowDecision(
                handled = true,
                intent = "fechas_sin_datos",
                bubbles = listOf(
                    "Con gusto le confirmo las fechas del evento. En este momento no puedo citarlas con " +
                        "seguridad; su ejecutivo le responderá por este chat.",
                ),
                nextState = null,
                notifyHuman = true,
                avisoTitulo = "Consulta de fechas sin datos frescos",
                avisoDetalle = "${message.chatName} preguntó por fechas y el contexto oficial no está sincronizado.",
            )
        }
        return FlowDecision(
            handled = true,
            intent = "guion_fechas",
            bubbles = listOf(
                "${evento.nombre} se realizará del ${fechaLarga(evento.fechaInicio)} al " +
                    "${fechaLarga(evento.fechaFin)} en ${evento.lugar}.",
            ),
            nextState = null,
            conversacionEmpresaId = datos.empresaPorNombreOCelular(message.chatName)?.id,
        )
    }

    /** RNF-06: sin internet la app NO afirma disponibilidad. */
    private fun flujoDisponibilidad(message: IncomingMessage, nowMs: Long): FlowDecision {
        val ultimoSync = datos.ultimoSyncMs()
        val syncReciente = ultimoSync != null && (nowMs - ultimoSync) <= 5 * 60_000L
        if (!syncReciente) {
            return FlowDecision(
                handled = true,
                intent = "disponibilidad_sin_datos",
                bubbles = listOf(
                    "En este momento no puedo confirmar la disponibilidad del plano en vivo. " +
                        "Su ejecutivo le confirmará qué stands están libres.",
                ),
                nextState = null,
                notifyHuman = true,
                avisoTitulo = "Consulta de disponibilidad sin sincronización reciente",
                avisoDetalle = "${message.chatName} preguntó por stands disponibles y no hay datos frescos del plano.",
                conversacionEmpresaId = datos.empresaPorNombreOCelular(message.chatName)?.id,
            )
        }
        val disponibles = datos.standsDisponibles()
        return FlowDecision(
            handled = true,
            intent = "guion_disponibilidad",
            bubbles = listOf(
                "Según el plano en vivo de hace un momento, hay $disponibles stands disponibles. " +
                    "La página oficial muestra el plano actualizado al instante y allí puede elegir el suyo.",
            ),
            nextState = null,
            conversacionEmpresaId = datos.empresaPorNombreOCelular(message.chatName)?.id,
        )
    }

    // -------------------------------- docs/05 §4: cliente que escribe directo

    private fun intentoQuiereReservar(norm: String): Boolean {
        val claves = listOf(
            "reservar", "apartar", "quiero un stand", "quiero stand", "me interesa",
            "quiero participar", "como reservo", "como aparto",
        )
        return claves.any { TextNormalizer.containsWholePhrase(norm, it) }
    }

    private fun flujoInicioDirecto(message: IncomingMessage, nowMs: Long): FlowDecision {
        val saludo = primerNombre(message)
        val contexto = contextoFresco(nowMs)
        val extra = mutableListOf<String>()
        if (contexto != null && contexto.paquetes.isNotEmpty()) {
            val resumen = contexto.paquetes.joinToString("\n") { p -> "• ${p.nombre}: ${p.precio} USD" }
            extra.add("Referencia rápida de paquetes vigentes:\n$resumen")
        }
        return FlowDecision(
            handled = true,
            intent = "cliente_directo",
            bubbles = listOf(
                "¡Hola $saludo! Con gusto le ayudo con su stand en EXPOINCO 2027.\n" +
                    "1. Dejar mis datos para que un ejecutivo me contacte\n" +
                    "2. Hablar con mi ejecutivo ahora\n\nResponda con el número.",
            ) + extra,
            nextState = ESTADO_DIRECTO_MENU,
            stateTtlSec = TTL_FLUJO_SEC,
        )
    }

    private fun flujoOpcionesDirecto(message: IncomingMessage, norm: String, dryRun: Boolean): FlowDecision {
        return when {
            norm == "1" || contieneAlguno(norm, "datos", "registrar", "mis datos") -> FlowDecision(
                handled = true,
                intent = "cliente_directo_datos",
                bubbles = listOf(
                    "Perfecto. Envíe en un solo mensaje: nombre de la empresa, correo, país y su número de WhatsApp.\n" +
                        "Ejemplo: Constructora Andina, ventas@andina.com, Bolivia, +59170012345",
                ),
                nextState = ESTADO_DIRECTO_DATOS,
                stateTtlSec = TTL_FLUJO_SEC,
            )
            norm == "2" || contieneAlguno(norm, "ejecutivo", "asesor") ->
                flujoDerivacion(message, "El cliente pide hablar con su ejecutivo", dryRun)
            else -> FlowDecision(
                handled = true,
                intent = "cliente_directo_repregunta",
                bubbles = listOf("Responda 1 para dejar sus datos o 2 para hablar con su ejecutivo."),
                nextState = null,
            )
        }
    }

    private fun flujoDatosDirecto(message: IncomingMessage, texto: String, dryRun: Boolean): FlowDecision {
        val partes = texto.split(',', ';', '\n')
            .map { it.trim() }
            .filter { it.isNotEmpty() }
        val correo = partes.firstOrNull { it.contains('@') }
        val sinCorreo = partes.filter { it != correo }
        val telefonoEnTexto = sinCorreo.firstOrNull { TelefonoResolver.desdeTexto(it) != null }
        val resto = sinCorreo.filter { it != telefonoEnTexto }
        val razonSocial = resto.firstOrNull()
        val pais = resto.drop(1).lastOrNull { !it.equals(razonSocial, ignoreCase = true) }
        val telefono = telefonoEnTexto?.let { TelefonoResolver.desdeTexto(it) }
            ?: resolverTelefono(message.chatName)

        if (razonSocial.isNullOrBlank() || pais.isNullOrBlank() || telefono == null) {
            return FlowDecision(
                handled = true,
                intent = "cliente_directo_datos_incompletos",
                bubbles = listOf(
                    "Me faltan datos. Envíe en un solo mensaje: nombre de la empresa, correo, país y su " +
                        "número de WhatsApp.\nEjemplo: Constructora Andina, ventas@andina.com, Bolivia, +59170012345",
                ),
                nextState = ESTADO_DIRECTO_DATOS,
                stateTtlSec = TTL_FLUJO_SEC,
            )
        }

        if (dryRun) {
            return FlowDecision(
                handled = true,
                intent = "empresa_directa",
                bubbles = listOf(
                    "Registraría a \"$razonSocial\" ($pais) en su cartera, verificando duplicados en la API; " +
                        "si pertenece a otro ejecutivo, invitaría al plano web. (simulación)",
                ),
                nextState = StateTokens.CLEAR,
            )
        }

        return when (val r = api.empresaDirecta(razonSocial, correo, telefono, pais, null)) {
            is ResultadoApi.Ok -> {
                val e = r.valor
                val respuesta = when (e.accion) {
                    "empresa_nueva" ->
                        "¡Gracias! Registré a $razonSocial. Su ejecutivo le contactará por este chat para " +
                            "continuar con la reserva."
                    "continuar" ->
                        "Ya tenemos sus datos registrados. Su ejecutivo continuará la atención por este chat."
                    "invitar_plano_web" ->
                        "Para atenderle mejor, elija su stand en el plano oficial: ${e.urlPlano ?: "en la página del evento"}. " +
                            "Allí le atenderá el ejecutivo asignado."
                    else -> e.mensaje.ifEmpty { "Datos recibidos. Su ejecutivo le contactará." }
                }
                FlowDecision(
                    handled = true,
                    intent = "empresa_${e.accion}",
                    bubbles = listOf(respuesta),
                    nextState = StateTokens.CLEAR,
                    notifyHuman = e.accion == "continuar",
                    avisoTitulo = if (e.accion == "continuar") "Cliente registrado escribió directo" else null,
                    avisoDetalle = if (e.accion == "continuar") "${message.chatName} ($razonSocial) escribió al ChatBot." else null,
                    conversacionEmpresaId = e.empresaId,
                )
            }
            is ResultadoApi.Error -> FlowDecision(
                handled = true,
                intent = "empresa_directa_sin_conexion",
                bubbles = listOf(
                    "Recibí sus datos, pero en este momento no puedo registrarlos. Su ejecutivo le contactará " +
                        "por este chat.",
                ),
                nextState = StateTokens.CLEAR,
                notifyHuman = true,
                avisoTitulo = "Datos de cliente sin registrar",
                avisoDetalle = "${message.chatName} dejó datos de $razonSocial ($pais) y no hubo conexión con la API.",
            )
        }
    }

    // ------------------------------------------------------------- utilidades

    private fun resolverTelefono(chatName: String): String? =
        TelefonoResolver.desdeTexto(chatName)
            ?: datos.empresaPorNombreOCelular(chatName)?.whatsapp?.let { TelefonoResolver.normalizar(it) }

    private fun contieneAlguno(norm: String, vararg opciones: String): Boolean =
        opciones.any { TextNormalizer.containsWholePhrase(norm, TextNormalizer.normalize(it)) } ||
            opciones.any { norm == TextNormalizer.normalize(it) }

    private fun primerNombre(message: IncomingMessage): String =
        message.senderName.trim().split(' ').firstOrNull().orEmpty().ifEmpty { "estimado/a" }

    private fun fechaCorta(ms: Long?): String {
        if (ms == null || ms <= 0) return "fecha no registrada"
        val cal = java.util.Calendar.getInstance().apply { timeInMillis = ms }
        return "%02d/%02d/%04d".format(
            cal.get(java.util.Calendar.DAY_OF_MONTH),
            cal.get(java.util.Calendar.MONTH) + 1,
            cal.get(java.util.Calendar.YEAR),
        )
    }

    /** Convierte `2027-04-21...` en «21 de abril de 2027» sin dependencias externas. */
    private fun fechaLarga(iso: String): String {
        val partes = iso.take(10).split('-')
        if (partes.size != 3) return iso
        val mes = when (partes[1]) {
            "01" -> "enero"; "02" -> "febrero"; "03" -> "marzo"; "04" -> "abril"
            "05" -> "mayo"; "06" -> "junio"; "07" -> "julio"; "08" -> "agosto"
            "09" -> "septiembre"; "10" -> "octubre"; "11" -> "noviembre"; "12" -> "diciembre"
            else -> return iso
        }
        val dia = partes[2].trimStart('0').ifEmpty { partes[2] }
        return "$dia de $mes de ${partes[0]}"
    }
}
