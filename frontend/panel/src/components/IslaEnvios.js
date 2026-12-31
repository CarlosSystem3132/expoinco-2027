"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.default = IslaEnvios;
const jsx_runtime_1 = require("react/jsx-runtime");
// Envíos (docs/03 §1 «Envíos», RF-07): cola con estado, destinatario, fecha y error, con
// reintento; lista de exclusión de correos, dominios y teléfonos; y la cuenta de envío con
// tope diario, calentamiento y prueba. Todo correo sale del buzón de EMC (docs/09).
const react_1 = require("react");
const api_1 = require("../lib/api");
const PanelShell_1 = __importDefault(require("./PanelShell"));
const ui_1 = require("./ui");
// Estados de EstadoEnvio en la API: en_cola, enviado, fallido, cancelado.
const COLOR_ESTADO = {
    enviado: 'verde',
    en_cola: 'dorada',
    fallido: 'roja',
    cancelado: 'gris',
};
function IslaEnvios() {
    const [pestana, setPestana] = (0, react_1.useState)('cola');
    return ((0, jsx_runtime_1.jsxs)(PanelShell_1.default, { activo: "/envios", children: [(0, jsx_runtime_1.jsx)("div", { className: "encabezado-pagina", children: (0, jsx_runtime_1.jsx)("h1", { children: "Env\u00EDos" }) }), (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "Registro central de env\u00EDos y documentos (RF-07). Ning\u00FAn correo sale de direcciones personales: todo sale del buz\u00F3n de EMC (docs/09)." }), (0, jsx_runtime_1.jsxs)("div", { className: "pesta\u00F1as", children: [(0, jsx_runtime_1.jsx)("button", { className: pestana === 'cola' ? 'activa' : '', onClick: () => setPestana('cola'), children: "Cola" }), (0, jsx_runtime_1.jsx)("button", { className: pestana === 'exclusion' ? 'activa' : '', onClick: () => setPestana('exclusion'), children: "Exclusi\u00F3n" }), (0, jsx_runtime_1.jsx)("button", { className: pestana === 'cuenta' ? 'activa' : '', onClick: () => setPestana('cuenta'), children: "Cuenta de env\u00EDo" })] }), pestana === 'cola' ? (0, jsx_runtime_1.jsx)(PestanaCola, {}) : null, pestana === 'exclusion' ? (0, jsx_runtime_1.jsx)(PestanaExclusion, {}) : null, pestana === 'cuenta' ? (0, jsx_runtime_1.jsx)(PestanaCuenta, {}) : null] }));
}
function PestanaCola() {
    const [envios, setEnvios] = (0, react_1.useState)(null);
    const [filtroEstado, setFiltroEstado] = (0, react_1.useState)('');
    const [error, setError] = (0, react_1.useState)(null);
    const [exito, setExito] = (0, react_1.useState)(null);
    const cargar = (0, react_1.useCallback)(async () => {
        try {
            const parametros = filtroEstado ? `?estado=${filtroEstado}` : '';
            setEnvios(await api_1.api.get(`/v1/admin/envios${parametros}`));
            setError(null);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }, [filtroEstado]);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    async function reintentar(envio) {
        try {
            await api_1.api.post(`/v1/admin/envios/${envio.id}/reintentar`, {});
            setExito('Envío devuelto a la cola.');
            cargar();
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    return ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, exito ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "exito", children: exito }) : null, (0, jsx_runtime_1.jsx)("div", { className: "fila-acciones", style: { marginBottom: '1rem' }, children: (0, jsx_runtime_1.jsxs)("select", { value: filtroEstado, onChange: (e) => setFiltroEstado(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "", children: "Todos los estados" }), (0, jsx_runtime_1.jsx)("option", { value: "en_cola", children: "En cola" }), (0, jsx_runtime_1.jsx)("option", { value: "enviado", children: "Enviados" }), (0, jsx_runtime_1.jsx)("option", { value: "fallido", children: "Fallidos" }), (0, jsx_runtime_1.jsx)("option", { value: "cancelado", children: "Cancelados" })] }) }), envios === null ? ((0, jsx_runtime_1.jsx)(ui_1.Cargando, {})) : envios.length === 0 ? ((0, jsx_runtime_1.jsx)("p", { className: "tenue", children: "La cola est\u00E1 vac\u00EDa con ese filtro." })) : ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "Fecha" }), (0, jsx_runtime_1.jsx)("th", { children: "Tipo" }), (0, jsx_runtime_1.jsx)("th", { children: "Destinatario" }), (0, jsx_runtime_1.jsx)("th", { children: "Estado" }), (0, jsx_runtime_1.jsx)("th", { children: "Intentos" }), (0, jsx_runtime_1.jsx)("th", { children: "Error" }), (0, jsx_runtime_1.jsx)("th", {})] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: envios.map((envio) => {
                                var _a, _b;
                                return ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("td", { children: (0, ui_1.fechaHora)(envio.creado_en) }), (0, jsx_runtime_1.jsx)("td", { children: envio.tipo }), (0, jsx_runtime_1.jsx)("td", { children: envio.destinatario }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: (_a = COLOR_ESTADO[envio.estado]) !== null && _a !== void 0 ? _a : 'gris', children: envio.estado }) }), (0, jsx_runtime_1.jsx)("td", { children: envio.intentos }), (0, jsx_runtime_1.jsx)("td", { className: "tenue", children: (_b = envio.error) !== null && _b !== void 0 ? _b : '—' }), (0, jsx_runtime_1.jsx)("td", { children: envio.estado === 'fallido' ? ((0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => reintentar(envio), children: "Reintentar" })) : null })] }, envio.id));
                            }) })] }) }))] }));
}
function PestanaExclusion() {
    const [exclusiones, setExclusiones] = (0, react_1.useState)(null);
    const [nueva, setNueva] = (0, react_1.useState)(false);
    const [error, setError] = (0, react_1.useState)(null);
    const [exito, setExito] = (0, react_1.useState)(null);
    const cargar = (0, react_1.useCallback)(async () => {
        try {
            setExclusiones(await api_1.api.get('/v1/admin/exclusiones'));
            setError(null);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }, []);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    async function quitar(exclusion) {
        try {
            await api_1.api.delete(`/v1/admin/exclusiones/${exclusion.id}`);
            setExito(`${exclusion.valor} salió de la lista de exclusión.`);
            cargar();
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    return ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, exito ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "exito", children: exito }) : null, (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "A un correo, dominio o tel\u00E9fono en esta lista nunca se le env\u00EDa nada, ni siquiera la nutrici\u00F3n (docs/09)." }), (0, jsx_runtime_1.jsx)("div", { className: "fila-acciones", style: { marginBottom: '1rem' }, children: (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: () => setNueva(true), children: "Agregar exclusi\u00F3n" }) }), exclusiones === null ? ((0, jsx_runtime_1.jsx)(ui_1.Cargando, {})) : exclusiones.length === 0 ? ((0, jsx_runtime_1.jsx)("p", { className: "tenue", children: "La lista de exclusi\u00F3n est\u00E1 vac\u00EDa." })) : ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "Tipo" }), (0, jsx_runtime_1.jsx)("th", { children: "Valor" }), (0, jsx_runtime_1.jsx)("th", { children: "Motivo" }), (0, jsx_runtime_1.jsx)("th", { children: "Desde" }), (0, jsx_runtime_1.jsx)("th", {})] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: exclusiones.map((exclusion) => {
                                var _a;
                                return ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("td", { children: exclusion.tipo }), (0, jsx_runtime_1.jsx)("td", { className: "mono", children: exclusion.valor }), (0, jsx_runtime_1.jsx)("td", { className: "tenue", children: (_a = exclusion.motivo) !== null && _a !== void 0 ? _a : '—' }), (0, jsx_runtime_1.jsx)("td", { children: (0, ui_1.fechaHora)(exclusion.creado_en) }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsx)("button", { className: "boton peligro pequeno", onClick: () => quitar(exclusion), children: "Quitar" }) })] }, exclusion.id));
                            }) })] }) })), nueva ? ((0, jsx_runtime_1.jsx)(ModalExclusion, { onCerrar: () => setNueva(false), onListado: (mensaje) => {
                    setNueva(false);
                    setExito(mensaje);
                    cargar();
                } })) : null] }));
}
function ModalExclusion(props) {
    const [tipo, setTipo] = (0, react_1.useState)('correo');
    const [valor, setValor] = (0, react_1.useState)('');
    const [motivo, setMotivo] = (0, react_1.useState)('');
    const [error, setError] = (0, react_1.useState)(null);
    async function guardar() {
        setError(null);
        try {
            await api_1.api.post('/v1/admin/exclusiones', { tipo, valor, motivo: motivo || null });
            props.onListado(`${valor} entró en la lista de exclusión.`);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: "Agregar exclusi\u00F3n", onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Tipo*", children: (0, jsx_runtime_1.jsxs)("select", { value: tipo, onChange: (e) => setTipo(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "correo", children: "Correo" }), (0, jsx_runtime_1.jsx)("option", { value: "dominio", children: "Dominio" }), (0, jsx_runtime_1.jsx)("option", { value: "telefono", children: "Tel\u00E9fono" })] }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Valor*", ayuda: tipo === 'dominio'
                    ? 'Solo el dominio, por ejemplo ejemplo.com'
                    : tipo === 'telefono'
                        ? 'Con código de país: +59170000000'
                        : 'Correo completo', children: (0, jsx_runtime_1.jsx)("input", { value: valor, onChange: (e) => setValor(e.target.value), maxLength: 180 }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Motivo", children: (0, jsx_runtime_1.jsx)("input", { value: motivo, onChange: (e) => setMotivo(e.target.value), maxLength: 300 }) }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cancelar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: guardar, disabled: valor.trim().length < 3, children: "Agregar" })] })] }));
}
function PestanaCuenta() {
    var _a;
    const [cuenta, setCuenta] = (0, react_1.useState)(null);
    const [passwordBuzon, setPasswordBuzon] = (0, react_1.useState)('');
    const [topeDiario, setTopeDiario] = (0, react_1.useState)('');
    const [calentamientoDiario, setCalentamientoDiario] = (0, react_1.useState)('');
    const [calentamientoActivo, setCalentamientoActivo] = (0, react_1.useState)(false);
    const [error, setError] = (0, react_1.useState)(null);
    const [exito, setExito] = (0, react_1.useState)(null);
    const [ocupado, setOcupado] = (0, react_1.useState)(false);
    const cargar = (0, react_1.useCallback)(async () => {
        var _a, _b, _c, _d;
        try {
            const datos = await api_1.api.get('/v1/admin/cuenta-correo');
            setCuenta(datos);
            setTopeDiario((_b = (_a = datos.tope_diario) === null || _a === void 0 ? void 0 : _a.toString()) !== null && _b !== void 0 ? _b : '');
            setCalentamientoDiario((_d = (_c = datos.calentamiento_diario) === null || _c === void 0 ? void 0 : _c.toString()) !== null && _d !== void 0 ? _d : '');
            setCalentamientoActivo(datos.calentamiento_activo);
            setError(null);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }, []);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    async function guardar() {
        setOcupado(true);
        setError(null);
        try {
            await api_1.api.put('/v1/admin/cuenta-correo', {
                password_buzon: passwordBuzon || null,
                tope_diario: topeDiario ? Number(topeDiario) : null,
                calentamiento_diario: calentamientoDiario ? Number(calentamientoDiario) : null,
                calentamiento_activo: calentamientoActivo,
            });
            setPasswordBuzon('');
            setExito('Cuenta de envío guardada. La contraseña no se vuelve a mostrar (docs/09).');
            cargar();
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setOcupado(false);
        }
    }
    async function prueba() {
        var _a;
        setOcupado(true);
        setError(null);
        try {
            const resultado = await api_1.api.post('/v1/admin/cuenta-correo/prueba', {});
            setExito(resultado.enviado
                ? 'Correo de prueba enviado correctamente.'
                : `La prueba no salió: ${(_a = resultado.detalle) !== null && _a !== void 0 ? _a : 'revise la configuración del buzón'}.`);
            cargar();
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setOcupado(false);
        }
    }
    if (!cuenta)
        return (0, jsx_runtime_1.jsx)(ui_1.Cargando, {});
    return ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Cuenta de env\u00EDo" }), error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, exito ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "exito", children: exito }) : null, (0, jsx_runtime_1.jsxs)("div", { className: "rejilla", style: { marginBottom: '1rem' }, children: [(0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Buz\u00F3n" }), (0, jsx_runtime_1.jsx)("span", { className: "mono", children: cuenta.buzon })] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Contrase\u00F1a del buz\u00F3n" }), (0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: cuenta.password_definida ? 'verde' : 'dorada', children: cuenta.password_definida ? 'Definida' : 'Sin definir' })] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Enviados hoy" }), cuenta.enviados_hoy] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "L\u00EDmite efectivo hoy" }), (_a = cuenta.limite_efectivo_hoy) !== null && _a !== void 0 ? _a : 'Sin límite'] })] }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Contrase\u00F1a del buz\u00F3n", ayuda: "Solo se escribe; nunca se vuelve a mostrar.", children: (0, jsx_runtime_1.jsx)("input", { type: "password", value: passwordBuzon, onChange: (e) => setPasswordBuzon(e.target.value), autoComplete: "new-password" }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Tope diario", children: (0, jsx_runtime_1.jsx)("input", { type: "number", min: 1, value: topeDiario, onChange: (e) => setTopeDiario(e.target.value) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Calentamiento diario", ayuda: "Sube el volumen gradualmente (docs/09).", children: (0, jsx_runtime_1.jsx)("input", { type: "number", min: 1, value: calentamientoDiario, onChange: (e) => setCalentamientoDiario(e.target.value) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Calentamiento", children: (0, jsx_runtime_1.jsxs)("label", { style: { display: 'flex', gap: '0.4rem', alignItems: 'center' }, children: [(0, jsx_runtime_1.jsx)("input", { type: "checkbox", checked: calentamientoActivo, onChange: (e) => setCalentamientoActivo(e.target.checked) }), "Activo"] }) })] }), (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: guardar, disabled: ocupado, children: "Guardar cuenta" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: prueba, disabled: ocupado, children: "Enviar correo de prueba" })] })] }));
}
