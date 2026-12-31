"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.default = IslaAgentesIA;
const jsx_runtime_1 = require("react/jsx-runtime");
// Agentes IA (docs/03 §1 «Agentes IA», RF-38 a RF-41, RF-10): bandeja de propuestas con
// aprobar, editar y descartar (nada se aplica sin aprobación), ajustes del agente,
// proveedores con claves que solo se escriben, y gobierno: conocimiento oficial, límites y
// consulta auditada de conversaciones comerciales.
const react_1 = require("react");
const api_1 = require("../lib/api");
const PanelShell_1 = __importDefault(require("./PanelShell"));
const ui_1 = require("./ui");
const NOMBRE_AREA = {
    resumen_diario: 'Resumen diario',
    cartera: 'Cartera',
    cobros: 'Cobros',
    inventario: 'Inventario',
    chat_web: 'Chat web',
    envios: 'Envíos',
    ejecutivos: 'Ejecutivos',
};
const NOMBRE_NIVEL = {
    sugerir: 'Sugerir (solo muestra)',
    preparar: 'Preparar (defecto)',
    automatico: 'Automático (solo alertas, tareas y resumen)',
};
function IslaAgentesIA() {
    const [pestana, setPestana] = (0, react_1.useState)('bandeja');
    const [error, setError] = (0, react_1.useState)(null);
    const [exito, setExito] = (0, react_1.useState)(null);
    return ((0, jsx_runtime_1.jsxs)(PanelShell_1.default, { activo: "/agentes-ia", children: [(0, jsx_runtime_1.jsx)("div", { className: "encabezado-pagina", children: (0, jsx_runtime_1.jsx)("h1", { children: "Agentes IA" }) }), error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, exito ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "exito", children: exito }) : null, (0, jsx_runtime_1.jsxs)("div", { className: "pesta\u00F1as", children: [(0, jsx_runtime_1.jsx)("button", { className: pestana === 'bandeja' ? 'activa' : '', onClick: () => setPestana('bandeja'), children: "Bandeja" }), (0, jsx_runtime_1.jsx)("button", { className: pestana === 'ajustes' ? 'activa' : '', onClick: () => setPestana('ajustes'), children: "Ajustes del agente" }), (0, jsx_runtime_1.jsx)("button", { className: pestana === 'proveedores' ? 'activa' : '', onClick: () => setPestana('proveedores'), children: "Proveedores del Admin" }), (0, jsx_runtime_1.jsx)("button", { className: pestana === 'gobierno' ? 'activa' : '', onClick: () => setPestana('gobierno'), children: "Gobierno" })] }), pestana === 'bandeja' ? (0, jsx_runtime_1.jsx)(PestanaBandeja, { onError: setError, onExito: setExito }) : null, pestana === 'ajustes' ? (0, jsx_runtime_1.jsx)(PestanaAjustes, { onError: setError, onExito: setExito }) : null, pestana === 'proveedores' ? (0, jsx_runtime_1.jsx)(PestanaProveedores, { onError: setError, onExito: setExito }) : null, pestana === 'gobierno' ? (0, jsx_runtime_1.jsx)(PestanaGobierno, { onError: setError, onExito: setExito }) : null] }));
}
function PestanaBandeja(props) {
    const [propuestas, setPropuestas] = (0, react_1.useState)(null);
    const [filtroEstado, setFiltroEstado] = (0, react_1.useState)('propuesta');
    const [analizando, setAnalizando] = (0, react_1.useState)(false);
    const [editando, setEditando] = (0, react_1.useState)(null);
    const cargar = (0, react_1.useCallback)(async () => {
        try {
            const parametros = filtroEstado ? `?estado=${filtroEstado}` : '';
            setPropuestas(await api_1.api.get(`/v1/admin/agente/bandeja${parametros}`));
        }
        catch (e) {
            props.onError((0, ui_1.mensajeDeError)(e));
        }
    }, [filtroEstado]);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    async function analizar() {
        setAnalizando(true);
        try {
            const resultado = await api_1.api.post('/v1/admin/agente/analizar', {});
            props.onExito(resultado.propuestas_generadas === 0
                ? 'Análisis hecho: no hay propuestas nuevas (la idempotencia evita duplicados).'
                : `Análisis hecho: ${resultado.propuestas_generadas} propuestas nuevas en la bandeja.`);
            cargar();
        }
        catch (e) {
            props.onError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setAnalizando(false);
        }
    }
    async function resolver(propuesta, accion) {
        try {
            await api_1.api.post(`/v1/admin/agente/propuestas/${propuesta.id}/resolver`, { accion });
            props.onExito(accion === 'aprobar'
                ? 'Propuesta aprobada: la API ejecutó el efecto y quedó en la auditoría.'
                : 'Propuesta descartada; no se aplicó nada.');
            cargar();
        }
        catch (e) {
            props.onError((0, ui_1.mensajeDeError)(e));
        }
    }
    return ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "El agente propone; usted decide. Nada se aplica sin su aprobaci\u00F3n y todo queda en la auditor\u00EDa (RF-39, docs/08)." }), (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", style: { marginBottom: '1rem' }, children: [(0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: analizar, disabled: analizando, children: analizando ? 'Analizando…' : 'Analizar ahora' }), (0, jsx_runtime_1.jsxs)("select", { value: filtroEstado, onChange: (e) => setFiltroEstado(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "propuesta", children: "Pendientes" }), (0, jsx_runtime_1.jsx)("option", { value: "aprobada", children: "Aprobadas" }), (0, jsx_runtime_1.jsx)("option", { value: "descartada", children: "Descartadas" }), (0, jsx_runtime_1.jsx)("option", { value: "", children: "Todas" })] })] }), propuestas === null ? ((0, jsx_runtime_1.jsx)(ui_1.Cargando, {})) : propuestas.length === 0 ? ((0, jsx_runtime_1.jsx)("p", { className: "tenue", children: "No hay propuestas en esta vista." })) : ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "\u00C1rea" }), (0, jsx_runtime_1.jsx)("th", { children: "Motivo" }), (0, jsx_runtime_1.jsx)("th", { children: "Datos usados" }), (0, jsx_runtime_1.jsx)("th", { children: "Estado" }), (0, jsx_runtime_1.jsx)("th", { children: "Fecha" }), (0, jsx_runtime_1.jsx)("th", { children: "Acciones" })] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: propuestas.map((propuesta) => {
                                var _a, _b;
                                return ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsx)("strong", { children: (_a = NOMBRE_AREA[propuesta.area]) !== null && _a !== void 0 ? _a : propuesta.area }) }), (0, jsx_runtime_1.jsxs)("td", { children: [propuesta.motivo, propuesta.resultado ? (0, jsx_runtime_1.jsx)("div", { className: "tenue", children: propuesta.resultado }) : null] }), (0, jsx_runtime_1.jsx)("td", { className: "tenue", children: (_b = propuesta.datos_usados) !== null && _b !== void 0 ? _b : '—' }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: propuesta.estado === 'propuesta'
                                                    ? 'dorada'
                                                    : propuesta.estado === 'descartada'
                                                        ? 'gris'
                                                        : 'verde', children: propuesta.estado }) }), (0, jsx_runtime_1.jsx)("td", { children: (0, ui_1.fechaHora)(propuesta.creado_en) }), (0, jsx_runtime_1.jsx)("td", { children: propuesta.estado === 'propuesta' ? ((0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton pequeno", onClick: () => resolver(propuesta, 'aprobar'), children: "Aprobar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => setEditando(propuesta), children: "Editar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton peligro pequeno", onClick: () => resolver(propuesta, 'descartar'), children: "Descartar" })] })) : ((0, jsx_runtime_1.jsx)("span", { className: "tenue", children: "Resuelta" })) })] }, propuesta.id));
                            }) })] }) })), editando ? ((0, jsx_runtime_1.jsx)(ModalEditarPropuesta, { propuesta: editando, onCerrar: () => setEditando(null), onListado: (mensaje) => {
                    setEditando(null);
                    props.onExito(mensaje);
                    cargar();
                } })) : null] }));
}
function ModalEditarPropuesta(props) {
    var _a;
    const [motivo, setMotivo] = (0, react_1.useState)(props.propuesta.motivo);
    const [contenido, setContenido] = (0, react_1.useState)(JSON.stringify(props.propuesta.contenido, null, 2));
    const [error, setError] = (0, react_1.useState)(null);
    async function guardar() {
        setError(null);
        try {
            const edicion = JSON.parse(contenido);
            await api_1.api.post(`/v1/admin/agente/propuestas/${props.propuesta.id}/resolver`, {
                accion: 'editar',
                edicion: { ...edicion, motivo },
            });
            props.onListado('Propuesta editada y aprobada con sus cambios, en la auditoría.');
        }
        catch (e) {
            setError(e instanceof SyntaxError ? 'El contenido debe ser JSON válido.' : (0, ui_1.mensajeDeError)(e));
        }
    }
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: `Editar propuesta · ${(_a = NOMBRE_AREA[props.propuesta.area]) !== null && _a !== void 0 ? _a : props.propuesta.area}`, onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Motivo", children: (0, jsx_runtime_1.jsx)("input", { value: motivo, onChange: (e) => setMotivo(e.target.value) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Contenido (JSON)", ayuda: "La edici\u00F3n reemplaza el contenido antes de aplicar.", children: (0, jsx_runtime_1.jsx)("textarea", { rows: 8, className: "mono", value: contenido, onChange: (e) => setContenido(e.target.value) }) }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cancelar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: guardar, children: "Guardar y aprobar" })] })] }));
}
function PestanaAjustes(props) {
    const [ajustes, setAjustes] = (0, react_1.useState)(null);
    const [nivel, setNivel] = (0, react_1.useState)('preparar');
    const [hora, setHora] = (0, react_1.useState)('07:00');
    const [cupo, setCupo] = (0, react_1.useState)('15');
    const cargar = (0, react_1.useCallback)(async () => {
        try {
            const datos = await api_1.api.get('/v1/admin/agente/ajustes');
            setAjustes(datos);
            setNivel(datos.nivel);
            setHora(datos.hora_analisis);
            setCupo(String(datos.cupo_diario));
        }
        catch (e) {
            props.onError((0, ui_1.mensajeDeError)(e));
        }
    }, []);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    async function guardar() {
        try {
            await api_1.api.put('/v1/admin/agente/ajustes', {
                nivel,
                hora_analisis: hora,
                cupo_diario: Number(cupo),
            });
            props.onExito('Ajustes del agente guardados.');
            cargar();
        }
        catch (e) {
            props.onError((0, ui_1.mensajeDeError)(e));
        }
    }
    if (!ajustes)
        return (0, jsx_runtime_1.jsx)(ui_1.Cargando, {});
    return ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Ajustes del agente del Admin" }), (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "Incluso en nivel autom\u00E1tico, el agente solo aplica alertas, tareas y el resumen diario; nunca precios, estados de stands, pagos, cancelaciones ni bloqueos (docs/08)." }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Nivel de autonom\u00EDa", children: (0, jsx_runtime_1.jsx)("select", { value: nivel, onChange: (e) => setNivel(e.target.value), children: Object.entries(NOMBRE_NIVEL).map(([clave, nombre]) => ((0, jsx_runtime_1.jsx)("option", { value: clave, children: nombre }, clave))) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Hora del an\u00E1lisis diario", children: (0, jsx_runtime_1.jsx)("input", { type: "time", value: hora, onChange: (e) => setHora(e.target.value) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Cupo diario de propuestas", children: (0, jsx_runtime_1.jsx)("input", { type: "number", min: 1, max: 200, value: cupo, onChange: (e) => setCupo(e.target.value) }) })] }), (0, jsx_runtime_1.jsx)("div", { className: "fila-acciones", children: (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: guardar, children: "Guardar ajustes" }) })] }));
}
function PestanaProveedores(props) {
    const [estado, setEstado] = (0, react_1.useState)(null);
    const [proveedor, setProveedor] = (0, react_1.useState)('gemini');
    const [clave, setClave] = (0, react_1.useState)('');
    const [modelo, setModelo] = (0, react_1.useState)('');
    const [prioridad, setPrioridad] = (0, react_1.useState)('1');
    const [guardando, setGuardando] = (0, react_1.useState)(false);
    const cargar = (0, react_1.useCallback)(async () => {
        try {
            setEstado(await api_1.api.get('/v1/admin/ia/estado'));
        }
        catch (e) {
            props.onError((0, ui_1.mensajeDeError)(e));
        }
    }, []);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    async function guardarClave() {
        setGuardando(true);
        try {
            await api_1.api.post('/v1/admin/ia/claves', {
                proveedor,
                clave,
                modelo: modelo || null,
                prioridad: Number(prioridad),
            });
            setClave('');
            props.onExito('Clave guardada cifrada en el servidor; no se vuelve a mostrar (RNF-04).');
            cargar();
        }
        catch (e) {
            props.onError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setGuardando(false);
        }
    }
    if (!estado)
        return (0, jsx_runtime_1.jsx)(ui_1.Cargando, {});
    return ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Proveedores de IA del Admin" }), (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "Las claves se guardan cifradas y NUNCA se devuelven al navegador (RNF-04). Sin claves o sin cupo, el agente sigue funcionando con reglas locales." }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla", style: { marginBottom: '1rem' }, children: [(0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Llamadas hoy" }), (0, jsx_runtime_1.jsx)("strong", { children: estado.llamadas_hoy }), " de ", estado.tope_diario] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Nivel \u00B7 Hora" }), (0, jsx_runtime_1.jsxs)("strong", { children: [estado.nivel, " \u00B7 ", estado.hora_analisis] })] })] }), estado.proveedores.length === 0 ? ((0, jsx_runtime_1.jsx)("p", { className: "tenue", children: "Ning\u00FAn proveedor tiene clave todav\u00EDa: el agente trabaja con reglas." })) : ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", style: { marginBottom: '1rem' }, children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "Proveedor" }), (0, jsx_runtime_1.jsx)("th", { children: "Modelo" }), (0, jsx_runtime_1.jsx)("th", { children: "Prioridad" }), (0, jsx_runtime_1.jsx)("th", { children: "Clave" })] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: estado.proveedores.map((p) => {
                                var _a;
                                return ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("td", { children: p.proveedor }), (0, jsx_runtime_1.jsx)("td", { children: (_a = p.modelo) !== null && _a !== void 0 ? _a : '—' }), (0, jsx_runtime_1.jsx)("td", { children: p.prioridad }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: p.clave_definida ? 'verde' : 'gris', children: p.clave_definida ? 'Definida' : 'Sin definir' }) })] }, p.proveedor));
                            }) })] }) })), (0, jsx_runtime_1.jsx)("h3", { children: "Registrar o reemplazar clave" }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Proveedor*", children: (0, jsx_runtime_1.jsxs)("select", { value: proveedor, onChange: (e) => setProveedor(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "gemini", children: "Gemini" }), (0, jsx_runtime_1.jsx)("option", { value: "groq", children: "Groq" }), (0, jsx_runtime_1.jsx)("option", { value: "openrouter", children: "OpenRouter" })] }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Prioridad", children: (0, jsx_runtime_1.jsx)("input", { type: "number", min: 1, max: 10, value: prioridad, onChange: (e) => setPrioridad(e.target.value) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Clave*", ayuda: "Solo se escribe; jam\u00E1s se muestra de nuevo.", children: (0, jsx_runtime_1.jsx)("input", { type: "password", value: clave, onChange: (e) => setClave(e.target.value), autoComplete: "off" }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Modelo (opcional)", children: (0, jsx_runtime_1.jsx)("input", { value: modelo, onChange: (e) => setModelo(e.target.value), maxLength: 120 }) })] }), (0, jsx_runtime_1.jsx)("div", { className: "fila-acciones", children: (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: guardarClave, disabled: guardando || !clave.trim(), children: guardando ? 'Guardando…' : 'Guardar clave' }) })] }));
}
function PestanaGobierno(props) {
    var _a, _b, _c, _d;
    const [conocimiento, setConocimiento] = (0, react_1.useState)(null);
    const [conversaciones, setConversaciones] = (0, react_1.useState)(null);
    const [proveedores, setProveedores] = (0, react_1.useState)({});
    const [nuevo, setNuevo] = (0, react_1.useState)(null);
    const cargar = (0, react_1.useCallback)(async () => {
        try {
            const [listaConocimiento, listaConversaciones] = await Promise.all([
                api_1.api.get('/v1/admin/conocimiento'),
                api_1.api.get('/v1/conversaciones?limite=50'),
            ]);
            setConocimiento(listaConocimiento);
            setConversaciones(listaConversaciones);
        }
        catch (e) {
            props.onError((0, ui_1.mensajeDeError)(e));
        }
    }, []);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    async function publicarConocimiento() {
        if (!nuevo)
            return;
        try {
            await api_1.api.post('/v1/admin/conocimiento', nuevo);
            setNuevo(null);
            props.onExito('Conocimiento oficial publicado; las apps lo consumen.');
            cargar();
        }
        catch (e) {
            props.onError((0, ui_1.mensajeDeError)(e));
        }
    }
    async function alternarConocimiento(entrada) {
        try {
            await api_1.api.patch(`/v1/admin/conocimiento/${entrada.id}`, { activa: !entrada.activa });
            cargar();
        }
        catch (e) {
            props.onError((0, ui_1.mensajeDeError)(e));
        }
    }
    async function guardarProveedores() {
        try {
            await api_1.api.put('/v1/admin/ia/proveedores', proveedores);
            props.onExito('Proveedores permitidos y límites guardados; las apps lo consumen (RF-10).');
        }
        catch (e) {
            props.onError((0, ui_1.mensajeDeError)(e));
        }
    }
    return ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsxs)("div", { className: "encabezado-pagina", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Conocimiento oficial y reglas obligatorias" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: () => setNuevo({ titulo: '', texto: '', obligatorio: false }), children: "Agregar" })] }), (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "Lo que el agente y las apps dan por cierto (RF-10, docs/08)." }), conocimiento === null ? ((0, jsx_runtime_1.jsx)(ui_1.Cargando, {})) : conocimiento.length === 0 ? ((0, jsx_runtime_1.jsx)("p", { className: "tenue", children: "Sin conocimiento publicado." })) : ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "T\u00EDtulo" }), (0, jsx_runtime_1.jsx)("th", { children: "Texto" }), (0, jsx_runtime_1.jsx)("th", { children: "Obligatorio" }), (0, jsx_runtime_1.jsx)("th", { children: "Estado" }), (0, jsx_runtime_1.jsx)("th", {})] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: conocimiento.map((entrada) => ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsx)("strong", { children: entrada.titulo }) }), (0, jsx_runtime_1.jsx)("td", { children: entrada.texto }), (0, jsx_runtime_1.jsx)("td", { children: entrada.obligatorio ? (0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: "dorada", children: "S\u00ED" }) : 'No' }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: entrada.activa ? 'verde' : 'gris', children: entrada.activa ? 'Activa' : 'Inactiva' }) }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => alternarConocimiento(entrada), children: entrada.activa ? 'Desactivar' : 'Activar' }) })] }, entrada.id))) })] }) }))] }), (0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)("h2", { children: "L\u00EDmites y proveedores permitidos" }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Proveedores permitidos", ayuda: "gemini, groq, openrouter separados por coma.", children: (0, jsx_runtime_1.jsx)("input", { value: ((_a = proveedores.permitidos) !== null && _a !== void 0 ? _a : []).join(', '), onChange: (e) => setProveedores((p) => ({
                                        ...p,
                                        permitidos: e.target.value.split(',').map((s) => s.trim()).filter(Boolean),
                                    })), placeholder: "gemini, groq, openrouter" }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Tiempo m\u00E1ximo de respuesta (s)", children: (0, jsx_runtime_1.jsx)("input", { type: "number", min: 5, max: 120, value: (_b = proveedores.tiempo_max_respuesta_s) !== null && _b !== void 0 ? _b : '', onChange: (e) => setProveedores((p) => ({ ...p, tiempo_max_respuesta_s: Number(e.target.value) || undefined })) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Tope diario por ejecutivo", children: (0, jsx_runtime_1.jsx)("input", { type: "number", min: 1, max: 500, value: (_c = proveedores.tope_llamadas_diarias_ejecutivo) !== null && _c !== void 0 ? _c : '', onChange: (e) => setProveedores((p) => ({
                                        ...p,
                                        tope_llamadas_diarias_ejecutivo: Number(e.target.value) || undefined,
                                    })) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Tope diario del Admin", children: (0, jsx_runtime_1.jsx)("input", { type: "number", min: 1, max: 500, value: (_d = proveedores.tope_llamadas_diarias_admin) !== null && _d !== void 0 ? _d : '', onChange: (e) => setProveedores((p) => ({
                                        ...p,
                                        tope_llamadas_diarias_admin: Number(e.target.value) || undefined,
                                    })) }) })] }), (0, jsx_runtime_1.jsx)("div", { className: "fila-acciones", children: (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: guardarProveedores, children: "Guardar l\u00EDmites" }) })] }), (0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Consulta auditada de conversaciones comerciales" }), (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "Cada consulta queda registrada en la auditor\u00EDa (docs/08). Los datos personales se sanitizan antes de cualquier env\u00EDo a la IA (RNF-05)." }), conversaciones === null ? ((0, jsx_runtime_1.jsx)(ui_1.Cargando, {})) : conversaciones.length === 0 ? ((0, jsx_runtime_1.jsx)("p", { className: "tenue", children: "Sin conversaciones registradas por las apps todav\u00EDa." })) : ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", style: { maxHeight: '16rem', overflowY: 'auto' }, children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "Fecha" }), (0, jsx_runtime_1.jsx)("th", { children: "Direcci\u00F3n" }), (0, jsx_runtime_1.jsx)("th", { children: "Texto" }), (0, jsx_runtime_1.jsx)("th", { children: "Respondido por" })] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: conversaciones.map((c) => ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("td", { children: (0, ui_1.fechaHora)(c.fecha) }), (0, jsx_runtime_1.jsx)("td", { children: c.direccion }), (0, jsx_runtime_1.jsx)("td", { children: c.texto }), (0, jsx_runtime_1.jsx)("td", { children: c.respondido_por })] }, c.id))) })] }) }))] }), nuevo ? ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: "Agregar conocimiento oficial", onCerrar: () => setNuevo(null), children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "T\u00EDtulo*", children: (0, jsx_runtime_1.jsx)("input", { value: nuevo.titulo, onChange: (e) => setNuevo({ ...nuevo, titulo: e.target.value }), maxLength: 160 }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Texto*", children: (0, jsx_runtime_1.jsx)("textarea", { rows: 4, value: nuevo.texto, onChange: (e) => setNuevo({ ...nuevo, texto: e.target.value }), maxLength: 4000 }) }), (0, jsx_runtime_1.jsxs)("label", { style: { display: 'flex', gap: '0.4rem', alignItems: 'center', marginBottom: '1rem' }, children: [(0, jsx_runtime_1.jsx)("input", { type: "checkbox", checked: nuevo.obligatorio, onChange: (e) => setNuevo({ ...nuevo, obligatorio: e.target.checked }) }), "Regla obligatoria"] }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: () => setNuevo(null), children: "Cancelar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: publicarConocimiento, disabled: !nuevo.titulo.trim() || !nuevo.texto.trim(), children: "Publicar" })] })] })) : null] }));
}
