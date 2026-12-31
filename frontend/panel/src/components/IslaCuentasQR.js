"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.default = IslaCuentasQR;
const jsx_runtime_1 = require("react/jsx-runtime");
// Cuentas bancarias y QR (docs/03 «Cuentas y QR», RF-34): registro, edición, activación,
// imagen QR (PNG/JPG con acceso privado, RNF-10) y alerta de QR por vencer.
const react_1 = require("react");
const api_1 = require("../lib/api");
const PanelShell_1 = __importDefault(require("./PanelShell"));
const ui_1 = require("./ui");
function IslaCuentasQR() {
    const [cuentas, setCuentas] = (0, react_1.useState)(null);
    const [error, setError] = (0, react_1.useState)(null);
    const [exito, setExito] = (0, react_1.useState)(null);
    const [editando, setEditando] = (0, react_1.useState)(null);
    const [vistaQr, setVistaQr] = (0, react_1.useState)(null);
    const cargar = (0, react_1.useCallback)(async () => {
        try {
            setCuentas(await api_1.api.get('/v1/admin/cuentas'));
            setError(null);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }, []);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    async function verQr(cuenta) {
        if (!cuenta.imagen_qr)
            return;
        try {
            const blob = await (0, api_1.descargarConSesion)(`/v1/archivos/${cuenta.imagen_qr}`);
            setVistaQr({ cuenta, url: URL.createObjectURL(blob) });
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    async function activar(cuenta) {
        try {
            await api_1.api.post(`/v1/admin/cuentas/${cuenta.id}/activacion?activa=${!cuenta.activa}`);
            setExito(`Cuenta ${cuenta.banco} ${cuenta.activa ? 'desactivada' : 'activada'}. La app solo consume las activas (RF-35).`);
            cargar();
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    return ((0, jsx_runtime_1.jsxs)(PanelShell_1.default, { activo: "/configuracion", children: [(0, jsx_runtime_1.jsxs)("div", { className: "encabezado-pagina", children: [(0, jsx_runtime_1.jsx)("h1", { children: "Cuentas y QR de pago" }), (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", children: [(0, jsx_runtime_1.jsx)("a", { className: "boton secundario", href: "/configuracion", children: "Volver a Configuraci\u00F3n" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: () => setEditando('nueva'), children: "Registrar cuenta" })] })] }), error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, exito ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "exito", children: exito }) : null, (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "La app del ejecutivo y el ChatBot solo consumen las cuentas activas (RF-35). La imagen QR es un archivo privado PNG o JPG (RNF-10) y la alerta de \u00ABQR por vencer\u00BB salta 7 d\u00EDas antes del vencimiento." }), (0, jsx_runtime_1.jsx)("div", { className: "tarjeta", children: cuentas === null ? ((0, jsx_runtime_1.jsx)(ui_1.Cargando, {})) : cuentas.length === 0 ? ((0, jsx_runtime_1.jsx)("p", { className: "tenue", children: "Todav\u00EDa no hay cuentas registradas. Los pagos no pueden ofrecerse hasta registrar al menos una." })) : ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "Banco" }), (0, jsx_runtime_1.jsx)("th", { children: "Titular" }), (0, jsx_runtime_1.jsx)("th", { children: "N\u00FAmero" }), (0, jsx_runtime_1.jsx)("th", { children: "Tipo \u00B7 Moneda" }), (0, jsx_runtime_1.jsx)("th", { children: "QR" }), (0, jsx_runtime_1.jsx)("th", { children: "Vence QR" }), (0, jsx_runtime_1.jsx)("th", { children: "Estado" }), (0, jsx_runtime_1.jsx)("th", { children: "Acciones" })] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: cuentas.map((cuenta) => ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsxs)("td", { children: [(0, jsx_runtime_1.jsx)("strong", { children: cuenta.banco }), cuenta.instrucciones ? (0, jsx_runtime_1.jsx)("div", { className: "tenue", children: cuenta.instrucciones }) : null] }), (0, jsx_runtime_1.jsx)("td", { children: cuenta.titular }), (0, jsx_runtime_1.jsx)("td", { className: "mono", children: cuenta.numero }), (0, jsx_runtime_1.jsxs)("td", { children: [cuenta.tipo_cuenta, " \u00B7 ", cuenta.moneda] }), (0, jsx_runtime_1.jsx)("td", { children: cuenta.imagen_qr ? ((0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => verQr(cuenta), children: "Ver QR" })) : ((0, jsx_runtime_1.jsx)("span", { className: "tenue", children: "Sin imagen" })) }), (0, jsx_runtime_1.jsx)("td", { children: cuenta.qr_vence ? ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [cuenta.qr_vence, cuenta.qr_por_vencer ? ((0, jsx_runtime_1.jsx)("div", { children: (0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: "dorada", children: "Por vencer" }) })) : null] })) : ('—') }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: cuenta.activa ? 'verde' : 'gris', children: cuenta.activa ? 'Activa' : 'Inactiva' }) }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => setEditando(cuenta), children: "Editar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => activar(cuenta), children: cuenta.activa ? 'Desactivar' : 'Activar' })] }) })] }, cuenta.id))) })] }) })) }), editando ? ((0, jsx_runtime_1.jsx)(ModalCuenta, { cuenta: editando === 'nueva' ? null : editando, onCerrar: () => setEditando(null), onListado: (mensaje) => {
                    setEditando(null);
                    setExito(mensaje);
                    cargar();
                } })) : null, vistaQr ? ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: `QR de ${vistaQr.cuenta.banco}`, onCerrar: () => setVistaQr(null), children: [(0, jsx_runtime_1.jsx)("img", { className: "qr-vista", src: vistaQr.url, alt: `QR de ${vistaQr.cuenta.banco}` }), (0, jsx_runtime_1.jsx)("div", { className: "modal-acciones", children: (0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: () => setVistaQr(null), children: "Cerrar" }) })] })) : null] }));
}
function ModalCuenta(props) {
    var _a, _b, _c, _d, _e, _f, _g, _h, _j, _k, _l, _m, _o, _p, _q;
    const editando = props.cuenta !== null;
    const [banco, setBanco] = (0, react_1.useState)((_b = (_a = props.cuenta) === null || _a === void 0 ? void 0 : _a.banco) !== null && _b !== void 0 ? _b : '');
    const [titular, setTitular] = (0, react_1.useState)((_d = (_c = props.cuenta) === null || _c === void 0 ? void 0 : _c.titular) !== null && _d !== void 0 ? _d : '');
    const [numero, setNumero] = (0, react_1.useState)((_f = (_e = props.cuenta) === null || _e === void 0 ? void 0 : _e.numero) !== null && _f !== void 0 ? _f : '');
    const [tipoCuenta, setTipoCuenta] = (0, react_1.useState)((_h = (_g = props.cuenta) === null || _g === void 0 ? void 0 : _g.tipo_cuenta) !== null && _h !== void 0 ? _h : 'Cuenta corriente');
    const [moneda, setMoneda] = (0, react_1.useState)((_k = (_j = props.cuenta) === null || _j === void 0 ? void 0 : _j.moneda) !== null && _k !== void 0 ? _k : 'USD');
    const [qrVence, setQrVence] = (0, react_1.useState)((_m = (_l = props.cuenta) === null || _l === void 0 ? void 0 : _l.qr_vence) !== null && _m !== void 0 ? _m : '');
    const [instrucciones, setInstrucciones] = (0, react_1.useState)((_p = (_o = props.cuenta) === null || _o === void 0 ? void 0 : _o.instrucciones) !== null && _p !== void 0 ? _p : '');
    const [archivoQr, setArchivoQr] = (0, react_1.useState)(null);
    const [error, setError] = (0, react_1.useState)(null);
    const [enviando, setEnviando] = (0, react_1.useState)(false);
    async function guardar() {
        var _a, _b;
        setEnviando(true);
        setError(null);
        try {
            let imagenQr = (_b = (_a = props.cuenta) === null || _a === void 0 ? void 0 : _a.imagen_qr) !== null && _b !== void 0 ? _b : null;
            if (archivoQr) {
                const formulario = new FormData();
                formulario.append('archivo', archivoQr);
                const subido = await api_1.api.subir('/v1/archivos', formulario);
                imagenQr = subido.id;
            }
            const cuerpo = {
                banco,
                titular,
                numero,
                tipo_cuenta: tipoCuenta,
                moneda,
                imagen_qr: imagenQr,
                qr_vence: qrVence || null,
                instrucciones: instrucciones || null,
            };
            if (editando && props.cuenta) {
                await api_1.api.patch(`/v1/admin/cuentas/${props.cuenta.id}`, cuerpo);
                props.onListado(`Cuenta ${banco} actualizada.`);
            }
            else {
                await api_1.api.post('/v1/admin/cuentas', cuerpo);
                props.onListado(`Cuenta ${banco} registrada.`);
            }
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setEnviando(false);
        }
    }
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: editando ? `Editar cuenta ${(_q = props.cuenta) === null || _q === void 0 ? void 0 : _q.banco}` : 'Registrar cuenta', onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Banco*", children: (0, jsx_runtime_1.jsx)("input", { value: banco, onChange: (e) => setBanco(e.target.value), maxLength: 120 }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Titular*", children: (0, jsx_runtime_1.jsx)("input", { value: titular, onChange: (e) => setTitular(e.target.value), maxLength: 160 }) })] }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "N\u00FAmero de cuenta*", children: (0, jsx_runtime_1.jsx)("input", { value: numero, onChange: (e) => setNumero(e.target.value), maxLength: 60 }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Tipo de cuenta*", children: (0, jsx_runtime_1.jsx)("input", { value: tipoCuenta, onChange: (e) => setTipoCuenta(e.target.value), maxLength: 40 }) })] }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Moneda*", children: (0, jsx_runtime_1.jsxs)("select", { value: moneda, onChange: (e) => setMoneda(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "USD", children: "USD" }), (0, jsx_runtime_1.jsx)("option", { value: "BOB", children: "Bolivianos" })] }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Vencimiento del QR", children: (0, jsx_runtime_1.jsx)("input", { type: "date", value: qrVence, onChange: (e) => setQrVence(e.target.value) }) })] }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Imagen QR (PNG o JPG, m\u00E1x. 5 MB)", ayuda: "Archivo privado: solo se entrega con sesi\u00F3n.", children: (0, jsx_runtime_1.jsx)("input", { type: "file", accept: "image/png,image/jpeg", onChange: (e) => { var _a, _b; return setArchivoQr((_b = (_a = e.target.files) === null || _a === void 0 ? void 0 : _a[0]) !== null && _b !== void 0 ? _b : null); } }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Instrucciones para el cliente", children: (0, jsx_runtime_1.jsx)("textarea", { value: instrucciones, onChange: (e) => setInstrucciones(e.target.value), rows: 2, maxLength: 500 }) }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cancelar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: guardar, disabled: enviando, children: enviando ? 'Guardando…' : 'Guardar' })] })] }));
}
