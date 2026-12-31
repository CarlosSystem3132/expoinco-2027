"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.default = IslaEmpresas;
const jsx_runtime_1 = require("react/jsx-runtime");
// Empresas (docs/03 §1, RF-02): lista con filtros, alta, ficha flotante con resumen,
// seguimiento, reasignar/descartar/limpiar, importación CSV en 4 pasos y exportación.
const react_1 = require("react");
const api_1 = require("../lib/api");
const PanelShell_1 = __importDefault(require("./PanelShell"));
const ui_1 = require("./ui");
const TIPOS_SEGUIMIENTO = [
    'invitacion', 'constancia', 'propuesta', 'contrato', 'nutricion', 'llamada', 'reunion', 'whatsapp',
];
function IslaEmpresas() {
    const [empresas, setEmpresas] = (0, react_1.useState)(null);
    const [ejecutivos, setEjecutivos] = (0, react_1.useState)([]);
    const [rubros, setRubros] = (0, react_1.useState)([]);
    const [error, setError] = (0, react_1.useState)(null);
    const [exito, setExito] = (0, react_1.useState)(null);
    const [busqueda, setBusqueda] = (0, react_1.useState)('');
    const [filtroEstado, setFiltroEstado] = (0, react_1.useState)('');
    const [soloSinAsignar, setSoloSinAsignar] = (0, react_1.useState)(false);
    const [nueva, setNueva] = (0, react_1.useState)(false);
    const [importar, setImportar] = (0, react_1.useState)(false);
    const [fichaId, setFichaId] = (0, react_1.useState)(null);
    const cargar = (0, react_1.useCallback)(async () => {
        try {
            const parametros = new URLSearchParams();
            if (busqueda.trim())
                parametros.set('busqueda', busqueda.trim());
            if (filtroEstado)
                parametros.set('estado', filtroEstado);
            if (soloSinAsignar)
                parametros.set('sin_asignar', 'true');
            parametros.set('limite', '300');
            const [lista, usuarios, listaRubros] = await Promise.all([
                api_1.api.get(`/v1/empresas?${parametros.toString()}`),
                api_1.api.get('/v1/admin/usuarios?rol=ejecutivo&limite=200'),
                api_1.api.get('/v1/rubros'),
            ]);
            setEmpresas(lista);
            setEjecutivos(usuarios);
            setRubros(listaRubros);
            setError(null);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }, [busqueda, filtroEstado, soloSinAsignar]);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    const nombreEjecutivo = (0, react_1.useCallback)((id) => {
        var _a;
        if (!id)
            return null;
        const ejecutivo = ejecutivos.find((e) => e.id === id);
        return ejecutivo ? (_a = ejecutivo.nombre) !== null && _a !== void 0 ? _a : ejecutivo.correo : id.slice(0, 8);
    }, [ejecutivos]);
    const nombreRubro = (0, react_1.useCallback)((id) => { var _a, _b; return (id ? (_b = (_a = rubros.find((r) => r.id === id)) === null || _a === void 0 ? void 0 : _a.nombre) !== null && _b !== void 0 ? _b : '—' : '—'); }, [rubros]);
    async function exportarCsv() {
        try {
            const blob = await (0, api_1.descargarConSesion)('/v1/empresas/exportar');
            const url = URL.createObjectURL(blob);
            const enlace = document.createElement('a');
            enlace.href = url;
            enlace.download = 'empresas.csv';
            enlace.click();
            URL.revokeObjectURL(url);
            setExito('Exportación descargada.');
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    async function descargarModelo() {
        try {
            const blob = await (0, api_1.descargarConSesion)('/v1/empresas/modelo-csv');
            const url = URL.createObjectURL(blob);
            const enlace = document.createElement('a');
            enlace.href = url;
            enlace.download = 'modelo-empresas.csv';
            enlace.click();
            URL.revokeObjectURL(url);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    return ((0, jsx_runtime_1.jsxs)(PanelShell_1.default, { activo: "/empresas", children: [(0, jsx_runtime_1.jsxs)("div", { className: "encabezado-pagina", children: [(0, jsx_runtime_1.jsx)("h1", { children: "Empresas" }), (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: descargarModelo, children: "Descargar modelo CSV" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: () => setImportar(true), children: "Importar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: exportarCsv, children: "Exportar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: () => setNueva(true), children: "Nueva empresa" })] })] }), error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, exito ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "exito", children: exito }) : null, (0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", style: { marginBottom: '1rem' }, children: [(0, jsx_runtime_1.jsx)("input", { placeholder: "Buscar por raz\u00F3n social o correo", value: busqueda, onChange: (e) => setBusqueda(e.target.value), style: { minWidth: '16rem' } }), (0, jsx_runtime_1.jsxs)("select", { value: filtroEstado, onChange: (e) => setFiltroEstado(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "", children: "Todos los estados" }), (0, jsx_runtime_1.jsx)("option", { value: "activa", children: "Activas" }), (0, jsx_runtime_1.jsx)("option", { value: "descartada", children: "Descartadas" })] }), (0, jsx_runtime_1.jsxs)("label", { style: { display: 'flex', gap: '0.4rem', alignItems: 'center' }, children: [(0, jsx_runtime_1.jsx)("input", { type: "checkbox", checked: soloSinAsignar, onChange: (e) => setSoloSinAsignar(e.target.checked) }), "Sin asignar"] })] }), empresas === null ? ((0, jsx_runtime_1.jsx)(ui_1.Cargando, {})) : empresas.length === 0 ? ((0, jsx_runtime_1.jsx)("p", { className: "tenue", children: "No hay empresas con ese filtro." })) : ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "Empresa" }), (0, jsx_runtime_1.jsx)("th", { children: "Rubro" }), (0, jsx_runtime_1.jsx)("th", { children: "Ejecutivo" }), (0, jsx_runtime_1.jsx)("th", { children: "Seguimiento" }), (0, jsx_runtime_1.jsx)("th", { children: "Estado" }), (0, jsx_runtime_1.jsx)("th", {})] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: empresas.map((empresa) => {
                                        var _a, _b;
                                        return ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsxs)("td", { children: [(0, jsx_runtime_1.jsx)("strong", { children: empresa.razon_social }), (0, jsx_runtime_1.jsx)("div", { className: "tenue", children: (_b = (_a = empresa.correo) !== null && _a !== void 0 ? _a : empresa.whatsapp) !== null && _b !== void 0 ? _b : '—' })] }), (0, jsx_runtime_1.jsx)("td", { children: nombreRubro(empresa.rubro_id) }), (0, jsx_runtime_1.jsx)("td", { children: empresa.propietario_id ? (nombreEjecutivo(empresa.propietario_id)) : ((0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: "dorada", children: "Sin asignar" })) }), (0, jsx_runtime_1.jsx)("td", { children: empresa.sin_seguimiento ? ((0, jsx_runtime_1.jsx)("span", { className: "tenue", children: "Sin seguimiento" })) : ('Con seguimiento') }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: empresa.estado === 'activa' ? 'verde' : 'gris', children: empresa.estado === 'activa' ? 'Activa' : 'Descartada' }) }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => setFichaId(empresa.id), children: "Ficha" }) })] }, empresa.id));
                                    }) })] }) }))] }), nueva ? ((0, jsx_runtime_1.jsx)(ModalEmpresa, { ejecutivos: ejecutivos.filter((e) => e.estado === 'activo'), rubros: rubros.filter((r) => r.activo), onCerrar: () => setNueva(false), onListado: (mensaje) => {
                    setNueva(false);
                    setExito(mensaje);
                    cargar();
                } })) : null, importar ? ((0, jsx_runtime_1.jsx)(ModalImportar, { ejecutivos: ejecutivos.filter((e) => e.estado === 'activo'), onCerrar: () => setImportar(false), onListado: (mensaje) => {
                    setImportar(false);
                    setExito(mensaje);
                    cargar();
                } })) : null, fichaId ? ((0, jsx_runtime_1.jsx)(PanelFicha, { empresaId: fichaId, ejecutivos: ejecutivos.filter((e) => e.estado === 'activo'), rubros: rubros, nombreEjecutivo: nombreEjecutivo, onCerrar: () => setFichaId(null), onCambio: (mensaje) => {
                    setExito(mensaje);
                    cargar();
                } })) : null] }));
}
function ModalEmpresa(props) {
    const [razonSocial, setRazonSocial] = (0, react_1.useState)('');
    const [correo, setCorreo] = (0, react_1.useState)('');
    const [whatsapp, setWhatsapp] = (0, react_1.useState)('');
    const [telefono, setTelefono] = (0, react_1.useState)('');
    const [nit, setNit] = (0, react_1.useState)('');
    const [rubroId, setRubroId] = (0, react_1.useState)('');
    const [pais, setPais] = (0, react_1.useState)('Bolivia');
    const [departamento, setDepartamento] = (0, react_1.useState)('');
    const [ciudad, setCiudad] = (0, react_1.useState)('');
    const [contactoNombre, setContactoNombre] = (0, react_1.useState)('');
    const [contactoCargo, setContactoCargo] = (0, react_1.useState)('');
    const [asignacion, setAsignacion] = (0, react_1.useState)('automatica');
    const [error, setError] = (0, react_1.useState)(null);
    const [enviando, setEnviando] = (0, react_1.useState)(false);
    async function guardar() {
        setEnviando(true);
        setError(null);
        try {
            await api_1.api.post('/v1/empresas', {
                razon_social: razonSocial,
                correo: correo || null,
                whatsapp: whatsapp || null,
                telefono: telefono || null,
                nit: nit || null,
                rubro_id: rubroId || null,
                pais,
                departamento: departamento || null,
                ciudad: ciudad || null,
                contacto_nombre: contactoNombre || null,
                contacto_cargo: contactoCargo || null,
                ejecutivo_id: asignacion !== 'automatica' && asignacion !== 'sin_asignar' ? asignacion : null,
                sin_asignar: asignacion === 'sin_asignar',
            });
            props.onListado(`Empresa ${razonSocial} creada.`);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setEnviando(false);
        }
    }
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: "Nueva empresa", onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Raz\u00F3n social*", children: (0, jsx_runtime_1.jsx)("input", { value: razonSocial, onChange: (e) => setRazonSocial(e.target.value), maxLength: 200 }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "NIT", children: (0, jsx_runtime_1.jsx)("input", { value: nit, onChange: (e) => setNit(e.target.value), maxLength: 30 }) })] }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Correo*", ayuda: "Correo o WhatsApp, al menos uno (RF-50).", children: (0, jsx_runtime_1.jsx)("input", { type: "email", value: correo, onChange: (e) => setCorreo(e.target.value) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "WhatsApp", children: (0, jsx_runtime_1.jsx)("input", { value: whatsapp, onChange: (e) => setWhatsapp(e.target.value), placeholder: "+59170000000" }) })] }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Tel\u00E9fono", children: (0, jsx_runtime_1.jsx)("input", { value: telefono, onChange: (e) => setTelefono(e.target.value) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Rubro", children: (0, jsx_runtime_1.jsxs)("select", { value: rubroId, onChange: (e) => setRubroId(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "", children: "Sin rubro" }), props.rubros.map((r) => ((0, jsx_runtime_1.jsx)("option", { value: r.id, children: r.nombre }, r.id)))] }) })] }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Pa\u00EDs*", children: (0, jsx_runtime_1.jsx)("input", { value: pais, onChange: (e) => setPais(e.target.value), maxLength: 80 }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Departamento", children: (0, jsx_runtime_1.jsx)("input", { value: departamento, onChange: (e) => setDepartamento(e.target.value) }) })] }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Ciudad", children: (0, jsx_runtime_1.jsx)("input", { value: ciudad, onChange: (e) => setCiudad(e.target.value) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Asignaci\u00F3n", ayuda: "Autom\u00E1tica: al ejecutivo activo con menor cartera (docs/07).", children: (0, jsx_runtime_1.jsxs)("select", { value: asignacion, onChange: (e) => setAsignacion(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "automatica", children: "Autom\u00E1tica (menor cartera)" }), (0, jsx_runtime_1.jsx)("option", { value: "sin_asignar", children: "Dejar sin asignar" }), props.ejecutivos.map((e) => {
                                    var _a;
                                    return ((0, jsx_runtime_1.jsx)("option", { value: e.id, children: (_a = e.nombre) !== null && _a !== void 0 ? _a : e.correo }, e.id));
                                })] }) })] }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Nombre del contacto", children: (0, jsx_runtime_1.jsx)("input", { value: contactoNombre, onChange: (e) => setContactoNombre(e.target.value) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Cargo del contacto", children: (0, jsx_runtime_1.jsx)("input", { value: contactoCargo, onChange: (e) => setContactoCargo(e.target.value) }) })] }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cancelar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: guardar, disabled: enviando || !razonSocial, children: enviando ? 'Guardando…' : 'Crear empresa' })] })] }));
}
function ModalImportar(props) {
    // Importación en 4 pasos de docs/03: carga, asignación, vista previa y confirmación.
    const [paso, setPaso] = (0, react_1.useState)(1);
    const [contenido, setContenido] = (0, react_1.useState)('');
    const [nombreArchivo, setNombreArchivo] = (0, react_1.useState)('');
    const [modo, setModo] = (0, react_1.useState)('equitativa');
    const [ejecutivoId, setEjecutivoId] = (0, react_1.useState)('');
    const [previa, setPrevia] = (0, react_1.useState)(null);
    const [error, setError] = (0, react_1.useState)(null);
    const [enviando, setEnviando] = (0, react_1.useState)(false);
    async function leerArchivo(archivo) {
        if (!archivo)
            return;
        if (archivo.size > 5 * 1024 * 1024) {
            setError('El archivo supera 5 MB (docs/03).');
            return;
        }
        setNombreArchivo(archivo.name);
        setContenido(await archivo.text());
        setError(null);
    }
    async function previsualizar() {
        setEnviando(true);
        setError(null);
        try {
            const respuesta = await api_1.api.post('/v1/empresas/importar', {
                contenido,
                modo_asignacion: modo,
                ejecutivo_id: modo === 'fija' ? ejecutivoId : null,
                confirmar: false,
            });
            setPrevia(respuesta);
            setPaso(3);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setEnviando(false);
        }
    }
    async function confirmar() {
        setEnviando(true);
        setError(null);
        try {
            const respuesta = await api_1.api.post('/v1/empresas/importar', {
                contenido,
                modo_asignacion: modo,
                ejecutivo_id: modo === 'fija' ? ejecutivoId : null,
                confirmar: true,
            });
            props.onListado(`Importación completada: ${respuesta.creadas} empresas creadas, ` +
                `${respuesta.duplicadas} duplicadas omitidas, ${respuesta.errores.length} con error.`);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setEnviando(false);
        }
    }
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: `Importar empresas · paso ${paso} de 4`, onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, paso === 1 ? ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "Descargue el modelo CSV desde la lista de empresas. Columnas: empresa, rubro, nombre del contacto, cargo, correo, WhatsApp, tel\u00E9fono, ciudad, pa\u00EDs. M\u00E1ximo 5 MB." }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Archivo CSV*", children: (0, jsx_runtime_1.jsx)("input", { type: "file", accept: ".csv,text/csv", onChange: (e) => { var _a, _b; return leerArchivo((_b = (_a = e.target.files) === null || _a === void 0 ? void 0 : _a[0]) !== null && _b !== void 0 ? _b : null); } }) }), nombreArchivo ? (0, jsx_runtime_1.jsxs)("p", { className: "tenue", children: ["Cargado: ", nombreArchivo] }) : null, (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cancelar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: () => setPaso(2), disabled: !contenido, children: "Siguiente" })] })] })) : null, paso === 2 ? ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Repartir las empresas", children: (0, jsx_runtime_1.jsxs)("select", { value: modo, onChange: (e) => setModo(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "equitativa", children: "Por menor cartera (equitativa)" }), (0, jsx_runtime_1.jsx)("option", { value: "fija", children: "Asigne a un ejecutivo" }), (0, jsx_runtime_1.jsx)("option", { value: "sin_asignar", children: "Dejar sin asignar" })] }) }), modo === 'fija' ? ((0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Ejecutivo*", children: (0, jsx_runtime_1.jsxs)("select", { value: ejecutivoId, onChange: (e) => setEjecutivoId(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "", children: "Elija un ejecutivo" }), props.ejecutivos.map((e) => {
                                    var _a;
                                    return ((0, jsx_runtime_1.jsx)("option", { value: e.id, children: (_a = e.nombre) !== null && _a !== void 0 ? _a : e.correo }, e.id));
                                })] }) })) : null, (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: () => setPaso(1), children: "Atr\u00E1s" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: previsualizar, disabled: enviando || (modo === 'fija' && !ejecutivoId), children: enviando ? 'Analizando…' : 'Ver vista previa' })] })] })) : null, paso === 3 && previa ? ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsxs)("div", { className: "rejilla", children: [(0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "V\u00E1lidas" }), (0, jsx_runtime_1.jsx)("div", { style: { fontSize: '1.4rem', fontWeight: 700 }, children: previa.validas })] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Duplicadas" }), (0, jsx_runtime_1.jsx)("div", { style: { fontSize: '1.4rem', fontWeight: 700 }, children: previa.duplicadas })] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Errores" }), (0, jsx_runtime_1.jsx)("div", { style: { fontSize: '1.4rem', fontWeight: 700 }, children: previa.errores.length })] })] }), previa.errores.length > 0 ? ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", style: { maxHeight: '12rem', overflowY: 'auto' }, children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "L\u00EDnea" }), (0, jsx_runtime_1.jsx)("th", { children: "Motivo" })] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: previa.errores.map((e) => ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("td", { children: e.linea }), (0, jsx_runtime_1.jsx)("td", { children: e.motivo })] }, e.linea))) })] }) })) : null, (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "La vista previa no guard\u00F3 nada. Confirme para importar las v\u00E1lidas." }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: () => setPaso(2), children: "Atr\u00E1s" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: () => setPaso(4), children: "Siguiente" })] })] })) : null, paso === 4 && previa ? ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsxs)(ui_1.Aviso, { tipo: "info", children: ["Se crear\u00E1n ", previa.validas, " empresas con asignaci\u00F3n", ' ', modo === 'equitativa' ? 'equitativa por menor cartera' : modo === 'fija' ? 'fija' : 'sin asignar', ";", ' ', previa.duplicadas, " duplicadas se omitir\u00E1n."] }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: () => setPaso(3), children: "Atr\u00E1s" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: confirmar, disabled: enviando || previa.validas === 0, children: enviando ? 'Importando…' : 'Confirmar importación' })] })] })) : null] }));
}
function PanelFicha(props) {
    var _a, _b, _c;
    const [ficha, setFicha] = (0, react_1.useState)(null);
    const [pestana, setPestana] = (0, react_1.useState)('resumen');
    const [error, setError] = (0, react_1.useState)(null);
    const [destinoReasignar, setDestinoReasignar] = (0, react_1.useState)('');
    const [motivoDescarte, setMotivoDescarte] = (0, react_1.useState)('');
    const [tipoSeguimiento, setTipoSeguimiento] = (0, react_1.useState)('llamada');
    const [resultadoSeguimiento, setResultadoSeguimiento] = (0, react_1.useState)('');
    const [ocupado, setOcupado] = (0, react_1.useState)(false);
    const cargar = (0, react_1.useCallback)(async () => {
        try {
            setFicha(await api_1.api.get(`/v1/empresas/${props.empresaId}`));
            setError(null);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }, [props.empresaId]);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    const nombreRubro = (0, react_1.useMemo)(() => (id) => { var _a, _b; return (id ? (_b = (_a = props.rubros.find((r) => r.id === id)) === null || _a === void 0 ? void 0 : _a.nombre) !== null && _b !== void 0 ? _b : '—' : '—'); }, [props.rubros]);
    async function ejecutar(accion, mensaje) {
        setOcupado(true);
        setError(null);
        try {
            await accion();
            await cargar();
            props.onCambio(mensaje);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setOcupado(false);
        }
    }
    const empresa = ficha === null || ficha === void 0 ? void 0 : ficha.empresa;
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: empresa ? empresa.razon_social : 'Ficha de empresa', onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, !ficha || !empresa ? ((0, jsx_runtime_1.jsx)(ui_1.Cargando, {})) : ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsxs)("div", { className: "pesta\u00F1as", children: [(0, jsx_runtime_1.jsx)("button", { className: pestana === 'resumen' ? 'activa' : '', onClick: () => setPestana('resumen'), children: "Resumen" }), (0, jsx_runtime_1.jsx)("button", { className: pestana === 'seguimiento' ? 'activa' : '', onClick: () => setPestana('seguimiento'), children: "Seguimiento" }), (0, jsx_runtime_1.jsx)("button", { className: pestana === 'reasignar' ? 'activa' : '', onClick: () => setPestana('reasignar'), children: "Reasignar" })] }), pestana === 'resumen' ? ((0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Raz\u00F3n social" }), empresa.razon_social] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "NIT" }), (_a = empresa.nit) !== null && _a !== void 0 ? _a : '—'] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Contacto" }), empresa.contactos[0]
                                        ? `${empresa.contactos[0].nombre}${empresa.contactos[0].cargo ? ` · ${empresa.contactos[0].cargo}` : ''}`
                                        : '—'] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Rubro" }), nombreRubro(empresa.rubro_id)] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Correo" }), (_b = empresa.correo) !== null && _b !== void 0 ? _b : '—'] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "WhatsApp" }), (_c = empresa.whatsapp) !== null && _c !== void 0 ? _c : '—'] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Pa\u00EDs \u00B7 Departamento \u00B7 Ciudad" }), [empresa.pais, empresa.departamento, empresa.ciudad].filter(Boolean).join(' · ')] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Ejecutivo" }), empresa.propietario_id ? props.nombreEjecutivo(empresa.propietario_id) : 'Sin asignar'] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Origen" }), empresa.origen] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Estado" }), (0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: empresa.estado === 'activa' ? 'verde' : 'gris', children: empresa.estado === 'activa' ? 'Activa' : 'Descartada' }), empresa.motivo_descarte ? (0, jsx_runtime_1.jsx)("div", { className: "tenue", children: empresa.motivo_descarte }) : null] })] })) : null, pestana === 'seguimiento' ? ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", style: { marginBottom: '0.8rem' }, children: [(0, jsx_runtime_1.jsx)("select", { value: tipoSeguimiento, onChange: (e) => setTipoSeguimiento(e.target.value), children: TIPOS_SEGUIMIENTO.map((t) => ((0, jsx_runtime_1.jsx)("option", { value: t, children: t }, t))) }), (0, jsx_runtime_1.jsx)("input", { placeholder: "Resultado (opcional)", value: resultadoSeguimiento, onChange: (e) => setResultadoSeguimiento(e.target.value), style: { flex: 1 } }), (0, jsx_runtime_1.jsx)("button", { className: "boton pequeno", disabled: ocupado, onClick: () => ejecutar(() => api_1.api.post(`/v1/empresas/${empresa.id}/seguimiento`, {
                                            tipo: tipoSeguimiento,
                                            resultado: resultadoSeguimiento || null,
                                        }), 'Seguimiento registrado.'), children: "Registrar" })] }), ficha.seguimiento.length === 0 ? ((0, jsx_runtime_1.jsx)("p", { className: "tenue", children: "Sin seguimientos todav\u00EDa." })) : ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", style: { maxHeight: '12rem', overflowY: 'auto' }, children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "Tipo" }), (0, jsx_runtime_1.jsx)("th", { children: "Resultado" }), (0, jsx_runtime_1.jsx)("th", { children: "Fecha" })] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: ficha.seguimiento.map((s) => {
                                                var _a;
                                                return ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("td", { children: s.tipo }), (0, jsx_runtime_1.jsx)("td", { children: (_a = s.resultado) !== null && _a !== void 0 ? _a : '—' }), (0, jsx_runtime_1.jsx)("td", { children: (0, ui_1.fechaHora)(s.fecha) })] }, s.id));
                                            }) })] }) })), ficha.ventas.length > 0 ? ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsx)("h3", { style: { marginTop: '1rem' }, children: "Ventas" }), (0, jsx_runtime_1.jsx)("ul", { children: ficha.ventas.map((v) => ((0, jsx_runtime_1.jsxs)("li", { children: [(0, jsx_runtime_1.jsx)("span", { className: "mono", children: v.codigo }), " \u00B7 ", v.fase, " \u00B7 ", v.total, " \u00B7", ' ', (0, ui_1.fechaHora)(v.fecha)] }, v.id))) })] })) : null] })) : null, pestana === 'reasignar' ? ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Reasignar a", children: (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", children: [(0, jsx_runtime_1.jsxs)("select", { value: destinoReasignar, onChange: (e) => setDestinoReasignar(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "", children: "Sin asignar" }), props.ejecutivos.map((e) => {
                                                    var _a;
                                                    return ((0, jsx_runtime_1.jsx)("option", { value: e.id, children: (_a = e.nombre) !== null && _a !== void 0 ? _a : e.correo }, e.id));
                                                })] }), (0, jsx_runtime_1.jsx)("button", { className: "boton pequeno", disabled: ocupado, onClick: () => ejecutar(() => api_1.api.post(`/v1/empresas/${empresa.id}/reasignar`, {
                                                ejecutivo_id: destinoReasignar || null,
                                            }), 'Empresa reasignada.'), children: "Reasignar" })] }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Descartar con motivo", children: (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", children: [(0, jsx_runtime_1.jsx)("input", { value: motivoDescarte, onChange: (e) => setMotivoDescarte(e.target.value), maxLength: 400, style: { flex: 1 } }), (0, jsx_runtime_1.jsx)("button", { className: "boton peligro pequeno", disabled: ocupado || !motivoDescarte.trim() || empresa.estado === 'descartada', onClick: () => ejecutar(() => api_1.api.post(`/v1/empresas/${empresa.id}/descartar`, { motivo: motivoDescarte }), 'Empresa descartada.'), children: "Descartar" })] }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Limpiar seguimiento", ayuda: "Deja la empresa como \u00ABSin seguimiento\u00BB (docs/03).", children: (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", disabled: ocupado, onClick: () => ejecutar(() => api_1.api.post(`/v1/empresas/${empresa.id}/limpiar-seguimiento`, {}), 'Seguimiento limpiado.'), children: "Limpiar seguimiento" }) })] })) : null] })), (0, jsx_runtime_1.jsx)("div", { className: "modal-acciones", children: (0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cerrar" }) })] }));
}
