"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.default = IslaReportes;
const jsx_runtime_1 = require("react/jsx-runtime");
// Reportes (docs/03 §1 «Reportes», RF-12): ocupación por sector, ventas y cobros, embudo y
// desempeño, todos exportables a CSV; y respaldos Excel con restauración (docs/03
// «Configuración · Respaldos», RF-11), disponibles también desde aquí por cercanía.
const react_1 = require("react");
const api_1 = require("../lib/api");
const PanelShell_1 = __importDefault(require("./PanelShell"));
const ui_1 = require("./ui");
function IslaReportes() {
    const [pestana, setPestana] = (0, react_1.useState)('ocupacion');
    const [error, setError] = (0, react_1.useState)(null);
    const [exito, setExito] = (0, react_1.useState)(null);
    return ((0, jsx_runtime_1.jsxs)(PanelShell_1.default, { activo: "/reportes", children: [(0, jsx_runtime_1.jsx)("div", { className: "encabezado-pagina", children: (0, jsx_runtime_1.jsx)("h1", { children: "Reportes" }) }), error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, exito ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "exito", children: exito }) : null, (0, jsx_runtime_1.jsxs)("div", { className: "pesta\u00F1as", children: [(0, jsx_runtime_1.jsx)("button", { className: pestana === 'ocupacion' ? 'activa' : '', onClick: () => setPestana('ocupacion'), children: "Ocupaci\u00F3n" }), (0, jsx_runtime_1.jsx)("button", { className: pestana === 'ventas' ? 'activa' : '', onClick: () => setPestana('ventas'), children: "Ventas y cobros" }), (0, jsx_runtime_1.jsx)("button", { className: pestana === 'embudo' ? 'activa' : '', onClick: () => setPestana('embudo'), children: "Embudo" }), (0, jsx_runtime_1.jsx)("button", { className: pestana === 'desempeno' ? 'activa' : '', onClick: () => setPestana('desempeno'), children: "Desempe\u00F1o" }), (0, jsx_runtime_1.jsx)("button", { className: pestana === 'respaldos' ? 'activa' : '', onClick: () => setPestana('respaldos'), children: "Respaldos" })] }), pestana === 'ocupacion' ? (0, jsx_runtime_1.jsx)(ReporteOcupacion, { onError: setError, onExito: setExito }) : null, pestana === 'ventas' ? (0, jsx_runtime_1.jsx)(ReporteVentas, { onError: setError, onExito: setExito }) : null, pestana === 'embudo' ? (0, jsx_runtime_1.jsx)(ReporteEmbudo, { onError: setError, onExito: setExito }) : null, pestana === 'desempeno' ? (0, jsx_runtime_1.jsx)(ReporteDesempeno, { onError: setError, onExito: setExito }) : null, pestana === 'respaldos' ? (0, jsx_runtime_1.jsx)(SeccionRespaldos, { onError: setError, onExito: setExito }) : null] }));
}
async function exportar(tipo, onError, onExito) {
    try {
        const blob = await (0, api_1.descargarConSesion)(`/v1/admin/reportes/${tipo}/exportar`);
        const url = URL.createObjectURL(blob);
        const enlace = document.createElement('a');
        enlace.href = url;
        enlace.download = `reporte-${tipo}.csv`;
        enlace.click();
        URL.revokeObjectURL(url);
        onExito(`Reporte ${tipo} exportado a CSV.`);
    }
    catch (e) {
        onError((0, ui_1.mensajeDeError)(e));
    }
}
function ReporteOcupacion(props) {
    const [datos, setDatos] = (0, react_1.useState)(null);
    (0, react_1.useEffect)(() => {
        api_1.api.get('/v1/admin/reportes/ocupacion').then(setDatos).catch((e) => props.onError((0, ui_1.mensajeDeError)(e)));
    }, []);
    if (!datos)
        return (0, jsx_runtime_1.jsx)(ui_1.Cargando, {});
    return ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsxs)("div", { className: "encabezado-pagina", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Ocupaci\u00F3n" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: () => exportar('ocupacion', props.onError, props.onExito), children: "Exportar CSV" })] }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla", style: { marginBottom: '1rem' }, children: [(0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Stands" }), (0, jsx_runtime_1.jsx)("strong", { children: datos.total_stands })] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Ocupados" }), (0, jsx_runtime_1.jsx)("strong", { children: datos.ocupados })] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Disponibles" }), (0, jsx_runtime_1.jsx)("strong", { children: datos.disponibles })] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Ocupaci\u00F3n" }), (0, jsx_runtime_1.jsxs)("strong", { children: [datos.ocupacion_pct, " %"] })] })] }), (0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "Sector" }), (0, jsx_runtime_1.jsx)("th", { children: "Total" }), (0, jsx_runtime_1.jsx)("th", { children: "Ocupados" }), (0, jsx_runtime_1.jsx)("th", { children: "Disponibles" })] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: datos.por_sector.map((s) => ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("td", { children: s.sector }), (0, jsx_runtime_1.jsx)("td", { children: s.total }), (0, jsx_runtime_1.jsx)("td", { children: s.ocupados }), (0, jsx_runtime_1.jsx)("td", { children: s.disponibles })] }, s.sector))) })] }) })] }));
}
function ReporteVentas(props) {
    const [datos, setDatos] = (0, react_1.useState)(null);
    (0, react_1.useEffect)(() => {
        api_1.api.get('/v1/admin/reportes/ventas').then(setDatos).catch((e) => props.onError((0, ui_1.mensajeDeError)(e)));
    }, []);
    if (!datos)
        return (0, jsx_runtime_1.jsx)(ui_1.Cargando, {});
    return ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsxs)("div", { className: "encabezado-pagina", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Ventas y cobros" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: () => exportar('ventas', props.onError, props.onExito), children: "Exportar CSV" })] }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla", style: { marginBottom: '1rem' }, children: [(0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Cobrado y conciliado" }), (0, jsx_runtime_1.jsx)("strong", { children: (0, ui_1.dinero)(datos.cobrado.conciliado) })] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Pendiente de conciliar" }), (0, jsx_runtime_1.jsx)("strong", { children: (0, ui_1.dinero)(datos.cobrado.pendiente_conciliar) })] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Observado" }), (0, jsx_runtime_1.jsx)("strong", { children: (0, ui_1.dinero)(datos.cobrado.observado) })] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Saldos por cobrar" }), (0, jsx_runtime_1.jsx)("strong", { children: (0, ui_1.dinero)(datos.saldos_por_cobrar) })] })] }), datos.ventas_por_mes.length === 0 ? ((0, jsx_runtime_1.jsx)("p", { className: "tenue", children: "Todav\u00EDa no hay ventas cerradas." })) : ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "Mes" }), (0, jsx_runtime_1.jsx)("th", { children: "Ventas" }), (0, jsx_runtime_1.jsx)("th", { children: "Monto" })] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: datos.ventas_por_mes.map((m) => ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("td", { children: m.mes }), (0, jsx_runtime_1.jsx)("td", { children: m.ventas }), (0, jsx_runtime_1.jsx)("td", { children: (0, ui_1.dinero)(m.monto) })] }, m.mes))) })] }) }))] }));
}
function ReporteEmbudo(props) {
    const [datos, setDatos] = (0, react_1.useState)(null);
    (0, react_1.useEffect)(() => {
        api_1.api.get('/v1/admin/reportes/embudo').then(setDatos).catch((e) => props.onError((0, ui_1.mensajeDeError)(e)));
    }, []);
    if (!datos)
        return (0, jsx_runtime_1.jsx)(ui_1.Cargando, {});
    const e = datos.embudo_seguimiento;
    return ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsxs)("div", { className: "encabezado-pagina", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Embudo de seguimiento" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: () => exportar('embudo', props.onError, props.onExito), children: "Exportar CSV" })] }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla", children: [(0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Sin seguimiento" }), (0, jsx_runtime_1.jsx)("strong", { children: e.sin_seguimiento })] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Con seguimiento" }), (0, jsx_runtime_1.jsx)("strong", { children: e.con_seguimiento })] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "En negociaci\u00F3n" }), (0, jsx_runtime_1.jsx)("strong", { children: e.en_negociacion })] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Reservadas" }), (0, jsx_runtime_1.jsx)("strong", { children: e.reservadas })] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Vendidas" }), (0, jsx_runtime_1.jsx)("strong", { children: e.vendidas })] })] })] }));
}
function ReporteDesempeno(props) {
    const [datos, setDatos] = (0, react_1.useState)(null);
    (0, react_1.useEffect)(() => {
        api_1.api.get('/v1/admin/reportes/desempeno').then(setDatos).catch((e) => props.onError((0, ui_1.mensajeDeError)(e)));
    }, []);
    if (!datos)
        return (0, jsx_runtime_1.jsx)(ui_1.Cargando, {});
    return ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsxs)("div", { className: "encabezado-pagina", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Desempe\u00F1o por ejecutivo" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: () => exportar('desempeno', props.onError, props.onExito), children: "Exportar CSV" })] }), datos.carga_por_ejecutivo.length === 0 ? ((0, jsx_runtime_1.jsx)("p", { className: "tenue", children: "Sin ejecutivos activos." })) : ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "Ejecutivo" }), (0, jsx_runtime_1.jsx)("th", { children: "Empresas activas" }), (0, jsx_runtime_1.jsx)("th", { children: "Ventas" }), (0, jsx_runtime_1.jsx)("th", { children: "Monto" }), (0, jsx_runtime_1.jsx)("th", { children: "Metas" })] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: datos.carga_por_ejecutivo.map((fila) => {
                                var _a;
                                return ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("td", { children: fila.nombre }), (0, jsx_runtime_1.jsx)("td", { children: fila.empresas_activas }), (0, jsx_runtime_1.jsx)("td", { children: fila.ventas_cerradas }), (0, jsx_runtime_1.jsx)("td", { children: (0, ui_1.dinero)(fila.monto_vendido) }), (0, jsx_runtime_1.jsxs)("td", { children: [(_a = fila.meta_ventas) !== null && _a !== void 0 ? _a : '—', " ventas \u00B7 ", fila.meta_monto ? (0, ui_1.dinero)(fila.meta_monto) : '—'] })] }, fila.ejecutivo_id));
                            }) })] }) }))] }));
}
function SeccionRespaldos(props) {
    const [respaldos, setRespaldos] = (0, react_1.useState)(null);
    const [ocupado, setOcupado] = (0, react_1.useState)(false);
    const cargar = (0, react_1.useCallback)(async () => {
        try {
            setRespaldos(await api_1.api.get('/v1/admin/respaldos'));
        }
        catch (e) {
            props.onError((0, ui_1.mensajeDeError)(e));
        }
    }, []);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    async function generar() {
        setOcupado(true);
        try {
            await api_1.api.post('/v1/admin/respaldos', {});
            props.onExito('Respaldo Excel generado con las cuatro hojas.');
            cargar();
        }
        catch (e) {
            props.onError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setOcupado(false);
        }
    }
    async function descargar(respaldo) {
        try {
            const blob = await (0, api_1.descargarConSesion)(`/v1/archivos/${respaldo.id}`);
            const url = URL.createObjectURL(blob);
            const enlace = document.createElement('a');
            enlace.href = url;
            enlace.download = respaldo.nombre || 'respaldo.xlsx';
            enlace.click();
            URL.revokeObjectURL(url);
        }
        catch (e) {
            props.onError((0, ui_1.mensajeDeError)(e));
        }
    }
    async function restaurar(respaldo) {
        var _a, _b;
        setOcupado(true);
        try {
            const resultado = await api_1.api.post(`/v1/admin/respaldos/${respaldo.id}/restaurar`, {});
            const cuantas = (_b = (_a = resultado.reincorporadas) !== null && _a !== void 0 ? _a : resultado.empresas_reincorporadas) !== null && _b !== void 0 ? _b : 0;
            props.onExito(`Restauración conservadora completada: ${cuantas} empresas reincorporadas; nada se pisó.`);
        }
        catch (e) {
            props.onError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setOcupado(false);
        }
    }
    return ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsxs)("div", { className: "encabezado-pagina", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Respaldos" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: generar, disabled: ocupado, children: "Generar respaldo ahora" })] }), (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "Respaldo Excel con empresas, seguimiento, ventas y ejecutivos (RF-07). Uno autom\u00E1tico cada d\u00EDa con retenci\u00F3n de 14 d\u00EDas. La restauraci\u00F3n es conservadora: reincorpora empresas que falten y nunca pisa datos ni toca ventas." }), respaldos === null ? ((0, jsx_runtime_1.jsx)(ui_1.Cargando, {})) : respaldos.length === 0 ? ((0, jsx_runtime_1.jsx)("p", { className: "tenue", children: "Todav\u00EDa no hay respaldos." })) : ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "Archivo" }), (0, jsx_runtime_1.jsx)("th", { children: "Fecha" }), (0, jsx_runtime_1.jsx)("th", { children: "Acciones" })] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: respaldos.map((respaldo) => ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("td", { className: "mono", children: respaldo.nombre || respaldo.id.slice(0, 8) }), (0, jsx_runtime_1.jsxs)("td", { children: [(0, ui_1.fechaHora)(respaldo.creado_en), " ", (0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: "verde", children: "Disponible" })] }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => descargar(respaldo), children: "Descargar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => restaurar(respaldo), disabled: ocupado, children: "Restaurar" })] }) })] }, respaldo.id))) })] }) }))] }));
}
