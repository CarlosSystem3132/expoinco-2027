package com.replyflow.wa_replyflow

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.provider.OpenableColumns
import java.io.File

/**
 * Selector nativo de archivos (comprobantes de pago PDF/JPG/PNG, RNF-10) sin añadir
 * dependencias de Flutter: abre el selector del sistema, copia el archivo elegido a la
 * caché de la app y devuelve su ruta y nombre para que Dart lo suba a `POST /v1/archivos`.
 */
object SelectorArchivos {

    const val CODIGO_PETICION = 4071

    @Volatile
    var ultimoResultado: Map<String, String>? = null

    @Volatile
    var enCurso: Boolean = false

    /** Lanza el selector del sistema. Devuelve false si no hay actividad disponible. */
    fun abrir(activity: Activity): Boolean {
        return try {
            val intent = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
                addCategory(Intent.CATEGORY_OPENABLE)
                type = "*/*"
                putExtra(
                    Intent.EXTRA_MIME_TYPES,
                    arrayOf("application/pdf", "image/jpeg", "image/png"),
                )
            }
            activity.startActivityForResult(intent, CODIGO_PETICION)
            enCurso = true
            ultimoResultado = null
            true
        } catch (_: Exception) {
            false
        }
    }

    /** Procesa el resultado y copia el archivo a la caché. Llamar desde MainActivity. */
    fun procesarResultado(context: Context, data: Intent?): Boolean {
        enCurso = false
        val uri: Uri = data?.data ?: return false
        return try {
            var nombre = "comprobante"
            context.contentResolver.query(uri, null, null, null, null)?.use { cursor ->
                val idx = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                if (idx >= 0 && cursor.moveToFirst()) {
                    nombre = cursor.getString(idx) ?: nombre
                }
            }
            val extension = nombre.substringAfterLast('.', "").lowercase()
            if (extension !in setOf("pdf", "jpg", "jpeg", "png")) return false
            val destino = File(context.cacheDir, "comprobante_${System.currentTimeMillis()}.$extension")
            context.contentResolver.openInputStream(uri)?.use { entrada ->
                destino.outputStream().use { salida -> entrada.copyTo(salida) }
            } ?: return false
            if (destino.length() > 5L * 1024L * 1024L) {
                destino.delete()
                return false
            }
            ultimoResultado = mapOf(
                "ruta" to destino.absolutePath,
                "nombre" to nombre,
            )
            true
        } catch (_: Exception) {
            false
        }
    }
}
