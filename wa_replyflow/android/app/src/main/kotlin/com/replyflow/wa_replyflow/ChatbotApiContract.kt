package com.replyflow.wa_replyflow

/**
 * Contrato puro de los servicios del ChatBot en la API (rutas `/v1/chatbot/…`, docs/05 §1.9 y §4,
 * RF-52 a RF-55). El motor de flujo depende solo de esta interfaz para poder probarse
 * con JUnit; la implementación real por HTTP vive en `ChatbotApiHttp`.
 *
 * El ChatBot nunca registra pagos, reserva ni vende por su cuenta (docs/08 «Permisos»):
 * estos servicios consultan, preparan enlaces, registran empresas y derivan.
 */
sealed class ResultadoApi<out T> {
    data class Ok<T>(val valor: T) : ResultadoApi<T>()
    data class Error(val codigo: String, val mensaje: String) : ResultadoApi<Nothing>()

    fun valorONull(): T? = (this as? Ok)?.valor
    val esOk: Boolean get() = this is Ok
}

data class OpcionChatbot(
    val id: Int,
    val texto: String,
)

data class ConsultaChatbotResultado(
    val accion: String, // pedir_codigo | codigo_no_encontrado | avisar_ejecutivo | ofrecer_opciones
    val respuesta: String,
    val codigo: String? = null,
    val empresa: String? = null,
    val stands: List<String> = emptyList(),
    val estado: String? = null,
    val total: String? = null,
    val opciones: List<OpcionChatbot> = emptyList(),
    val avisoEnviado: Boolean = false,
)

data class CuentaPagoTexto(
    val banco: String,
    val titular: String,
    val numero: String,
    val tipo: String,
    val moneda: String,
    val instrucciones: String?,
)

data class PagoChatbotResultado(
    val codigo: String,
    val estado: String,
    val formaPago: String,
    val total: String,
    val precioCongelado: Boolean,
    val cuentas: List<CuentaPagoTexto> = emptyList(),
    val enlaceQr: String? = null,          // ruta /v1/public/enlaces/{token}
    val enlaceModeloContrato: String? = null,
    val nota: String? = null,
)

data class PropuestaChatbotResultado(
    val enlacePropuesta: String,           // ruta /v1/public/enlaces/{token}
    val plantilla: String,
    val preciosVigentes: List<Pair<String, String>> = emptyList(),
)

data class EmpresaDirectaResultado(
    val accion: String, // empresa_nueva | continuar | invitar_plano_web
    val mensaje: String,
    val empresaId: String? = null,
    val urlPlano: String? = null,
)

data class DerivarResultado(
    val derivado: Boolean,
    val pausaHoras: Int,
)

interface ChatbotApi {
    /** RF-54: lee o pide el código de constancia; la API valida código y número. */
    fun consulta(telefono: String, tipo: String, texto: String?): ResultadoApi<ConsultaChatbotResultado>

    /** RF-52: el cliente eligió pagar → negociación congelada, cuentas y enlaces. */
    fun pago(codigo: String, telefono: String, formaPago: String): ResultadoApi<PagoChatbotResultado>

    /** RF-53: enlace de propuesta solo con plantilla oficial publicada. */
    fun propuesta(empresaId: String): ResultadoApi<PropuestaChatbotResultado>

    /** docs/05 §4: cliente que escribe directo → duplicados y cartera. */
    fun empresaDirecta(
        razonSocial: String,
        correo: String?,
        whatsapp: String,
        pais: String,
        contactoNombre: String?,
    ): ResultadoApi<EmpresaDirectaResultado>

    /** docs/08 «Derivación»: avisa al ejecutivo y devuelve la pausa configurable. */
    fun derivar(motivo: String?, empresaId: String?): ResultadoApi<DerivarResultado>
}
