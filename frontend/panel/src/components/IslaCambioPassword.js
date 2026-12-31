"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.default = IslaCambioPassword;
const jsx_runtime_1 = require("react/jsx-runtime");
// Cambio obligatorio de contraseña en el primer inicio (docs/11 §11.6). La API revoca
// todas las sesiones al cambiarla: después se inicia sesión de nuevo.
const react_1 = require("react");
const auth_1 = require("../lib/auth");
const ui_1 = require("./ui");
function IslaCambioPassword() {
    const [actual, setActual] = (0, react_1.useState)('');
    const [nueva, setNueva] = (0, react_1.useState)('');
    const [confirmacion, setConfirmacion] = (0, react_1.useState)('');
    const [error, setError] = (0, react_1.useState)(null);
    const [listo, setListo] = (0, react_1.useState)(false);
    const [enviando, setEnviando] = (0, react_1.useState)(false);
    async function guardar(evento) {
        evento.preventDefault();
        setError(null);
        if (nueva.length < 10) {
            setError('La contraseña nueva debe tener al menos 10 caracteres.');
            return;
        }
        if (nueva !== confirmacion) {
            setError('La confirmación no coincide con la contraseña nueva.');
            return;
        }
        setEnviando(true);
        try {
            await (0, auth_1.cambiarPassword)(actual, nueva);
            setListo(true);
            setTimeout(() => {
                window.location.href = '/login';
            }, 2500);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setEnviando(false);
        }
    }
    return ((0, jsx_runtime_1.jsx)("div", { className: "acceso-fondo", children: (0, jsx_runtime_1.jsxs)("div", { className: "acceso-tarjeta", children: [(0, jsx_runtime_1.jsxs)("div", { className: "marca", children: ["EXPO", (0, jsx_runtime_1.jsx)("span", { children: "INCO" })] }), (0, jsx_runtime_1.jsx)("div", { className: "submarca", children: "Cambio de contrase\u00F1a obligatorio" }), listo ? ((0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "exito", children: "Contrase\u00F1a actualizada. Por seguridad se cerraron todas las sesiones; lo llevo al inicio de sesi\u00F3n\u2026" })) : ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "Es su primer inicio de sesi\u00F3n con una contrase\u00F1a temporal. Defina una propia para continuar." }), error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, (0, jsx_runtime_1.jsxs)("form", { onSubmit: guardar, children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Contrase\u00F1a actual (la temporal)", children: (0, jsx_runtime_1.jsx)("input", { type: "password", value: actual, onChange: (e) => setActual(e.target.value), autoComplete: "current-password", required: true }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Contrase\u00F1a nueva", ayuda: "M\u00EDnimo 10 caracteres.", children: (0, jsx_runtime_1.jsx)("input", { type: "password", value: nueva, onChange: (e) => setNueva(e.target.value), autoComplete: "new-password", minLength: 10, required: true }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Confirmar contrase\u00F1a nueva", children: (0, jsx_runtime_1.jsx)("input", { type: "password", value: confirmacion, onChange: (e) => setConfirmacion(e.target.value), autoComplete: "new-password", minLength: 10, required: true }) }), (0, jsx_runtime_1.jsx)("button", { className: "boton", type: "submit", disabled: enviando, style: { width: '100%' }, children: enviando ? 'Guardando…' : 'Cambiar contraseña' })] })] }))] }) }));
}
