"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.Campo = Campo;
exports.Aviso = Aviso;
exports.Insignia = Insignia;
exports.Cargando = Cargando;
exports.Modal = Modal;
exports.mensajeDeError = mensajeDeError;
exports.dinero = dinero;
exports.fechaHora = fechaHora;
const jsx_runtime_1 = require("react/jsx-runtime");
function Campo(props) {
    return ((0, jsx_runtime_1.jsxs)("div", { className: "campo", children: [(0, jsx_runtime_1.jsx)("label", { children: props.etiqueta }), props.children, props.ayuda ? (0, jsx_runtime_1.jsx)("span", { className: "ayuda", children: props.ayuda }) : null] }));
}
function Aviso(props) {
    return (0, jsx_runtime_1.jsx)("div", { className: `aviso ${props.tipo}`, children: props.children });
}
function Insignia(props) {
    return (0, jsx_runtime_1.jsx)("span", { className: `insignia ${props.color}`, children: props.children });
}
function Cargando(props) {
    var _a;
    return (0, jsx_runtime_1.jsx)("p", { className: "cargando", children: (_a = props.texto) !== null && _a !== void 0 ? _a : 'Cargando…' });
}
function Modal(props) {
    return ((0, jsx_runtime_1.jsx)("div", { className: "modal-fondo", onClick: props.onCerrar, children: (0, jsx_runtime_1.jsxs)("div", { className: "modal-caja", onClick: (e) => e.stopPropagation(), children: [(0, jsx_runtime_1.jsx)("h2", { children: props.titulo }), props.children] }) }));
}
/** Muestra el mensaje de un ErrorApi o de un error cualquiera. */
function mensajeDeError(error) {
    if (error instanceof Error)
        return error.message;
    return 'Ocurrió un error inesperado.';
}
/** Formato de dinero: decimal con dos decimales y moneda al final (T5). */
function dinero(valor) {
    const numero = typeof valor === 'string' ? Number(valor) : valor;
    if (Number.isNaN(numero))
        return String(valor);
    return `${numero.toFixed(2)} USD`;
}
function fechaHora(iso) {
    if (!iso)
        return '—';
    try {
        return new Date(iso).toLocaleString('es-BO', {
            dateStyle: 'short',
            timeStyle: 'short',
            timeZone: 'America/La_Paz', // presentación en La Paz (T6)
        });
    }
    catch {
        return iso;
    }
}
