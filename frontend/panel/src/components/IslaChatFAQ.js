"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.default = IslaChatFAQ;
const jsx_runtime_1 = require("react/jsx-runtime");
// Chat y FAQ (docs/03 §1, RF-09 y RF-16): preguntas frecuentes con prueba y activación,
// configuración del chat del sitio e historial de conversaciones web.
const react_1 = require("react");
const api_1 = require("../lib/api");
const PanelShell_1 = __importDefault(require("./PanelShell"));
const ui_1 = require("./ui");
function IslaChatFAQ() {
    const [pestana, setPestana] = (0, react_1.useState)('preguntas');
    const [error, setError] = (0, react_1.useState)(null);
    const [exito, setExito] = (0, react_1.useState)(null);
    return ((0, jsx_runtime_1.jsxs)(PanelShell_1.default, { activo: "/chat-faq", children: [(0, jsx_runtime_1.jsx)("div", { className: "encabezado-pagina", children: (0, jsx_runtime_1.jsx)("h1", { children: "Chat y FAQ" }) }), error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, exito ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "exito", children: exito }) : null, (0, jsx_runtime_1.jsxs)("div", { className: "pesta\u00F1as", children: [(0, jsx_runtime_1.jsx)("button", { className: pestana === 'preguntas' ? 'activa' : '', onClick: () => setPestana('preguntas'), children: "Preguntas" }), (0, jsx_runtime_1.jsx)("button", { className: pestana === 'configuracion' ? 'activa' : '', onClick: () => setPestana('configuracion'), children: "Configuraci\u00F3n" }), (0, jsx_runtime_1.jsx)("button", { className: pestana === 'historial' ? 'activa' : '', onClick: () => setPestana('historial'), children: "Historial" })] }), pestana === 'preguntas' ? (0, jsx_runtime_1.jsx)(PestanaPreguntas, { onError: setError, onExito: setExito }) : null, pestana === 'configuracion' ? (0, jsx_runtime_1.jsx)(PestanaConfiguracion, { onError: setError, onExito: setExito }) : null, pestana === 'historial' ? (0, jsx_runtime_1.jsx)(PestanaHistorial, { onError: setError }) : null] }));
}
function PestanaPreguntas(props) {
    const [preguntas, setPreguntas] = (0, react_1.useState)(null);
    const [editando, setEditando] = (0, react_1.useState)(null);
    const [prueba, setPrueba] = (0, react_1.useState)('');
    const [resultadoPrueba, setResultadoPrueba] = (0, react_1.useState)(null);
    const cargar = (0, react_1.useCallback)(async () => {
        try {
            setPreguntas(await api_1.api.get('/v1/admin/faq'));
        }
        catch (e) {
            props.onError((0, ui_1.mensajeDeError)(e));
        }
    }, []);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    async function activar(pregunta) {
        try {
            await api_1.api.post(`/v1/admin/faq/${pregunta.id}/activacion?activa=${!pregunta.activa}`, {});
            props.onExito(`Pregunta ${pregunta.activa ? 'desactivada' : 'activada'}.`);
            cargar();
        }
        catch (e) {
            props.onError((0, ui_1.mensajeDeError)(e));
        }
    }
    async function probar() {
        var _a, _b;
        try {
            const resultado = await api_1.api.post('/v1/admin/faq/probar', { pregunta: prueba });
            setResultadoPrueba((_b = (_a = resultado.respuesta) !== null && _a !== void 0 ? _a : resultado.mensaje) !== null && _b !== void 0 ? _b : 'Sin coincidencia: respondería el mensaje por defecto.');
        }
        catch (e) {
            props.onError((0, ui_1.mensajeDeError)(e));
        }
    }
    return ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "El chat del sitio responde con estas preguntas, sin IA (RF-16). Solo las activas se muestran al p\u00FAblico." }), (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", style: { marginBottom: '1rem' }, children: [(0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: () => setEditando('nueva'), children: "Nueva pregunta" }), (0, jsx_runtime_1.jsx)("input", { placeholder: "Probar una pregunta como si fuera un visitante", value: prueba, onChange: (e) => setPrueba(e.target.value), style: { minWidth: '18rem' } }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: probar, disabled: prueba.trim().length < 2, children: "Probar" })] }), resultadoPrueba ? (0, jsx_runtime_1.jsxs)(ui_1.Aviso, { tipo: "info", children: ["Respuesta del chat: ", resultadoPrueba] }) : null, preguntas === null ? ((0, jsx_runtime_1.jsx)(ui_1.Cargando, {})) : preguntas.length === 0 ? ((0, jsx_runtime_1.jsx)("p", { className: "tenue", children: "Todav\u00EDa no hay preguntas frecuentes." })) : ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "Pregunta" }), (0, jsx_runtime_1.jsx)("th", { children: "Respuesta" }), (0, jsx_runtime_1.jsx)("th", { children: "Palabras clave" }), (0, jsx_runtime_1.jsx)("th", { children: "Estado" }), (0, jsx_runtime_1.jsx)("th", { children: "Acciones" })] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: preguntas.map((pregunta) => {
                                var _a;
                                return ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsx)("strong", { children: pregunta.pregunta }) }), (0, jsx_runtime_1.jsx)("td", { children: pregunta.respuesta }), (0, jsx_runtime_1.jsx)("td", { className: "tenue", children: (_a = pregunta.palabras_clave) !== null && _a !== void 0 ? _a : '—' }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: pregunta.activa ? 'verde' : 'gris', children: pregunta.activa ? 'Activa' : 'Inactiva' }) }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => setEditando(pregunta), children: "Editar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => activar(pregunta), children: pregunta.activa ? 'Desactivar' : 'Activar' })] }) })] }, pregunta.id));
                            }) })] }) })), editando ? ((0, jsx_runtime_1.jsx)(ModalPregunta, { pregunta: editando === 'nueva' ? null : editando, onCerrar: () => setEditando(null), onListado: (mensaje) => {
                    setEditando(null);
                    props.onExito(mensaje);
                    cargar();
                } })) : null] }));
}
function ModalPregunta(props) {
    var _a, _b, _c, _d, _e, _f, _g, _h;
    const editando = props.pregunta !== null;
    const [pregunta, setPregunta] = (0, react_1.useState)((_b = (_a = props.pregunta) === null || _a === void 0 ? void 0 : _a.pregunta) !== null && _b !== void 0 ? _b : '');
    const [respuesta, setRespuesta] = (0, react_1.useState)((_d = (_c = props.pregunta) === null || _c === void 0 ? void 0 : _c.respuesta) !== null && _d !== void 0 ? _d : '');
    const [palabrasClave, setPalabrasClave] = (0, react_1.useState)((_f = (_e = props.pregunta) === null || _e === void 0 ? void 0 : _e.palabras_clave) !== null && _f !== void 0 ? _f : '');
    const [activa, setActiva] = (0, react_1.useState)((_h = (_g = props.pregunta) === null || _g === void 0 ? void 0 : _g.activa) !== null && _h !== void 0 ? _h : true);
    const [error, setError] = (0, react_1.useState)(null);
    async function guardar() {
        setError(null);
        try {
            if (editando && props.pregunta) {
                await api_1.api.patch(`/v1/admin/faq/${props.pregunta.id}`, {
                    pregunta,
                    respuesta,
                    palabras_clave: palabrasClave || null,
                    activa,
                });
                props.onListado('Pregunta actualizada.');
            }
            else {
                await api_1.api.post('/v1/admin/faq', {
                    pregunta,
                    respuesta,
                    palabras_clave: palabrasClave || null,
                    activa,
                });
                props.onListado('Pregunta creada.');
            }
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: editando ? 'Editar pregunta' : 'Nueva pregunta', onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Pregunta*", children: (0, jsx_runtime_1.jsx)("input", { value: pregunta, onChange: (e) => setPregunta(e.target.value), maxLength: 300 }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Respuesta*", children: (0, jsx_runtime_1.jsx)("textarea", { rows: 3, value: respuesta, onChange: (e) => setRespuesta(e.target.value), maxLength: 1200 }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Palabras clave", ayuda: "Separadas por coma; mejoran la coincidencia del chat.", children: (0, jsx_runtime_1.jsx)("input", { value: palabrasClave, onChange: (e) => setPalabrasClave(e.target.value), maxLength: 300 }) }), (0, jsx_runtime_1.jsxs)("label", { style: { display: 'flex', gap: '0.4rem', alignItems: 'center', marginBottom: '1rem' }, children: [(0, jsx_runtime_1.jsx)("input", { type: "checkbox", checked: activa, onChange: (e) => setActiva(e.target.checked) }), "Activa (visible en el chat del sitio)"] }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cancelar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: guardar, disabled: !pregunta.trim() || !respuesta.trim(), children: "Guardar" })] })] }));
}
function PestanaConfiguracion(props) {
    const [config, setConfig] = (0, react_1.useState)(null);
    const [campos, setCampos] = (0, react_1.useState)({});
    const cargar = (0, react_1.useCallback)(async () => {
        try {
            setConfig(await api_1.api.get('/v1/admin/chat/config'));
        }
        catch (e) {
            props.onError((0, ui_1.mensajeDeError)(e));
        }
    }, []);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    async function guardar() {
        var _a, _b, _c, _d;
        try {
            await api_1.api.put('/v1/admin/chat/config', {
                mensaje_sin_coincidencia: (_a = campos.mensaje_sin_coincidencia) !== null && _a !== void 0 ? _a : config === null || config === void 0 ? void 0 : config.mensaje_sin_coincidencia,
                caracteres_por_mensaje: Number((_b = campos.caracteres_por_mensaje) !== null && _b !== void 0 ? _b : config === null || config === void 0 ? void 0 : config.caracteres_por_mensaje),
                mensajes_por_ip: Number((_c = campos.mensajes_por_ip) !== null && _c !== void 0 ? _c : config === null || config === void 0 ? void 0 : config.mensajes_por_ip),
                ventana_minutos: Number((_d = campos.ventana_minutos) !== null && _d !== void 0 ? _d : config === null || config === void 0 ? void 0 : config.ventana_minutos),
            });
            props.onExito('Configuración del chat guardada; el sitio la usa de inmediato.');
            cargar();
        }
        catch (e) {
            props.onError((0, ui_1.mensajeDeError)(e));
        }
    }
    if (!config)
        return (0, jsx_runtime_1.jsx)(ui_1.Cargando, {});
    const v = (campo) => { var _a; return (_a = campos[campo]) !== null && _a !== void 0 ? _a : String(config[campo]); };
    return ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Configuraci\u00F3n del chat del sitio" }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Mensaje sin coincidencia", children: (0, jsx_runtime_1.jsx)("textarea", { rows: 2, value: v('mensaje_sin_coincidencia'), onChange: (e) => setCampos((p) => ({ ...p, mensaje_sin_coincidencia: e.target.value })), maxLength: 500 }) }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Caracteres por mensaje", children: (0, jsx_runtime_1.jsx)("input", { type: "number", min: 50, max: 2000, value: v('caracteres_por_mensaje'), onChange: (e) => setCampos((p) => ({ ...p, caracteres_por_mensaje: e.target.value })) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Mensajes por IP", children: (0, jsx_runtime_1.jsx)("input", { type: "number", min: 1, max: 200, value: v('mensajes_por_ip'), onChange: (e) => setCampos((p) => ({ ...p, mensajes_por_ip: e.target.value })) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Ventana (minutos)", children: (0, jsx_runtime_1.jsx)("input", { type: "number", min: 1, max: 120, value: v('ventana_minutos'), onChange: (e) => setCampos((p) => ({ ...p, ventana_minutos: e.target.value })) }) })] }), (0, jsx_runtime_1.jsx)("div", { className: "fila-acciones", children: (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: guardar, children: "Guardar configuraci\u00F3n" }) })] }));
}
function PestanaHistorial(props) {
    const [chats, setChats] = (0, react_1.useState)(null);
    const [abierto, setAbierto] = (0, react_1.useState)(null);
    (0, react_1.useEffect)(() => {
        api_1.api
            .get('/v1/admin/chats?limite=100')
            .then(setChats)
            .catch((e) => props.onError((0, ui_1.mensajeDeError)(e)));
    }, []);
    return ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "Historial del chat del sitio: fecha, intenci\u00F3n, derivaci\u00F3n y texto (RF-09)." }), chats === null ? ((0, jsx_runtime_1.jsx)(ui_1.Cargando, {})) : chats.length === 0 ? ((0, jsx_runtime_1.jsx)("p", { className: "tenue", children: "Sin conversaciones todav\u00EDa." })) : ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "Fecha" }), (0, jsx_runtime_1.jsx)("th", { children: "Intenci\u00F3n" }), (0, jsx_runtime_1.jsx)("th", { children: "Derivada" }), (0, jsx_runtime_1.jsx)("th", { children: "Mensajes" }), (0, jsx_runtime_1.jsx)("th", {})] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: chats.map((chat) => {
                                var _a;
                                return ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("td", { children: (0, ui_1.fechaHora)(chat.fecha) }), (0, jsx_runtime_1.jsx)("td", { children: (_a = chat.intencion) !== null && _a !== void 0 ? _a : '—' }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: chat.derivada ? 'dorada' : 'gris', children: chat.derivada ? 'Derivada' : 'No' }) }), (0, jsx_runtime_1.jsx)("td", { children: chat.mensajes.length }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => setAbierto(chat), children: "Ver" }) })] }, chat.id));
                            }) })] }) })), abierto ? ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: "Conversaci\u00F3n del chat", onCerrar: () => setAbierto(null), children: [abierto.mensajes.map((m, i) => ((0, jsx_runtime_1.jsxs)("p", { children: [(0, jsx_runtime_1.jsxs)("strong", { children: [m.autor === 'visitante' ? 'Visitante' : 'Chat', ":"] }), " ", m.texto] }, i))), (0, jsx_runtime_1.jsx)("div", { className: "modal-acciones", children: (0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: () => setAbierto(null), children: "Cerrar" }) })] })) : null] }));
}
