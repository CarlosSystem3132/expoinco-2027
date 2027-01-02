package com.replyflow.wa_replyflow

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/**
 * Almacenamiento seguro de secretos en el dispositivo (RNF-04, docs/04 «SQLite en la app»):
 * las claves de IA del ejecutivo se cifran con una clave AES/GCM custodiada por
 * Android Keystore y el cifrado se guarda en SharedPreferences privadas de la app.
 *
 * Las claves NUNCA se escriben en SQLite, ni se sincronizan, ni llegan a la API.
 */
object AlmacenSeguro {

    private const val ANDROID_KEYSTORE = "AndroidKeyStore"
    private const val ALIAS = "expoinco_claves_ia"
    private const val PREFS = "expoinco_secretos"
    private const val TRANSFORMACION = "AES/GCM/NoPadding"

    private fun claveMaestra(): SecretKey {
        val keyStore = KeyStore.getInstance(ANDROID_KEYSTORE).apply { load(null) }
        val existente = keyStore.getEntry(ALIAS, null) as? KeyStore.SecretKeyEntry
        if (existente != null) return existente.secretKey

        val generador = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, ANDROID_KEYSTORE)
        val spec = KeyGenParameterSpec.Builder(
            ALIAS,
            KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT,
        )
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setUserAuthenticationRequired(false)
            .build()
        generador.init(spec)
        return generador.generateKey()
    }

    fun guardar(context: Context, nombre: String, valor: String): Boolean {
        return try {
            val cipher = Cipher.getInstance(TRANSFORMACION)
            cipher.init(Cipher.ENCRYPT_MODE, claveMaestra())
            val cifrado = cipher.doFinal(valor.toByteArray(Charsets.UTF_8))
            val paquete = cipher.iv + cifrado
            prefs(context).edit()
                .putString(nombre, Base64.encodeToString(paquete, Base64.NO_WRAP))
                .apply()
            true
        } catch (_: Exception) {
            false
        }
    }

    fun leer(context: Context, nombre: String): String? {
        return try {
            val b64 = prefs(context).getString(nombre, null) ?: return null
            val paquete = Base64.decode(b64, Base64.NO_WRAP)
            if (paquete.size <= 12) return null
            val iv = paquete.copyOfRange(0, 12)
            val cifrado = paquete.copyOfRange(12, paquete.size)
            val cipher = Cipher.getInstance(TRANSFORMACION)
            cipher.init(Cipher.DECRYPT_MODE, claveMaestra(), GCMParameterSpec(128, iv))
            String(cipher.doFinal(cifrado), Charsets.UTF_8)
        } catch (_: Exception) {
            null
        }
    }

    fun borrar(context: Context, nombre: String): Boolean {
        prefs(context).edit().remove(nombre).apply()
        return true
    }

    private fun prefs(context: Context) =
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
}
