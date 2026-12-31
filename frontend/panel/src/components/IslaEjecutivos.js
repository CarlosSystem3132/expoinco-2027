"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.default = IslaEjecutivos;
const jsx_runtime_1 = require("react/jsx-runtime");
// Ejecutivos (docs/03 §1): crear, editar, bloquear, desactivar, restablecer contraseña
// visible una vez, dar de baja con reasignación total (RF-47) y desempeño con las metas.
// Criterio de aceptación de W1: «El Admin crea ejecutivos».
const react_1 = require("react");
const api_1 = require("../lib/api");
const PanelShell_1 = __importDefault(require("./PanelShell"));
const ui_1 = require("./ui");
const ESTADOS = {
    activo: 'Activo',
    bloqueado: 'Bloqueado',
    desactivado: 'Desactivado',
};
function IslaEjecutivos() {
    const [ejecutivos, setEjecutivos] = (0, react_1.useState)(null);
    const [carga, setCarga] = (0, react_1.useState)({});
    const [error, setError] = (0, react_1.useState)(null);
    const [exito, setExito] = (0, react_1.useState)(null);
    const [editando, setEditando] = (0, react_1.useState)(null);
    const [restablecer, setRestablecer] = (0, react_1.useState)(null);
    const [baja, setBaja] = (0, react_1.useState)(null);
    const [passwordVisible, setPasswordVisible] = (0, react_1.useState)(null);
    const cargar = (0, react_1.useCallback)(async () => {
        try {
            const [usuarios, inicio] = await Promise.all([
                api_1.api.get('/v1/admin/usuarios?rol=ejecutivo&limite=200'),
                api_1.api.get('/v1/admin/inicio').catch(() => null),
            ]);
            setEjecutivos(usuarios);
            if (inicio) {
                const mapa = {};
                for (const c of inicio.carga_por_ejecutivo)
                    mapa[c.ejecutivo_id] = c;
                setCarga(mapa);
            }
            setError(null);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }, []);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    async function cambiarEstado(ejecutivo, estado) {
        try {
            await api_1.api.patch(`/v1/admin/usuarios/${ejecutivo.id}/estado`, { estado });
            setExito(`${ejecutivo.correo} quedó ${ESTADOS[estado].toLowerCase()}.`);
            cargar();
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    return ((0, jsx_runtime_1.jsxs)(PanelShell_1.default, { activo: "/ejecutivos", children: [(0, jsx_runtime_1.jsxs)("div", { className: "encabezado-pagina", children: [(0, jsx_runtime_1.jsx)("h1", { children: "Ejecutivos" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: () => setEditando('nuevo'), children: "Crear ejecutivo" })] }), error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, exito ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "exito", children: exito }) : null, passwordVisible ? ((0, jsx_runtime_1.jsxs)(ui_1.Aviso, { tipo: "info", children: ["Contrase\u00F1a de ", (0, jsx_runtime_1.jsx)("strong", { children: passwordVisible.correo }), " (visible una sola vez):", ' ', (0, jsx_runtime_1.jsx)("span", { className: "mono", children: passwordVisible.password }), ". An\u00F3tela y entr\u00E9guela en persona; el ejecutivo deber\u00E1 cambiarla en su primer inicio."] })) : null, (0, jsx_runtime_1.jsx)("div", { className: "tarjeta", children: ejecutivos === null ? ((0, jsx_runtime_1.jsx)(ui_1.Cargando, {})) : ejecutivos.length === 0 ? ((0, jsx_runtime_1.jsx)("p", { className: "tenue", children: "Todav\u00EDa no hay ejecutivos. Cree el primero con el bot\u00F3n de arriba." })) : ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "Nombre" }), (0, jsx_runtime_1.jsx)("th", { children: "Correo" }), (0, jsx_runtime_1.jsx)("th", { children: "WhatsApp" }), (0, jsx_runtime_1.jsx)("th", { children: "Estado" }), (0, jsx_runtime_1.jsx)("th", { children: "Oportunidades" }), (0, jsx_runtime_1.jsx)("th", { children: "Ventas" }), (0, jsx_runtime_1.jsx)("th", { children: "\u00DAltima conexi\u00F3n" }), (0, jsx_runtime_1.jsx)("th", { children: "Acciones" })] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: ejecutivos.map((ejecutivo) => {
                                    const propio = carga[ejecutivo.id];
                                    return ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsxs)("td", { children: [(0, jsx_runtime_1.jsx)("strong", { children: [ejecutivo.nombre, ejecutivo.apellido].filter(Boolean).join(' ') || '—' }), ejecutivo.debe_cambiar_password ? ((0, jsx_runtime_1.jsx)("div", { children: (0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: "dorada", children: "Contrase\u00F1a temporal" }) })) : null] }), (0, jsx_runtime_1.jsx)("td", { children: ejecutivo.correo }), (0, jsx_runtime_1.jsx)("td", { className: "mono", children: ejecutivo.whatsapp }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: ejecutivo.estado === 'activo'
                                                        ? 'verde'
                                                        : ejecutivo.estado === 'bloqueado'
                                                            ? 'dorada'
                                                            : 'roja', children: ESTADOS[ejecutivo.estado] }) }), (0, jsx_runtime_1.jsx)("td", { children: propio ? propio.empresas_activas : '—' }), (0, jsx_runtime_1.jsxs)("td", { children: [propio ? propio.ventas_cerradas : '—', propio ? (0, jsx_runtime_1.jsxs)("div", { className: "tenue", children: [propio.monto_vendido, " USD"] }) : null] }), (0, jsx_runtime_1.jsx)("td", { children: (0, ui_1.fechaHora)(ejecutivo.ultima_conexion) }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => setEditando(ejecutivo), children: "Editar" }), ejecutivo.estado === 'activo' ? ((0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => cambiarEstado(ejecutivo, 'bloqueado'), children: "Bloquear" })) : ((0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => cambiarEstado(ejecutivo, 'activo'), children: "Reactivar" })), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => setRestablecer(ejecutivo), children: "Restablecer contrase\u00F1a" }), (0, jsx_runtime_1.jsx)("button", { className: "boton peligro pequeno", onClick: () => setBaja(ejecutivo), children: "Dar de baja" })] }) })] }, ejecutivo.id));
                                }) })] }) })) }), editando ? ((0, jsx_runtime_1.jsx)(ModalEjecutivo, { ejecutivo: editando === 'nuevo' ? null : editando, onCerrar: () => setEditando(null), onCreado: (correo, password) => {
                    setEditando(null);
                    setPasswordVisible({ correo, password });
                    setExito('Ejecutivo creado. Entregue la contraseña en persona.');
                    cargar();
                }, onEditado: (mensaje) => {
                    setEditando(null);
                    setExito(mensaje);
                    cargar();
                } })) : null, restablecer ? ((0, jsx_runtime_1.jsx)(ModalRestablecer, { ejecutivo: restablecer, onCerrar: () => setRestablecer(null), onListado: (correo, password) => {
                    setRestablecer(null);
                    setPasswordVisible({ correo, password });
                    cargar();
                } })) : null, baja ? ((0, jsx_runtime_1.jsx)(ModalBaja, { ejecutivo: baja, activos: (ejecutivos !== null && ejecutivos !== void 0 ? ejecutivos : []).filter((e) => e.estado === 'activo' && e.id !== baja.id), onCerrar: () => setBaja(null), onListado: (mensaje) => {
                    setBaja(null);
                    setExito(mensaje);
                    cargar();
                } })) : null] }));
}
function ModalEjecutivo(props) {
    var _a, _b, _c, _d, _e, _f, _g, _h, _j, _k, _l, _m, _o, _p, _q, _r, _s, _t;
    const editando = props.ejecutivo !== null;
    const [correo, setCorreo] = (0, react_1.useState)((_b = (_a = props.ejecutivo) === null || _a === void 0 ? void 0 : _a.correo) !== null && _b !== void 0 ? _b : '');
    const [password, setPassword] = (0, react_1.useState)('');
    const [whatsapp, setWhatsapp] = (0, react_1.useState)((_d = (_c = props.ejecutivo) === null || _c === void 0 ? void 0 : _c.whatsapp) !== null && _d !== void 0 ? _d : '+591');
    const [nombre, setNombre] = (0, react_1.useState)((_f = (_e = props.ejecutivo) === null || _e === void 0 ? void 0 : _e.nombre) !== null && _f !== void 0 ? _f : '');
    const [apellido, setApellido] = (0, react_1.useState)((_h = (_g = props.ejecutivo) === null || _g === void 0 ? void 0 : _g.apellido) !== null && _h !== void 0 ? _h : '');
    const [ci, setCi] = (0, react_1.useState)((_k = (_j = props.ejecutivo) === null || _j === void 0 ? void 0 : _j.ci) !== null && _k !== void 0 ? _k : '');
    const [direccion, setDireccion] = (0, react_1.useState)((_m = (_l = props.ejecutivo) === null || _l === void 0 ? void 0 : _l.direccion) !== null && _m !== void 0 ? _m : '');
    const [metaVentas, setMetaVentas] = (0, react_1.useState)((_q = (_p = (_o = props.ejecutivo) === null || _o === void 0 ? void 0 : _o.meta_ventas) === null || _p === void 0 ? void 0 : _p.toString()) !== null && _q !== void 0 ? _q : '');
    const [metaMonto, setMetaMonto] = (0, react_1.useState)((_s = (_r = props.ejecutivo) === null || _r === void 0 ? void 0 : _r.meta_monto) !== null && _s !== void 0 ? _s : '');
    const [error, setError] = (0, react_1.useState)(null);
    const [enviando, setEnviando] = (0, react_1.useState)(false);
    async function guardar() {
        setEnviando(true);
        setError(null);
        try {
            if (editando && props.ejecutivo) {
                await api_1.api.patch(`/v1/admin/usuarios/${props.ejecutivo.id}`, {
                    whatsapp,
                    nombre: nombre || null,
                    apellido: apellido || null,
                    ci: ci || null,
                    direccion: direccion || null,
                    meta_ventas: metaVentas ? Number(metaVentas) : null,
                    meta_monto: metaMonto || null,
                });
                props.onEditado(`Ejecutivo ${correo} actualizado.`);
            }
            else {
                if (password.length < 10) {
                    setError('La contraseña debe tener al menos 10 caracteres.');
                    return;
                }
                await api_1.api.post('/v1/admin/usuarios', {
                    correo,
                    password,
                    rol: 'ejecutivo',
                    whatsapp,
                    nombre: nombre || null,
                    apellido: apellido || null,
                    ci: ci || null,
                    direccion: direccion || null,
                    meta_ventas: metaVentas ? Number(metaVentas) : null,
                    meta_monto: metaMonto || null,
                });
                props.onCreado(correo, password);
            }
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setEnviando(false);
        }
    }
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: editando ? `Editar a ${(_t = props.ejecutivo) === null || _t === void 0 ? void 0 : _t.correo}` : 'Crear ejecutivo', onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, !editando ? ((0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Correo*", children: (0, jsx_runtime_1.jsx)("input", { type: "email", value: correo, onChange: (e) => setCorreo(e.target.value) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Contrase\u00F1a*", ayuda: "M\u00EDnimo 10 caracteres; visible una sola vez al crear.", children: (0, jsx_runtime_1.jsx)("input", { type: "text", value: password, onChange: (e) => setPassword(e.target.value), minLength: 10 }) })] })) : null, (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "WhatsApp*", ayuda: "Con c\u00F3digo de pa\u00EDs: +59170000000", children: (0, jsx_runtime_1.jsx)("input", { value: whatsapp, onChange: (e) => setWhatsapp(e.target.value) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Nombre", children: (0, jsx_runtime_1.jsx)("input", { value: nombre, onChange: (e) => setNombre(e.target.value) }) })] }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Apellido", children: (0, jsx_runtime_1.jsx)("input", { value: apellido, onChange: (e) => setApellido(e.target.value) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "CI", children: (0, jsx_runtime_1.jsx)("input", { value: ci, onChange: (e) => setCi(e.target.value) }) })] }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Direcci\u00F3n", children: (0, jsx_runtime_1.jsx)("input", { value: direccion, onChange: (e) => setDireccion(e.target.value) }) }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Meta de ventas (n.\u00BA)", children: (0, jsx_runtime_1.jsx)("input", { type: "number", min: 0, value: metaVentas, onChange: (e) => setMetaVentas(e.target.value) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Meta de monto (USD)", children: (0, jsx_runtime_1.jsx)("input", { value: metaMonto, onChange: (e) => setMetaMonto(e.target.value), inputMode: "decimal" }) })] }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cancelar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: guardar, disabled: enviando, children: enviando ? 'Guardando…' : editando ? 'Guardar' : 'Crear ejecutivo' })] })] }));
}
function ModalRestablecer(props) {
    const [password, setPassword] = (0, react_1.useState)('');
    const [error, setError] = (0, react_1.useState)(null);
    const [enviando, setEnviando] = (0, react_1.useState)(false);
    async function guardar() {
        setEnviando(true);
        setError(null);
        try {
            const respuesta = await api_1.api.post(`/v1/admin/usuarios/${props.ejecutivo.id}/password`, password ? { password_nueva: password } : {});
            props.onListado(props.ejecutivo.correo, respuesta.password);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setEnviando(false);
        }
    }
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: `Restablecer contraseña de ${props.ejecutivo.correo}`, onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "Se mostrar\u00E1 una sola vez. El ejecutivo deber\u00E1 cambiarla en su pr\u00F3ximo inicio de sesi\u00F3n." }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Contrase\u00F1a nueva (opcional)", ayuda: "Si se deja vac\u00EDa, la API genera una segura.", children: (0, jsx_runtime_1.jsx)("input", { type: "text", value: password, onChange: (e) => setPassword(e.target.value), minLength: 10 }) }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cancelar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: guardar, disabled: enviando, children: enviando ? 'Restableciendo…' : 'Restablecer' })] })] }));
}
function ModalBaja(props) {
    var _a, _b;
    const [destino, setDestino] = (0, react_1.useState)((_b = (_a = props.activos[0]) === null || _a === void 0 ? void 0 : _a.id) !== null && _b !== void 0 ? _b : '');
    const [motivo, setMotivo] = (0, react_1.useState)('');
    const [error, setError] = (0, react_1.useState)(null);
    const [enviando, setEnviando] = (0, react_1.useState)(false);
    async function guardar() {
        setEnviando(true);
        setError(null);
        try {
            const resumen = await api_1.api.post(`/v1/admin/ejecutivos/${props.ejecutivo.id}/baja`, {
                ejecutivo_destino_id: destino,
                motivo,
            });
            props.onListado(`Baja completada en una sola operación: ${resumen.empresas_reasignadas} empresas y ` +
                `${resumen.operaciones_reasignadas} operaciones reasignadas; ` +
                `${resumen.acciones_descartadas} acciones del agente descartadas.`);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setEnviando(false);
        }
    }
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: `Dar de baja a ${props.ejecutivo.correo}`, onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "La baja reasigna en una sola operaci\u00F3n su cartera, bloqueos, negociaciones y tareas al ejecutivo destino, y descarta las acciones pendientes de su agente (RF-47, docs/07)." }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Ejecutivo destino*", children: (0, jsx_runtime_1.jsx)("select", { value: destino, onChange: (e) => setDestino(e.target.value), children: props.activos.map((e) => {
                        var _a;
                        return ((0, jsx_runtime_1.jsxs)("option", { value: e.id, children: [(_a = e.nombre) !== null && _a !== void 0 ? _a : e.correo, " \u00B7 ", e.correo] }, e.id));
                    }) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Motivo*", children: (0, jsx_runtime_1.jsx)("input", { value: motivo, onChange: (e) => setMotivo(e.target.value), maxLength: 400 }) }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cancelar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton peligro", onClick: guardar, disabled: enviando || !destino || !motivo, children: enviando ? 'Dando de baja…' : 'Dar de baja' })] })] }));
}
