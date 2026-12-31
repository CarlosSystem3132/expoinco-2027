"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.default = IslaPlantillas;
const jsx_runtime_1 = require("react/jsx-runtime");
// Plantillas (docs/03 §1, RF-06, docs/09): lista con tipo, versión, predeterminada y estado;
// crear, editar por bloques con cláusulas bloqueables, publicar, restaurar, archivar,
// predeterminar, duplicar, y el tema de marca (logo, colores, encabezado y pie).
const react_1 = require("react");
const api_1 = require("../lib/api");
const PanelShell_1 = __importDefault(require("./PanelShell"));
const ui_1 = require("./ui");
const TIPOS = {
    constancia: 'Constancia',
    invitacion_correo: 'Invitación (correo)',
    invitacion: 'Invitación',
    propuesta: 'Propuesta',
    contrato: 'Contrato',
    nutricion: 'Nutrición',
};
// Variables permitidas de docs/09, con formato {{grupo.campo}}. La API rechaza cualquier
// otra (templates/variables.py): el editor solo ofrece las válidas.
const VARIABLES = [
    'empresa.razon_social', 'empresa.nit', 'empresa.rubro', 'empresa.ciudad', 'empresa.pais',
    'contacto.nombre', 'contacto.cargo', 'contacto.saludo', 'contacto.correo', 'contacto.whatsapp',
    'stand.codigo', 'stand.zona', 'stand.tipo', 'stand.area_m2', 'stand.precio_base',
    'stand.precio_m2', 'stand.precio_m2_fmt', 'stand.beneficios_estandar',
    'paquete.nombre', 'paquete.precio', 'paquete.beneficios',
    'total.precio_stand', 'total.precio_paquete', 'total.precio_aplicado', 'total.descuento',
    'total.final',
    'moneda',
    'ejecutivo.nombre', 'ejecutivo.cargo', 'ejecutivo.whatsapp', 'ejecutivo.correo',
    'evento.nombre', 'evento.fecha', 'evento.fecha_larga', 'evento.anio', 'evento.lugar',
    'documento.codigo', 'documento.fecha_emision', 'documento.fecha_emision_larga',
    'documento.validez_hasta', 'documento.titulo', 'documento.asunto',
    'remitente.razon_social', 'remitente.nit', 'remitente.datos_legales', 'remitente.correo',
    'remitente.direccion', 'remitente.contacto', 'remitente.ciudad', 'remitente.whatsapp',
    'remitente.whatsapp_url', 'remitente.telefono_fijo', 'remitente.mapa_url',
    'marca.nombre', 'marca.subtitulo', 'marca.firma_pie',
    'sitio.url', 'condiciones.vigencia', 'condiciones.pago', 'qr.qr_svg',
];
function IslaPlantillas() {
    const [plantillas, setPlantillas] = (0, react_1.useState)(null);
    const [error, setError] = (0, react_1.useState)(null);
    const [exito, setExito] = (0, react_1.useState)(null);
    const [nueva, setNueva] = (0, react_1.useState)(false);
    const [editando, setEditando] = (0, react_1.useState)(null);
    const [marca, setMarca] = (0, react_1.useState)(null);
    const cargar = (0, react_1.useCallback)(async () => {
        try {
            const [lista, tema] = await Promise.all([
                api_1.api.get('/v1/plantillas?solo_publicadas=false'),
                api_1.api.get('/v1/marca'),
            ]);
            setPlantillas(lista);
            setMarca(tema);
            setError(null);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }, []);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    async function accion(accionApi, mensaje) {
        setError(null);
        try {
            await accionApi();
            setExito(mensaje);
            cargar();
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    return ((0, jsx_runtime_1.jsxs)(PanelShell_1.default, { activo: "/plantillas", children: [(0, jsx_runtime_1.jsxs)("div", { className: "encabezado-pagina", children: [(0, jsx_runtime_1.jsx)("h1", { children: "Plantillas" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: () => setNueva(true), children: "Nueva plantilla" })] }), error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, exito ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "exito", children: exito }) : null, (0, jsx_runtime_1.jsxs)(ui_1.Aviso, { tipo: "info", children: ["Los documentos solo se generan desde versiones publicadas (docs/09). Las variables usan el formato ", '{{grupo.campo}}', ", por ejemplo ", '{{empresa.razon_social}}', ": el editor solo inserta las de la lista permitida y la API rechaza cualquier otra."] }), (0, jsx_runtime_1.jsx)("div", { className: "tarjeta", children: plantillas === null ? ((0, jsx_runtime_1.jsx)(ui_1.Cargando, {})) : plantillas.length === 0 ? ((0, jsx_runtime_1.jsx)("p", { className: "tenue", children: "No hay plantillas todav\u00EDa. Cree las de constancia, invitaci\u00F3n, propuesta, contrato y nutrici\u00F3n, y publ\u00EDquelas para que el sistema pueda generar documentos." })) : ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "Nombre" }), (0, jsx_runtime_1.jsx)("th", { children: "Tipo" }), (0, jsx_runtime_1.jsx)("th", { children: "Versiones" }), (0, jsx_runtime_1.jsx)("th", { children: "Predeterminada" }), (0, jsx_runtime_1.jsx)("th", { children: "Acciones" })] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: plantillas.map((plantilla) => {
                                    var _a;
                                    return ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsxs)("td", { children: [(0, jsx_runtime_1.jsx)("strong", { children: plantilla.nombre }), (0, jsx_runtime_1.jsx)("div", { className: "tenue", children: plantilla.layout })] }), (0, jsx_runtime_1.jsx)("td", { children: (_a = TIPOS[plantilla.tipo]) !== null && _a !== void 0 ? _a : plantilla.tipo }), (0, jsx_runtime_1.jsx)("td", { children: plantilla.versiones
                                                    .slice()
                                                    .sort((a, b) => b.numero - a.numero)
                                                    .map((v) => ((0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", style: { marginBottom: '0.25rem' }, children: [(0, jsx_runtime_1.jsxs)("span", { children: ["v", v.numero, ' ', (0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: v.estado === 'publicada' ? 'verde' : v.estado === 'borrador' ? 'dorada' : 'gris', children: v.estado })] }), v.estado === 'borrador' ? ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => setEditando({ plantilla, version: v }), children: "Editar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton pequeno", onClick: () => accion(() => api_1.api.post(`/v1/admin/plantillas/versiones/${v.id}/publicar`, {}), `Versión v${v.numero} publicada.`), children: "Publicar" })] })) : null, v.estado === 'archivada' ? ((0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => accion(() => api_1.api.post(`/v1/admin/plantillas/versiones/${v.id}/restaurar`, {}), `Versión v${v.numero} restaurada como borrador.`), children: "Restaurar" })) : null] }, v.id))) }), (0, jsx_runtime_1.jsx)("td", { children: plantilla.predeterminada ? ((0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: "verde", children: "Predeterminada" })) : ((0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => accion(() => api_1.api.post(`/v1/admin/plantillas/${plantilla.id}/predeterminar`, {}), `${plantilla.nombre} quedó como predeterminada de su tipo.`), children: "Predeterminar" })) }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => accion(() => api_1.api.post(`/v1/admin/plantillas/${plantilla.id}/versiones`, {
                                                                bloques: [{ tipo: 'texto', contenido: 'Nuevo contenido', bloqueado: false }],
                                                            }), 'Nueva versión borrador creada; edítela y publíquela.'), children: "Nueva versi\u00F3n" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => accion(() => api_1.api.post(`/v1/admin/plantillas/${plantilla.id}/archivar`, {}), `${plantilla.nombre} archivada.`), children: "Archivar" })] }) })] }, plantilla.id));
                                }) })] }) })) }), marca ? (0, jsx_runtime_1.jsx)(SeccionMarca, { marca: marca, onGuardado: (mensaje) => { setExito(mensaje); cargar(); } }) : null, nueva ? ((0, jsx_runtime_1.jsx)(ModalNuevaPlantilla, { onCerrar: () => setNueva(false), onListado: (mensaje) => {
                    setNueva(false);
                    setExito(mensaje);
                    cargar();
                } })) : null, editando ? ((0, jsx_runtime_1.jsx)(ModalEditarVersion, { plantilla: editando.plantilla, version: editando.version, onCerrar: () => setEditando(null), onListado: (mensaje) => {
                    setEditando(null);
                    setExito(mensaje);
                    cargar();
                } })) : null] }));
}
function ModalNuevaPlantilla(props) {
    const [nombre, setNombre] = (0, react_1.useState)('');
    const [tipo, setTipo] = (0, react_1.useState)('constancia');
    const [layout, setLayout] = (0, react_1.useState)('membrete');
    const [asunto, setAsunto] = (0, react_1.useState)('');
    const [bloques, setBloques] = (0, react_1.useState)([{ tipo: 'texto', contenido: '', bloqueado: false }]);
    const [error, setError] = (0, react_1.useState)(null);
    const [enviando, setEnviando] = (0, react_1.useState)(false);
    async function guardar() {
        setEnviando(true);
        setError(null);
        try {
            await api_1.api.post('/v1/admin/plantillas', {
                nombre,
                tipo,
                layout,
                asunto: asunto || null,
                bloques: bloques.filter((b) => b.contenido.trim()),
            });
            props.onListado(`Plantilla ${nombre} creada como borrador; publíquela para usarla.`);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setEnviando(false);
        }
    }
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: "Nueva plantilla", onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Nombre*", children: (0, jsx_runtime_1.jsx)("input", { value: nombre, onChange: (e) => setNombre(e.target.value), maxLength: 160 }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Tipo*", children: (0, jsx_runtime_1.jsx)("select", { value: tipo, onChange: (e) => setTipo(e.target.value), children: Object.entries(TIPOS).map(([clave, texto]) => ((0, jsx_runtime_1.jsx)("option", { value: clave, children: texto }, clave))) }) })] }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Dise\u00F1o", children: (0, jsx_runtime_1.jsxs)("select", { value: layout, onChange: (e) => setLayout(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "membrete", children: "Membrete" }), (0, jsx_runtime_1.jsx)("option", { value: "invitacion", children: "Invitaci\u00F3n" }), (0, jsx_runtime_1.jsx)("option", { value: "texto_plano", children: "Texto plano (correo)" })] }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Asunto (solo correos)", children: (0, jsx_runtime_1.jsx)("input", { value: asunto, onChange: (e) => setAsunto(e.target.value), maxLength: 250 }) })] }), (0, jsx_runtime_1.jsx)(EditorBloques, { bloques: bloques, onCambio: setBloques }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cancelar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: guardar, disabled: enviando || !nombre.trim() || !bloques.some((b) => b.contenido.trim()), children: enviando ? 'Creando…' : 'Crear plantilla' })] })] }));
}
function ModalEditarVersion(props) {
    const [bloques, setBloques] = (0, react_1.useState)(() => parsearBloques(props.version.bloques));
    const [error, setError] = (0, react_1.useState)(null);
    const [enviando, setEnviando] = (0, react_1.useState)(false);
    async function guardar() {
        setEnviando(true);
        setError(null);
        try {
            await api_1.api.patch(`/v1/plantillas/versiones/${props.version.id}/cuerpo`, {
                bloques: bloques.filter((b) => b.contenido.trim()),
            });
            props.onListado('Cuerpo guardado. Publique la versión para que el sistema la use.');
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setEnviando(false);
        }
    }
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: `Editar ${props.plantilla.nombre} · v${props.version.numero}`, onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, (0, jsx_runtime_1.jsx)(EditorBloques, { bloques: bloques, onCambio: setBloques }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cancelar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: guardar, disabled: enviando, children: enviando ? 'Guardando…' : 'Guardar cuerpo' })] })] }));
}
function parsearBloques(bruto) {
    try {
        const datos = JSON.parse(bruto);
        if (Array.isArray(datos)) {
            return datos.map((b) => {
                var _a, _b;
                return ({
                    tipo: (_a = b.tipo) !== null && _a !== void 0 ? _a : 'texto',
                    contenido: (_b = b.contenido) !== null && _b !== void 0 ? _b : '',
                    bloqueado: Boolean(b.bloqueado),
                });
            });
        }
    }
    catch {
        // Cuerpo antiguo en texto plano: se vuelve un solo bloque.
    }
    return [{ tipo: 'texto', contenido: bruto, bloqueado: false }];
}
function EditorBloques(props) {
    function cambiar(indice, cambio) {
        props.onCambio(props.bloques.map((b, i) => (i === indice ? { ...b, ...cambio } : b)));
    }
    function insertarVariable(indice, variable) {
        cambiar(indice, {
            contenido: `${props.bloques[indice].contenido}{{${variable}}}`,
        });
    }
    return ((0, jsx_runtime_1.jsxs)(ui_1.Campo, { etiqueta: "Cuerpo por bloques*", ayuda: "Las cl\u00E1usulas bloqueadas no se editan al cambiar el cuerpo (docs/09).", children: [props.bloques.map((bloque, indice) => ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", style: { padding: '0.6rem', marginBottom: '0.6rem' }, children: [(0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", style: { marginBottom: '0.4rem' }, children: [(0, jsx_runtime_1.jsxs)("select", { value: bloque.tipo, onChange: (e) => cambiar(indice, { tipo: e.target.value }), disabled: bloque.bloqueado, children: [(0, jsx_runtime_1.jsx)("option", { value: "texto", children: "Texto" }), (0, jsx_runtime_1.jsx)("option", { value: "texto_formato", children: "Texto con formato" }), (0, jsx_runtime_1.jsx)("option", { value: "clausula", children: "Cl\u00E1usula" })] }), (0, jsx_runtime_1.jsxs)("label", { style: { display: 'flex', gap: '0.3rem', alignItems: 'center' }, children: [(0, jsx_runtime_1.jsx)("input", { type: "checkbox", checked: bloque.bloqueado, onChange: (e) => cambiar(indice, { bloqueado: e.target.checked }) }), "Bloqueado"] }), (0, jsx_runtime_1.jsxs)("select", { value: "", onChange: (e) => {
                                    if (e.target.value)
                                        insertarVariable(indice, e.target.value);
                                    e.target.value = '';
                                }, disabled: bloque.bloqueado, children: [(0, jsx_runtime_1.jsx)("option", { value: "", children: "Insertar variable\u2026" }), VARIABLES.map((v) => ((0, jsx_runtime_1.jsx)("option", { value: v, children: `{{${v}}}` }, v)))] }), (0, jsx_runtime_1.jsx)("button", { className: "boton peligro pequeno", disabled: props.bloques.length === 1 || bloque.bloqueado, onClick: () => props.onCambio(props.bloques.filter((_, i) => i !== indice)), children: "Quitar" })] }), (0, jsx_runtime_1.jsx)("textarea", { rows: 3, value: bloque.contenido, onChange: (e) => cambiar(indice, { contenido: e.target.value }), disabled: bloque.bloqueado })] }, indice))), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => props.onCambio([...props.bloques, { tipo: 'texto', contenido: '', bloqueado: false }]), children: "Agregar bloque" })] }));
}
function SeccionMarca(props) {
    const [campos, setCampos] = (0, react_1.useState)({});
    const [error, setError] = (0, react_1.useState)(null);
    async function guardar() {
        setError(null);
        try {
            const cuerpo = {};
            for (const [k, v] of Object.entries(campos))
                if (v.trim())
                    cuerpo[k] = v.trim();
            await api_1.api.put('/v1/admin/marca', cuerpo);
            props.onGuardado('Tema de marca publicado: los documentos nuevos lo usan.');
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    const v = (campo) => { var _a, _b; return (_b = (_a = campos[campo]) !== null && _a !== void 0 ? _a : props.marca[campo]) !== null && _b !== void 0 ? _b : ''; };
    return ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Tema de marca" }), error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Nombre en documentos", children: (0, jsx_runtime_1.jsx)("input", { value: v('nombre'), onChange: (e) => setCampos((p) => ({ ...p, nombre: e.target.value })) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Subt\u00EDtulo", children: (0, jsx_runtime_1.jsx)("input", { value: v('subtitulo'), onChange: (e) => setCampos((p) => ({ ...p, subtitulo: e.target.value })) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Firma al pie", children: (0, jsx_runtime_1.jsx)("input", { value: v('firma_pie'), onChange: (e) => setCampos((p) => ({ ...p, firma_pie: e.target.value })) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Color primario", children: (0, jsx_runtime_1.jsx)("input", { value: v('color_primario'), onChange: (e) => setCampos((p) => ({ ...p, color_primario: e.target.value })), placeholder: "#F5B301" }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Color secundario", children: (0, jsx_runtime_1.jsx)("input", { value: v('color_secundario'), onChange: (e) => setCampos((p) => ({ ...p, color_secundario: e.target.value })), placeholder: "#3A3A3A" }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Color oscuro", children: (0, jsx_runtime_1.jsx)("input", { value: v('color_oscuro'), onChange: (e) => setCampos((p) => ({ ...p, color_oscuro: e.target.value })), placeholder: "#0D0D0D" }) })] }), (0, jsx_runtime_1.jsx)("div", { className: "fila-acciones", children: (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: guardar, children: "Publicar tema" }) })] }));
}
