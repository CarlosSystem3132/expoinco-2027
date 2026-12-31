"use strict";
var _a;
Object.defineProperty(exports, "__esModule", { value: true });
exports.api = exports.ErrorApi = void 0;
exports.descargarConSesion = descargarConSesion;
// Cliente HTTP del panel. La URL base viene de PUBLIC_API_URL (T16). Errores con la forma
// {codigo, mensaje, detalles} de docs/06 (T10); 401 dispara una renovación por cookie httpOnly.
const auth_1 = require("./auth");
const BASE = (_a = import.meta.env.PUBLIC_API_URL) !== null && _a !== void 0 ? _a : 'http://localhost:8000';
class ErrorApi extends Error {
    constructor(status, codigo, mensaje, detalles) {
        super(mensaje);
        this.status = status;
        this.codigo = codigo;
        this.detalles = detalles;
    }
}
exports.ErrorApi = ErrorApi;
async function ejecutar(ruta, opciones = {}) {
    var _a, _b, _c, _d, _e, _f;
    const token = (0, auth_1.asegurarToken)();
    const cabeceras = { ...((_a = opciones.cabeceras) !== null && _a !== void 0 ? _a : {}) };
    if (token)
        cabeceras['Authorization'] = `Bearer ${token}`;
    if (opciones.cuerpo !== undefined)
        cabeceras['Content-Type'] = 'application/json';
    const respuesta = await fetch(`${BASE}${ruta}`, {
        method: (_b = opciones.metodo) !== null && _b !== void 0 ? _b : 'GET',
        headers: cabeceras,
        body: (_c = opciones.formData) !== null && _c !== void 0 ? _c : (opciones.cuerpo !== undefined ? JSON.stringify(opciones.cuerpo) : undefined),
        credentials: 'include', // cookie httpOnly del token de renovación (docs/06)
    });
    if (respuesta.status === 401 && !opciones.reintento) {
        // El access token venció: una renovación con la cookie y un único reintento.
        const renovado = await (0, auth_1.renovarSesion)();
        if (renovado) {
            return ejecutar(ruta, { ...opciones, reintento: true });
        }
        (0, auth_1.cerrarSesionLocal)();
        throw new ErrorApi(401, 'sesion_expirada', 'La sesión expiró. Inicie sesión de nuevo.', null);
    }
    if (respuesta.status === 204) {
        return undefined;
    }
    let datos = null;
    try {
        datos = await respuesta.json();
    }
    catch {
        datos = null;
    }
    if (!respuesta.ok) {
        const error = (datos !== null && datos !== void 0 ? datos : {});
        throw new ErrorApi(respuesta.status, (_d = error.codigo) !== null && _d !== void 0 ? _d : 'error', (_e = error.mensaje) !== null && _e !== void 0 ? _e : 'Ocurrió un error inesperado.', (_f = error.detalles) !== null && _f !== void 0 ? _f : null);
    }
    return datos;
}
exports.api = {
    get: (ruta) => ejecutar(ruta),
    post: (ruta, cuerpo, cabeceras) => ejecutar(ruta, { metodo: 'POST', cuerpo, cabeceras }),
    patch: (ruta, cuerpo) => ejecutar(ruta, { metodo: 'PATCH', cuerpo }),
    put: (ruta, cuerpo) => ejecutar(ruta, { metodo: 'PUT', cuerpo }),
    delete: (ruta) => ejecutar(ruta, { metodo: 'DELETE' }),
    subir: (ruta, formData) => ejecutar(ruta, { metodo: 'POST', formData }),
    base: BASE,
};
/** Descarga un archivo privado de la API con la sesión (vista previa de QR, descargas). */
async function descargarConSesion(ruta) {
    const token = (0, auth_1.asegurarToken)();
    const respuesta = await fetch(`${BASE}${ruta}`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        credentials: 'include',
    });
    if (!respuesta.ok) {
        throw new ErrorApi(respuesta.status, 'descarga_fallida', 'No se pudo descargar el archivo.', null);
    }
    return respuesta.blob();
}
