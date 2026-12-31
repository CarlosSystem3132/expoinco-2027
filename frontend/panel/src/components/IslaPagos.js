"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.default = IslaPagos;
const jsx_runtime_1 = require("react/jsx-runtime");
// Pagos (docs/10 W2, RF-45 y RF-46): bandeja de conciliación. Reúne los pagos de todas
// las operaciones vigentes para conciliar, observar, anular y registrar devoluciones
// desde una sola pantalla, con el número de transacción único como control.
const react_1 = require("react");
const api_1 = require("../lib/api");
const PanelShell_1 = __importDefault(require("./PanelShell"));
const ui_1 = require("./ui");
function IslaPagos() {
    const [filas, setFilas] = (0, react_1.useState)(null);
    const [empresas, setEmpresas] = (0, react_1.useState)({});
    const [error, setError] = (0, react_1.useState)(null);
    const [exito, setExito] = (0, react_1.useState)(null);
    const [filtro, setFiltro] = (0, react_1.useState)('pendientes');
    const [observando, setObservando] = (0, react_1.useState)(null);
    const [anulando, setAnulando] = (0, react_1.useState)(null);
    const [devolviendo, setDevolviendo] = (0, react_1.useState)(null);
    const cargar = (0, react_1.useCallback)(async () => {
        try {
            const [operaciones, listaEmpresas] = await Promise.all([
                api_1.api.get('/v1/operaciones?incluir_cerradas=true'),
                api_1.api.get('/v1/empresas?limite=300'),
            ]);
            const nombres = {};
            for (const e of listaEmpresas)
                nombres[e.id] = e.razon_social;
            setEmpresas(nombres);
            const todas = [];
            for (const operacion of operaciones) {
                const pagos = await api_1.api.get(`/v1/operaciones/${operacion.id}/pagos`);
                for (const pago of pagos)
                    todas.push({ pago, operacion });
            }
            todas.sort((a, b) => (a.pago.fecha < b.pago.fecha ? 1 : -1));
            setFilas(todas);
            setError(null);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }, []);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    const visibles = (0, react_1.useMemo)(() => {
        if (!filas)
            return [];
        if (filtro === 'anulados')
            return filas.filter((f) => f.pago.anulado);
        if (filtro === 'pendientes')
            return filas.filter((f) => !f.pago.anulado && f.pago.conciliacion === 'pendiente');
        return filas;
    }, [filas, filtro]);
    async function conciliar(fila) {
        try {
            await api_1.api.post(`/v1/admin/pagos/${fila.pago.id}/conciliar`, { accion: 'conciliado' });
            setExito(`Pago ${fila.pago.numero_transaccion} conciliado.`);
            cargar();
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    const pendientes = (filas !== null && filas !== void 0 ? filas : []).filter((f) => !f.pago.anulado && f.pago.conciliacion === 'pendiente').length;
    return ((0, jsx_runtime_1.jsxs)(PanelShell_1.default, { activo: "/pagos", children: [(0, jsx_runtime_1.jsxs)("div", { className: "encabezado-pagina", children: [(0, jsx_runtime_1.jsx)("h1", { children: "Pagos y conciliaci\u00F3n" }), (0, jsx_runtime_1.jsxs)("span", { className: "tenue", children: [pendientes, " por conciliar \u00B7 solo el Admin concilia, anula y devuelve (RF-45, RF-46)"] })] }), error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, exito ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "exito", children: exito }) : null, (0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)("div", { className: "fila-acciones", style: { marginBottom: '1rem' }, children: (0, jsx_runtime_1.jsxs)("select", { value: filtro, onChange: (e) => setFiltro(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "pendientes", children: "Pendientes de conciliaci\u00F3n" }), (0, jsx_runtime_1.jsx)("option", { value: "todos", children: "Todos" }), (0, jsx_runtime_1.jsx)("option", { value: "anulados", children: "Anulados" })] }) }), filas === null ? ((0, jsx_runtime_1.jsx)(ui_1.Cargando, {})) : visibles.length === 0 ? ((0, jsx_runtime_1.jsx)("p", { className: "tenue", children: "No hay pagos en esta vista." })) : ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "Fecha" }), (0, jsx_runtime_1.jsx)("th", { children: "Operaci\u00F3n" }), (0, jsx_runtime_1.jsx)("th", { children: "Empresa" }), (0, jsx_runtime_1.jsx)("th", { children: "Monto" }), (0, jsx_runtime_1.jsx)("th", { children: "Transacci\u00F3n" }), (0, jsx_runtime_1.jsx)("th", { children: "Conciliaci\u00F3n" }), (0, jsx_runtime_1.jsx)("th", { children: "Acciones" })] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: visibles.map((fila) => {
                                        var _a, _b;
                                        return ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("td", { children: (0, ui_1.fechaHora)(fila.pago.fecha) }), (0, jsx_runtime_1.jsx)("td", { className: "mono", children: fila.operacion.codigo }), (0, jsx_runtime_1.jsx)("td", { children: (_a = empresas[fila.operacion.empresa_id]) !== null && _a !== void 0 ? _a : '—' }), (0, jsx_runtime_1.jsxs)("td", { children: [(0, ui_1.dinero)(fila.pago.monto_usd), fila.pago.moneda_recibida !== 'USD' ? ((0, jsx_runtime_1.jsxs)("div", { className: "tenue", children: [fila.pago.monto_recibido, " ", fila.pago.moneda_recibida, " \u00B7 TC", ' ', fila.pago.tipo_cambio] })) : null, fila.pago.devolucion ? ((0, jsx_runtime_1.jsxs)("div", { className: "tenue", children: ["Devoluci\u00F3n ", (0, ui_1.dinero)(fila.pago.devolucion)] })) : null] }), (0, jsx_runtime_1.jsx)("td", { className: "mono", children: fila.pago.numero_transaccion }), (0, jsx_runtime_1.jsx)("td", { children: fila.pago.anulado ? ((0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: "roja", children: "Anulado" })) : ((0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: fila.pago.conciliacion === 'conciliado'
                                                            ? 'verde'
                                                            : fila.pago.conciliacion === 'observado'
                                                                ? 'roja'
                                                                : 'dorada', children: fila.pago.conciliacion })) }), (0, jsx_runtime_1.jsx)("td", { children: !fila.pago.anulado ? ((0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", children: [fila.pago.conciliacion !== 'conciliado' ? ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsx)("button", { className: "boton pequeno", onClick: () => conciliar(fila), children: "Conciliar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => setObservando(fila), children: "Observar" })] })) : null, (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => setAnulando(fila), children: "Anular" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => setDevolviendo(fila), children: "Devoluci\u00F3n" })] })) : ((0, jsx_runtime_1.jsx)("span", { className: "tenue", children: (_b = fila.pago.motivo_anulacion) !== null && _b !== void 0 ? _b : '—' })) })] }, fila.pago.id));
                                    }) })] }) }))] }), observando ? ((0, jsx_runtime_1.jsx)(ModalObservar, { fila: observando, onCerrar: () => setObservando(null), onListado: (mensaje) => {
                    setObservando(null);
                    setExito(mensaje);
                    cargar();
                } })) : null, anulando ? ((0, jsx_runtime_1.jsx)(ModalAnular, { fila: anulando, onCerrar: () => setAnulando(null), onListado: (mensaje) => {
                    setAnulando(null);
                    setExito(mensaje);
                    cargar();
                } })) : null, devolviendo ? ((0, jsx_runtime_1.jsx)(ModalDevolver, { fila: devolviendo, onCerrar: () => setDevolviendo(null), onListado: (mensaje) => {
                    setDevolviendo(null);
                    setExito(mensaje);
                    cargar();
                } })) : null] }));
}
function ModalObservar(props) {
    const [motivo, setMotivo] = (0, react_1.useState)('');
    const [error, setError] = (0, react_1.useState)(null);
    async function guardar() {
        setError(null);
        try {
            await api_1.api.post(`/v1/admin/pagos/${props.fila.pago.id}/conciliar`, {
                accion: 'observado',
                motivo,
            });
            props.onListado('Pago observado; queda registrado el motivo.');
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: `Observar pago ${props.fila.pago.numero_transaccion}`, onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Motivo de la observaci\u00F3n*", children: (0, jsx_runtime_1.jsx)("input", { value: motivo, onChange: (e) => setMotivo(e.target.value), maxLength: 400 }) }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cancelar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: guardar, disabled: !motivo.trim(), children: "Observar" })] })] }));
}
function ModalAnular(props) {
    const [motivo, setMotivo] = (0, react_1.useState)('');
    const [error, setError] = (0, react_1.useState)(null);
    async function guardar() {
        setError(null);
        try {
            await api_1.api.post(`/v1/admin/pagos/${props.fila.pago.id}/anular`, { motivo });
            props.onListado('Pago anulado; el estado del stand se recalculó con los pagos válidos.');
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: `Anular pago ${props.fila.pago.numero_transaccion}`, onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "Anulaci\u00F3n solo por el Admin, con motivo y auditor\u00EDa (RF-45). Si la venta qued\u00F3 sin pagos v\u00E1lidos, el stand retrocede de fase seg\u00FAn docs/07." }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Motivo*", children: (0, jsx_runtime_1.jsx)("input", { value: motivo, onChange: (e) => setMotivo(e.target.value), maxLength: 400 }) }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cancelar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton peligro", onClick: guardar, disabled: !motivo.trim(), children: "Anular pago" })] })] }));
}
function ModalDevolver(props) {
    const [monto, setMonto] = (0, react_1.useState)('');
    const [motivo, setMotivo] = (0, react_1.useState)('');
    const [error, setError] = (0, react_1.useState)(null);
    async function guardar() {
        setError(null);
        try {
            await api_1.api.post(`/v1/admin/pagos/${props.fila.pago.id}/devolucion`, { monto, motivo });
            props.onListado('Devolución registrada.');
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: `Devolución · pago ${props.fila.pago.numero_transaccion}`, onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, (0, jsx_runtime_1.jsxs)(ui_1.Aviso, { tipo: "info", children: ["Pago de ", (0, ui_1.dinero)(props.fila.pago.monto_usd), "."] }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Monto (USD)*", children: (0, jsx_runtime_1.jsx)("input", { value: monto, onChange: (e) => setMonto(e.target.value), inputMode: "decimal" }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Motivo*", children: (0, jsx_runtime_1.jsx)("input", { value: motivo, onChange: (e) => setMotivo(e.target.value), maxLength: 400 }) }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cancelar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton peligro", onClick: guardar, disabled: !monto || !motivo.trim(), children: "Registrar devoluci\u00F3n" })] })] }));
}
