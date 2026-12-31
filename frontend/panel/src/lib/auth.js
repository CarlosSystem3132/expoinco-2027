"use strict";
var _a;
Object.defineProperty(exports, "__esModule", { value: true });
exports.suscribirSesion = suscribirSesion;
exports.usuarioActual = usuarioActual;
exports.asegurarToken = asegurarToken;
exports.cerrarSesionLocal = cerrarSesionLocal;
exports.iniciarSesion = iniciarSesion;
exports.renovarSesion = renovarSesion;
exports.asegurarSesion = asegurarSesion;
exports.cerrarSesion = cerrarSesion;
exports.cambiarPassword = cambiarPassword;
// Sesión del panel: access token solo en memoria, refresh en cookie httpOnly (docs/06, T17).
const api_1 = require("./api");
// El access token vive únicamente en memoria: nunca en localStorage ni cookies legibles.
let accessToken = null;
let usuario = null;
const BASE = (_a = import.meta.env.PUBLIC_API_URL) !== null && _a !== void 0 ? _a : 'http://localhost:8000';
const oyentes = new Set();
function suscribirSesion(oyente) {
    oyentes.add(oyente);
    return () => oyentes.delete(oyente);
}
function notificar() {
    for (const oyente of oyentes)
        oyente(usuario);
}
function usuarioActual() {
    return usuario;
}
function asegurarToken() {
    return accessToken;
}
function cerrarSesionLocal() {
    accessToken = null;
    usuario = null;
    notificar();
}
/** Inicia sesión. Devuelve el usuario; el refresh queda en la cookie httpOnly. */
async function iniciarSesion(correo, password) {
    var _a;
    const respuesta = await fetch(`${BASE}/v1/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ correo, password, dispositivo: 'panel-web' }),
        credentials: 'include',
    });
    const datos = await respuesta.json();
    if (!respuesta.ok) {
        throw new Error((_a = datos === null || datos === void 0 ? void 0 : datos.mensaje) !== null && _a !== void 0 ? _a : 'No se pudo iniciar sesión.');
    }
    const login = datos;
    accessToken = login.access_token;
    usuario = login.usuario;
    notificar();
    return login.usuario;
}
/** Renueva el access token usando la cookie httpOnly (sin exponer el refresh al JS). */
async function renovarSesion() {
    try {
        const respuesta = await fetch(`${BASE}/v1/auth/refresh`, {
            method: 'POST',
            credentials: 'include',
        });
        if (!respuesta.ok)
            return false;
        const datos = (await respuesta.json());
        accessToken = datos.access_token;
        return true;
    }
    catch {
        return false;
    }
}
/** Garantiza sesión al cargar una página del panel: renueva con la cookie si hace falta. */
async function asegurarSesion() {
    if (accessToken && usuario)
        return usuario;
    const renovado = await renovarSesion();
    if (!renovado) {
        cerrarSesionLocal();
        return null;
    }
    try {
        usuario = await api_1.api.get('/v1/auth/yo');
    }
    catch {
        cerrarSesionLocal();
        return null;
    }
    notificar();
    return usuario;
}
/** Cierra la sesión en la API (revoca el refresh) y limpia el estado local. */
async function cerrarSesion() {
    try {
        await fetch(`${BASE}/v1/auth/logout`, { method: 'POST', credentials: 'include' });
    }
    catch {
        // Sin red: la limpieza local sigue siendo correcta.
    }
    cerrarSesionLocal();
}
/** Cambio de contraseña (obligatorio en el primer inicio, docs/11 §11.6). La API revoca
 * todas las sesiones: hay que iniciar sesión de nuevo con la contraseña nueva. */
async function cambiarPassword(passwordActual, passwordNueva) {
    await api_1.api.post('/v1/auth/password', {
        password_actual: passwordActual,
        password_nueva: passwordNueva,
    });
    cerrarSesionLocal();
}
