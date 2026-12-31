"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.default = IslaAuditoria;
const jsx_runtime_1 = require("react/jsx-runtime");
// Auditoría (docs/03 §1 «Auditoría», RF-12): fecha, usuario, acción, entidad y detalle, con
// filtros y exportación CSV. Solo lectura: no existe ninguna ruta que la modifique.
const react_1 = require("react");
const api_1 = require("../lib/api");
const PanelShell_1 = __importDefault(require("./PanelShell"));
const ui_1 = require("./ui");
function IslaAuditoria() {
    var _a, _b;
    const [registros, setRegistros] = (0, react_1.useState)(null);
    const [error, setError] = (0, react_1.useState)(null);
    const [exito, setExito] = (0, react_1.useState)(null);
    const [filtroEntidad, setFiltroEntidad] = (0, react_1.useState)('');
    const [filtroAccion, setFiltroAccion] = (0, react_1.useState)('');
    const [desde, setDesde] = (0, react_1.useState)('');
    const [hasta, setHasta] = (0, react_1.useState)('');
    const [viendo, setViendo] = (0, react_1.useState)(null);
    const [desplazamiento, setDesplazamiento] = (0, react_1.useState)(0);
    const cargar = (0, react_1.useCallback)(async () => {
        try {
            const parametros = new URLSearchParams();
            if (filtroEntidad)
                parametros.set('entidad', filtroEntidad);
            if (filtroAccion)
                parametros.set('accion', filtroAccion);
            if (desde)
                parametros.set('desde', `${desde}T00:00:00`);
            if (hasta)
                parametros.set('hasta', `${hasta}T23:59:59`);
            parametros.set('limite', '100');
            parametros.set('desplazamiento', String(desplazamiento));
            setRegistros(await api_1.api.get(`/v1/admin/auditoria?${parametros.toString()}`));
            setError(null);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }, [filtroEntidad, filtroAccion, desde, hasta, desplazamiento]);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    async function exportar() {
        try {
            const parametros = new URLSearchParams();
            if (filtroEntidad)
                parametros.set('entidad', filtroEntidad);
            if (desde)
                parametros.set('desde', `${desde}T00:00:00`);
            if (hasta)
                parametros.set('hasta', `${hasta}T23:59:59`);
            const blob = await (0, api_1.descargarConSesion)(`/v1/admin/auditoria/exportar?${parametros.toString()}`);
            const url = URL.createObjectURL(blob);
            const enlace = document.createElement('a');
            enlace.href = url;
            enlace.download = 'auditoria.csv';
            enlace.click();
            URL.revokeObjectURL(url);
            setExito('Auditoría exportada a CSV.');
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    return ((0, jsx_runtime_1.jsxs)(PanelShell_1.default, { activo: "/auditoria", children: [(0, jsx_runtime_1.jsxs)("div", { className: "encabezado-pagina", children: [(0, jsx_runtime_1.jsx)("h1", { children: "Auditor\u00EDa" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: exportar, children: "Exportar CSV" })] }), error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, exito ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "exito", children: exito }) : null, (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "Solo lectura: la auditor\u00EDa no se edita ni se borra desde la API (docs/03, RF-12). Toda acci\u00F3n de los agentes y del panel queda registrada aqu\u00ED." }), (0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", style: { marginBottom: '1rem' }, children: [(0, jsx_runtime_1.jsx)("input", { placeholder: "Entidad (empresa, pago, stand\u2026)", value: filtroEntidad, onChange: (e) => {
                                    setDesplazamiento(0);
                                    setFiltroEntidad(e.target.value.trim());
                                } }), (0, jsx_runtime_1.jsx)("input", { placeholder: "Acci\u00F3n (crear_empresa, anular_pago\u2026)", value: filtroAccion, onChange: (e) => {
                                    setDesplazamiento(0);
                                    setFiltroAccion(e.target.value.trim());
                                } }), (0, jsx_runtime_1.jsx)("label", { className: "tenue", children: "Desde" }), (0, jsx_runtime_1.jsx)("input", { type: "date", value: desde, onChange: (e) => { setDesplazamiento(0); setDesde(e.target.value); } }), (0, jsx_runtime_1.jsx)("label", { className: "tenue", children: "Hasta" }), (0, jsx_runtime_1.jsx)("input", { type: "date", value: hasta, onChange: (e) => { setDesplazamiento(0); setHasta(e.target.value); } })] }), registros === null ? ((0, jsx_runtime_1.jsx)(ui_1.Cargando, {})) : registros.length === 0 ? ((0, jsx_runtime_1.jsx)("p", { className: "tenue", children: "No hay registros con esos filtros." })) : ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "Fecha" }), (0, jsx_runtime_1.jsx)("th", { children: "Usuario" }), (0, jsx_runtime_1.jsx)("th", { children: "Acci\u00F3n" }), (0, jsx_runtime_1.jsx)("th", { children: "Entidad" }), (0, jsx_runtime_1.jsx)("th", { children: "Motivo" }), (0, jsx_runtime_1.jsx)("th", {})] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: registros.map((registro) => {
                                                var _a, _b;
                                                return ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("td", { children: (0, ui_1.fechaHora)(registro.fecha) }), (0, jsx_runtime_1.jsx)("td", { children: (_a = registro.actor) !== null && _a !== void 0 ? _a : 'sistema' }), (0, jsx_runtime_1.jsx)("td", { className: "mono", children: registro.accion }), (0, jsx_runtime_1.jsxs)("td", { children: [registro.entidad, registro.entidad_id ? ((0, jsx_runtime_1.jsxs)("span", { className: "tenue", children: [" \u00B7 ", registro.entidad_id.slice(0, 8)] })) : null] }), (0, jsx_runtime_1.jsx)("td", { className: "tenue", children: (_b = registro.motivo) !== null && _b !== void 0 ? _b : '—' }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => setViendo(registro), children: "Detalle" }) })] }, registro.id));
                                            }) })] }) }), (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", style: { marginTop: '0.8rem' }, children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", disabled: desplazamiento === 0, onClick: () => setDesplazamiento(Math.max(0, desplazamiento - 100)), children: "M\u00E1s recientes" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", disabled: registros.length < 100, onClick: () => setDesplazamiento(desplazamiento + 100), children: "Anteriores" }), (0, jsx_runtime_1.jsxs)("span", { className: "tenue", children: ["Desde el registro ", desplazamiento + 1] })] })] }))] }), viendo ? ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: `Detalle · ${viendo.accion}`, onCerrar: () => setViendo(null), children: [(0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Fecha" }), (0, ui_1.fechaHora)(viendo.fecha)] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Usuario" }), (_a = viendo.actor) !== null && _a !== void 0 ? _a : 'sistema'] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Entidad" }), viendo.entidad, " ", viendo.entidad_id ? `· ${viendo.entidad_id}` : ''] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Motivo" }), (_b = viendo.motivo) !== null && _b !== void 0 ? _b : '—'] })] }), viendo.antes ? ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsx)("h3", { children: "Antes" }), (0, jsx_runtime_1.jsx)("pre", { className: "mono", style: { whiteSpace: 'pre-wrap' }, children: formatear(viendo.antes) })] })) : null, viendo.despues ? ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsx)("h3", { children: "Despu\u00E9s" }), (0, jsx_runtime_1.jsx)("pre", { className: "mono", style: { whiteSpace: 'pre-wrap' }, children: formatear(viendo.despues) })] })) : null, (0, jsx_runtime_1.jsx)("div", { className: "modal-acciones", children: (0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: () => setViendo(null), children: "Cerrar" }) })] })) : null] }));
}
function formatear(texto) {
    try {
        return JSON.stringify(JSON.parse(texto), null, 2);
    }
    catch {
        return texto;
    }
}
