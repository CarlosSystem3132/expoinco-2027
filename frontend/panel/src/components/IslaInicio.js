"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.default = IslaInicio;
const jsx_runtime_1 = require("react/jsx-runtime");
// Inicio (docs/03 §1 «Inicio», RF-01): stands por estado, ventas y anticipos, embudo de
// seguimiento, carga por ejecutivo con metas y las cinco alertas con contador. El clic en
// una alerta abre el recurso en el panel.
const react_1 = require("react");
const api_1 = require("../lib/api");
const PanelShell_1 = __importDefault(require("./PanelShell"));
const ui_1 = require("./ui");
const NOMBRE_ALERTA = {
    venta_nueva: 'Venta nueva (24 h)',
    tarea_automatica_atrasada: 'Tarea automática atrasada',
    cuenta_envio_con_error: 'Cuenta de envío con error',
    cuota_vencida: 'Cuota vencida',
    empresa_sin_asignar: 'Empresa sin asignar',
};
// El recurso que devuelve la API se traduce a la ruta del panel (docs/03: «el clic abre
// el recurso»).
function rutaDeAlerta(recurso) {
    var _a;
    if (recurso.startsWith('empresas'))
        return `/empresas?${(_a = recurso.split('?')[1]) !== null && _a !== void 0 ? _a : ''}`;
    if (recurso === 'operaciones')
        return '/operaciones';
    if (recurso === 'envios')
        return '/envios';
    if (recurso === 'cuenta-correo')
        return '/envios';
    return '/inicio';
}
function IslaInicio() {
    const [datos, setDatos] = (0, react_1.useState)(null);
    const [error, setError] = (0, react_1.useState)(null);
    const cargar = (0, react_1.useCallback)(async () => {
        try {
            setDatos(await api_1.api.get('/v1/admin/inicio'));
            setError(null);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }, []);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    return ((0, jsx_runtime_1.jsxs)(PanelShell_1.default, { activo: "/inicio", children: [(0, jsx_runtime_1.jsxs)("div", { className: "encabezado-pagina", children: [(0, jsx_runtime_1.jsx)("h1", { children: "Inicio" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: cargar, children: "Actualizar" })] }), error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, datos === null ? ((0, jsx_runtime_1.jsx)(ui_1.Cargando, {})) : ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Alertas" }), (0, jsx_runtime_1.jsx)("div", { className: "fila-acciones", children: datos.alertas.map((alerta) => {
                                    var _a;
                                    return ((0, jsx_runtime_1.jsx)("a", { href: rutaDeAlerta(alerta.recurso), style: { textDecoration: 'none' }, children: (0, jsx_runtime_1.jsxs)(ui_1.Insignia, { color: alerta.contador > 0 ? 'roja' : 'gris', children: [(_a = NOMBRE_ALERTA[alerta.tipo]) !== null && _a !== void 0 ? _a : alerta.tipo, ": ", alerta.contador] }) }, alerta.tipo));
                                }) })] }), (0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Stands" }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla", children: [(0, jsx_runtime_1.jsx)(Indicador, { etiqueta: "Total habilitados", valor: String(datos.stands.total) }), (0, jsx_runtime_1.jsx)(Indicador, { etiqueta: "Disponibles", valor: String(datos.stands.disponibles) }), (0, jsx_runtime_1.jsx)(Indicador, { etiqueta: "Bloqueados", valor: String(datos.stands.bloqueados) }), (0, jsx_runtime_1.jsx)(Indicador, { etiqueta: "En negociaci\u00F3n", valor: String(datos.stands.en_negociacion) }), (0, jsx_runtime_1.jsx)(Indicador, { etiqueta: "Reservados", valor: String(datos.stands.reservados) }), (0, jsx_runtime_1.jsx)(Indicador, { etiqueta: "Vendidos", valor: String(datos.stands.vendidos) }), (0, jsx_runtime_1.jsx)(Indicador, { etiqueta: "Ocupaci\u00F3n", valor: `${datos.stands.ocupacion_pct} %` }), (0, jsx_runtime_1.jsx)(Indicador, { etiqueta: "% vendidos", valor: `${datos.stands.porcentaje_vendidos} %` })] })] }), (0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Ventas y anticipos" }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla", children: [(0, jsx_runtime_1.jsx)(Indicador, { etiqueta: "N\u00FAmero de ventas", valor: String(datos.ventas.numero) }), (0, jsx_runtime_1.jsx)(Indicador, { etiqueta: "Monto total vendido", valor: (0, ui_1.dinero)(datos.ventas.monto_total) }), (0, jsx_runtime_1.jsx)(Indicador, { etiqueta: "Anticipos cobrados", valor: (0, ui_1.dinero)(datos.ventas.anticipos_cobrados) })] })] }), (0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Embudo de seguimiento" }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla", children: [(0, jsx_runtime_1.jsx)(Indicador, { etiqueta: "Sin seguimiento", valor: String(datos.embudo_seguimiento.sin_seguimiento) }), (0, jsx_runtime_1.jsx)(Indicador, { etiqueta: "Con seguimiento", valor: String(datos.embudo_seguimiento.con_seguimiento) }), (0, jsx_runtime_1.jsx)(Indicador, { etiqueta: "En negociaci\u00F3n", valor: String(datos.embudo_seguimiento.en_negociacion) }), (0, jsx_runtime_1.jsx)(Indicador, { etiqueta: "Reservadas", valor: String(datos.embudo_seguimiento.reservadas) }), (0, jsx_runtime_1.jsx)(Indicador, { etiqueta: "Vendidas", valor: String(datos.embudo_seguimiento.vendidas) })] })] }), (0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Carga por ejecutivo" }), datos.carga_por_ejecutivo.length === 0 ? ((0, jsx_runtime_1.jsx)("p", { className: "tenue", children: "Sin ejecutivos activos." })) : ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "Ejecutivo" }), (0, jsx_runtime_1.jsx)("th", { children: "Empresas activas" }), (0, jsx_runtime_1.jsx)("th", { children: "Ventas cerradas" }), (0, jsx_runtime_1.jsx)("th", { children: "Monto vendido" }), (0, jsx_runtime_1.jsx)("th", { children: "Meta de ventas" }), (0, jsx_runtime_1.jsx)("th", { children: "Meta de monto" })] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: datos.carga_por_ejecutivo.map((fila) => {
                                                var _a;
                                                return ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("td", { children: fila.nombre }), (0, jsx_runtime_1.jsx)("td", { children: fila.empresas_activas }), (0, jsx_runtime_1.jsx)("td", { children: fila.ventas_cerradas }), (0, jsx_runtime_1.jsx)("td", { children: (0, ui_1.dinero)(fila.monto_vendido) }), (0, jsx_runtime_1.jsxs)("td", { children: [(_a = fila.meta_ventas) !== null && _a !== void 0 ? _a : '—', fila.meta_ventas !== null && fila.ventas_cerradas >= fila.meta_ventas ? ((0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: "verde", children: "Cumplida" })) : null] }), (0, jsx_runtime_1.jsx)("td", { children: fila.meta_monto ? (0, ui_1.dinero)(fila.meta_monto) : '—' })] }, fila.ejecutivo_id));
                                            }) })] }) }))] })] }))] }));
}
function Indicador(props) {
    return ((0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: props.etiqueta }), (0, jsx_runtime_1.jsx)("div", { style: { fontSize: '1.4rem', fontWeight: 700 }, children: props.valor })] }));
}
