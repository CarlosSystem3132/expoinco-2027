"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.default = IslaLogin;
const jsx_runtime_1 = require("react/jsx-runtime");
// Acceso al panel: correo y contraseña (docs/03 §1, docs/06). Cambio obligatorio de
// contraseña en el primer inicio (docs/11 §11.6).
const react_1 = require("react");
const auth_1 = require("../lib/auth");
const ui_1 = require("./ui");
function IslaLogin() {
    const [correo, setCorreo] = (0, react_1.useState)('');
    const [password, setPassword] = (0, react_1.useState)('');
    const [error, setError] = (0, react_1.useState)(null);
    const [enviando, setEnviando] = (0, react_1.useState)(false);
    async function entrar(evento) {
        evento.preventDefault();
        setError(null);
        setEnviando(true);
        try {
            const usuario = await (0, auth_1.iniciarSesion)(correo.trim(), password);
            if (usuario.debe_cambiar_password) {
                window.location.href = '/cambiar-password';
            }
            else if (usuario.rol !== 'admin') {
                setError('Este panel es solo para el Administrador. Los ejecutivos usan su app.');
            }
            else {
                window.location.href = '/inventario';
            }
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setEnviando(false);
        }
    }
    return ((0, jsx_runtime_1.jsx)("div", { className: "acceso-fondo", children: (0, jsx_runtime_1.jsxs)("div", { className: "acceso-tarjeta", children: [(0, jsx_runtime_1.jsxs)("div", { className: "marca", children: ["EXPO", (0, jsx_runtime_1.jsx)("span", { children: "INCO" })] }), (0, jsx_runtime_1.jsx)("div", { className: "submarca", children: "Panel comercial \u00B7 Expo Inmobiliaria y Construcci\u00F3n \u00B7 EMC El Alto 2027" }), error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, (0, jsx_runtime_1.jsxs)("form", { onSubmit: entrar, children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Correo", children: (0, jsx_runtime_1.jsx)("input", { type: "email", value: correo, onChange: (e) => setCorreo(e.target.value), autoComplete: "username", required: true, placeholder: "admin@emc.com" }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Contrase\u00F1a", children: (0, jsx_runtime_1.jsx)("input", { type: "password", value: password, onChange: (e) => setPassword(e.target.value), autoComplete: "current-password", required: true }) }), (0, jsx_runtime_1.jsx)("button", { className: "boton", type: "submit", disabled: enviando, style: { width: '100%' }, children: enviando ? 'Entrando…' : 'Iniciar sesión' })] }), (0, jsx_runtime_1.jsx)("p", { className: "tenue", style: { marginTop: '1rem' }, children: "El acceso de los ejecutivos es desde su app. \u00BFProblemas? Escr\u00EDbase con el administrador del sistema." })] }) }));
}
