"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.default = IslaPromociones;
const jsx_runtime_1 = require("react/jsx-runtime");
// Promociones y comunicados (docs/03 «Configuración · Promociones y Notificaciones», RF-11,
// RF-27): crear, editar, activar y desactivar promociones; publicar comunicados a todos los
// ejecutivos o a uno concreto, que les llegan como notificación.
const react_1 = require("react");
const api_1 = require("../lib/api");
const PanelShell_1 = __importDefault(require("./PanelShell"));
const ui_1 = require("./ui");
function IslaPromociones() {
    const [promociones, setPromociones] = (0, react_1.useState)(null);
    const [ejecutivos, setEjecutivos] = (0, react_1.useState)([]);
    const [error, setError] = (0, react_1.useState)(null);
    const [exito, setExito] = (0, react_1.useState)(null);
    const [editando, setEditando] = (0, react_1.useState)(null);
    // Comunicado
    const [titulo, setTitulo] = (0, react_1.useState)('');
    const [detalle, setDetalle] = (0, react_1.useState)('');
    const [destino, setDestino] = (0, react_1.useState)('todos');
    const [enviando, setEnviando] = (0, react_1.useState)(false);
    const cargar = (0, react_1.useCallback)(async () => {
        try {
            const [lista, usuarios] = await Promise.all([
                api_1.api.get('/v1/promociones'),
                api_1.api.get('/v1/admin/usuarios?rol=ejecutivo&limite=200'),
            ]);
            setPromociones(lista);
            setEjecutivos(usuarios.filter((u) => u.estado === 'activo'));
            setError(null);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }, []);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    async function activar(promocion) {
        try {
            await api_1.api.post(`/v1/admin/promociones/${promocion.id}/activacion?activa=${!promocion.activa}`, {});
            setExito(`Promoción ${promocion.nombre} ${promocion.activa ? 'desactivada' : 'activada'}.`);
            cargar();
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    async function publicarComunicado() {
        setEnviando(true);
        setError(null);
        try {
            await api_1.api.post('/v1/admin/comunicados', {
                titulo,
                detalle: detalle || null,
                destino,
            });
            setExito(destino === 'todos'
                ? 'Comunicado publicado: todos los ejecutivos lo reciben como notificación.'
                : 'Comunicado publicado al ejecutivo elegido.');
            setTitulo('');
            setDetalle('');
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setEnviando(false);
        }
    }
    return ((0, jsx_runtime_1.jsxs)(PanelShell_1.default, { activo: "/promociones", children: [(0, jsx_runtime_1.jsxs)("div", { className: "encabezado-pagina", children: [(0, jsx_runtime_1.jsx)("h1", { children: "Promociones y comunicados" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: () => setEditando('nueva'), children: "Nueva promoci\u00F3n" })] }), error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, exito ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "exito", children: exito }) : null, (0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Promociones" }), (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "Las promociones vigentes se aplican al iniciar la negociaci\u00F3n y quedan congeladas (RF-44). La rebaja puede ser porcentaje o monto, con fechas y stands concretos." }), promociones === null ? ((0, jsx_runtime_1.jsx)(ui_1.Cargando, {})) : promociones.length === 0 ? ((0, jsx_runtime_1.jsx)("p", { className: "tenue", children: "No hay promociones creadas." })) : ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "Nombre" }), (0, jsx_runtime_1.jsx)("th", { children: "Rebaja" }), (0, jsx_runtime_1.jsx)("th", { children: "Stands" }), (0, jsx_runtime_1.jsx)("th", { children: "Vigencia" }), (0, jsx_runtime_1.jsx)("th", { children: "Estado" }), (0, jsx_runtime_1.jsx)("th", { children: "Acciones" })] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: promociones.map((promocion) => {
                                        var _a, _b, _c;
                                        return ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsxs)("td", { children: [(0, jsx_runtime_1.jsx)("strong", { children: promocion.nombre }), (0, jsx_runtime_1.jsx)("div", { className: "tenue", children: (_a = promocion.detalle) !== null && _a !== void 0 ? _a : '—' })] }), (0, jsx_runtime_1.jsx)("td", { children: promocion.tipo === 'porcentaje' ? `${promocion.valor} %` : (0, ui_1.dinero)(promocion.valor) }), (0, jsx_runtime_1.jsx)("td", { children: promocion.stands || 'Todos' }), (0, jsx_runtime_1.jsxs)("td", { children: [(_b = promocion.desde) !== null && _b !== void 0 ? _b : '—', " a ", (_c = promocion.hasta) !== null && _c !== void 0 ? _c : '—'] }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: promocion.activa ? (promocion.vigente ? 'verde' : 'dorada') : 'gris', children: promocion.activa ? (promocion.vigente ? 'Vigente' : 'Activa') : 'Inactiva' }) }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => setEditando(promocion), children: "Editar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => activar(promocion), children: promocion.activa ? 'Desactivar' : 'Activar' })] }) })] }, promocion.id));
                                    }) })] }) }))] }), (0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Comunicados a ejecutivos" }), (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "El comunicado llega como notificaci\u00F3n en la app del ejecutivo (RF-27). No se env\u00EDa ning\u00FAn correo masivo: es un aviso interno." }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "T\u00EDtulo*", children: (0, jsx_runtime_1.jsx)("input", { value: titulo, onChange: (e) => setTitulo(e.target.value), maxLength: 160 }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Destino*", children: (0, jsx_runtime_1.jsxs)("select", { value: destino, onChange: (e) => setDestino(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "todos", children: "Todos los ejecutivos" }), ejecutivos.map((e) => {
                                            var _a;
                                            return ((0, jsx_runtime_1.jsx)("option", { value: e.id, children: (_a = e.nombre) !== null && _a !== void 0 ? _a : e.correo }, e.id));
                                        })] }) })] }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Detalle", children: (0, jsx_runtime_1.jsx)("textarea", { rows: 2, value: detalle, onChange: (e) => setDetalle(e.target.value), maxLength: 500 }) }), (0, jsx_runtime_1.jsx)("div", { className: "fila-acciones", children: (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: publicarComunicado, disabled: enviando || !titulo.trim(), children: enviando ? 'Publicando…' : 'Publicar comunicado' }) })] }), editando ? ((0, jsx_runtime_1.jsx)(ModalPromocion, { promocion: editando === 'nueva' ? null : editando, onCerrar: () => setEditando(null), onListado: (mensaje) => {
                    setEditando(null);
                    setExito(mensaje);
                    cargar();
                } })) : null] }));
}
function ModalPromocion(props) {
    var _a, _b, _c, _d, _e, _f, _g, _h, _j, _k, _l, _m, _o, _p, _q, _r, _s;
    const editando = props.promocion !== null;
    const [nombre, setNombre] = (0, react_1.useState)((_b = (_a = props.promocion) === null || _a === void 0 ? void 0 : _a.nombre) !== null && _b !== void 0 ? _b : '');
    const [tipo, setTipo] = (0, react_1.useState)((_d = (_c = props.promocion) === null || _c === void 0 ? void 0 : _c.tipo) !== null && _d !== void 0 ? _d : 'porcentaje');
    const [valor, setValor] = (0, react_1.useState)((_f = (_e = props.promocion) === null || _e === void 0 ? void 0 : _e.valor) !== null && _f !== void 0 ? _f : '');
    const [detalle, setDetalle] = (0, react_1.useState)((_h = (_g = props.promocion) === null || _g === void 0 ? void 0 : _g.detalle) !== null && _h !== void 0 ? _h : '');
    const [stands, setStands] = (0, react_1.useState)((_k = (_j = props.promocion) === null || _j === void 0 ? void 0 : _j.stands) !== null && _k !== void 0 ? _k : '');
    const [desde, setDesde] = (0, react_1.useState)((_m = (_l = props.promocion) === null || _l === void 0 ? void 0 : _l.desde) !== null && _m !== void 0 ? _m : '');
    const [hasta, setHasta] = (0, react_1.useState)((_p = (_o = props.promocion) === null || _o === void 0 ? void 0 : _o.hasta) !== null && _p !== void 0 ? _p : '');
    const [activa, setActiva] = (0, react_1.useState)((_r = (_q = props.promocion) === null || _q === void 0 ? void 0 : _q.activa) !== null && _r !== void 0 ? _r : false);
    const [error, setError] = (0, react_1.useState)(null);
    async function guardar() {
        setError(null);
        try {
            const cuerpo = {
                nombre,
                tipo,
                valor,
                detalle: detalle || null,
                stands: stands || null,
                desde: desde || null,
                hasta: hasta || null,
                activa,
            };
            if (editando && props.promocion) {
                await api_1.api.patch(`/v1/admin/promociones/${props.promocion.id}`, cuerpo);
                props.onListado(`Promoción ${nombre} actualizada.`);
            }
            else {
                await api_1.api.post('/v1/admin/promociones', cuerpo);
                props.onListado(`Promoción ${nombre} creada${activa ? ' y activada' : ' como inactiva'}.`);
            }
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: editando ? `Editar ${(_s = props.promocion) === null || _s === void 0 ? void 0 : _s.nombre}` : 'Nueva promoción', onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Nombre*", children: (0, jsx_runtime_1.jsx)("input", { value: nombre, onChange: (e) => setNombre(e.target.value), maxLength: 120 }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Tipo de rebaja*", children: (0, jsx_runtime_1.jsxs)("select", { value: tipo, onChange: (e) => setTipo(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "porcentaje", children: "Porcentaje (%)" }), (0, jsx_runtime_1.jsx)("option", { value: "monto", children: "Monto fijo (USD)" })] }) })] }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: tipo === 'porcentaje' ? 'Porcentaje*' : 'Monto (USD)*', children: (0, jsx_runtime_1.jsx)("input", { value: valor, onChange: (e) => setValor(e.target.value), inputMode: "decimal" }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Stands (c\u00F3digos separados por coma)", ayuda: "Vac\u00EDo = todos los stands.", children: (0, jsx_runtime_1.jsx)("input", { value: stands, onChange: (e) => setStands(e.target.value), maxLength: 400, placeholder: "S01, S02" }) })] }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Desde", children: (0, jsx_runtime_1.jsx)("input", { type: "date", value: desde, onChange: (e) => setDesde(e.target.value) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Hasta", children: (0, jsx_runtime_1.jsx)("input", { type: "date", value: hasta, onChange: (e) => setHasta(e.target.value) }) })] }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Detalle", children: (0, jsx_runtime_1.jsx)("input", { value: detalle, onChange: (e) => setDetalle(e.target.value), maxLength: 400 }) }), (0, jsx_runtime_1.jsxs)("label", { style: { display: 'flex', gap: '0.4rem', alignItems: 'center', marginBottom: '1rem' }, children: [(0, jsx_runtime_1.jsx)("input", { type: "checkbox", checked: activa, onChange: (e) => setActiva(e.target.checked) }), "Activa"] }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cancelar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: guardar, disabled: !nombre.trim() || !valor, children: "Guardar" })] })] }));
}
