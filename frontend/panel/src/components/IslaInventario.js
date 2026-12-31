"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.default = IslaInventario;
const jsx_runtime_1 = require("react/jsx-runtime");
// Plano e inventario (docs/03 §1): plano con los cinco estados, filtros, detalle con
// historial, alta de stands, carga de los 52 de una vez e inhabilitar/habilitar.
// Criterio de aceptación de W1: «El Admin carga los 52 stands y crea ejecutivos».
const react_1 = require("react");
const api_1 = require("../lib/api");
const PanelShell_1 = __importDefault(require("./PanelShell"));
const MapaPlano_1 = __importDefault(require("./MapaPlano"));
const ui_1 = require("./ui");
const ESTADOS = {
    disponible: 'Disponible',
    bloqueado: 'Bloqueado',
    negociacion: 'En negociación',
    reservado: 'Reservado',
    vendido: 'Vendido',
};
function IslaInventario() {
    var _a, _b, _c, _d;
    const [stands, setStands] = (0, react_1.useState)(null);
    const [error, setError] = (0, react_1.useState)(null);
    const [exito, setExito] = (0, react_1.useState)(null);
    const [filtroSector, setFiltroSector] = (0, react_1.useState)('');
    const [filtroEstado, setFiltroEstado] = (0, react_1.useState)('');
    const [seleccionado, setSeleccionado] = (0, react_1.useState)(null);
    const [historial, setHistorial] = (0, react_1.useState)(null);
    const [modal, setModal] = (0, react_1.useState)(null);
    const cargar = (0, react_1.useCallback)(async () => {
        try {
            setStands(await api_1.api.get('/v1/stands'));
            setError(null);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }, []);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    const sectores = (0, react_1.useMemo)(() => [...new Set((stands !== null && stands !== void 0 ? stands : []).map((s) => s.sector))].sort(), [stands]);
    const visibles = (0, react_1.useMemo)(() => (stands !== null && stands !== void 0 ? stands : []).filter((s) => (!filtroSector || s.sector === filtroSector) &&
        (!filtroEstado || (filtroEstado === 'inhabilitado' ? !s.habilitado : s.estado === filtroEstado))), [stands, filtroSector, filtroEstado]);
    const resumen = (0, react_1.useMemo)(() => {
        const cuenta = { disponible: 0, bloqueado: 0, negociacion: 0, reservado: 0, vendido: 0 };
        for (const s of stands !== null && stands !== void 0 ? stands : [])
            cuenta[s.estado] += 1;
        return cuenta;
    }, [stands]);
    async function verHistorial(stand) {
        try {
            setHistorial(await api_1.api.get(`/v1/admin/stands/${stand.id}/historial`));
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    return ((0, jsx_runtime_1.jsxs)(PanelShell_1.default, { activo: "/inventario", children: [(0, jsx_runtime_1.jsxs)("div", { className: "encabezado-pagina", children: [(0, jsx_runtime_1.jsx)("h1", { children: "Plano e inventario" }), (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: () => setModal('lote'), children: "Cargar 52 stands" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: () => setModal('crear'), children: "Crear stand" })] })] }), error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, exito ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "exito", children: exito }) : null, (0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)("div", { className: "rejilla", style: { marginBottom: '1rem' }, children: ['disponible', 'bloqueado', 'negociacion', 'reservado', 'vendido'].map((e) => ((0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: ESTADOS[e] }), (0, jsx_runtime_1.jsx)("div", { style: { fontSize: '1.4rem', fontWeight: 700 }, children: resumen[e] })] }, e))) }), (0, jsx_runtime_1.jsxs)("div", { className: "leyenda", children: [(0, jsx_runtime_1.jsx)("span", { className: "l-disponible", children: "Disponible" }), (0, jsx_runtime_1.jsx)("span", { className: "l-bloqueado", children: "Bloqueado" }), (0, jsx_runtime_1.jsx)("span", { className: "l-negociacion", children: "En negociaci\u00F3n" }), (0, jsx_runtime_1.jsx)("span", { className: "l-reservado", children: "Reservado" }), (0, jsx_runtime_1.jsx)("span", { className: "l-vendido", children: "Vendido" }), (0, jsx_runtime_1.jsx)("span", { className: "l-inhabilitado", children: "Inhabilitado" })] }), (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", style: { marginBottom: '1rem' }, children: [(0, jsx_runtime_1.jsxs)("select", { value: filtroSector, onChange: (e) => setFiltroSector(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "", children: "Todos los sectores" }), sectores.map((s) => ((0, jsx_runtime_1.jsx)("option", { value: s, children: s }, s)))] }), (0, jsx_runtime_1.jsxs)("select", { value: filtroEstado, onChange: (e) => setFiltroEstado(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "", children: "Todos los estados" }), Object.entries(ESTADOS).map(([clave, nombre]) => ((0, jsx_runtime_1.jsx)("option", { value: clave, children: nombre }, clave))), (0, jsx_runtime_1.jsx)("option", { value: "inhabilitado", children: "Inhabilitados" })] }), (0, jsx_runtime_1.jsxs)("span", { className: "tenue", children: [visibles.length, " stands a la vista"] })] }), stands === null ? ((0, jsx_runtime_1.jsx)(ui_1.Cargando, {})) : ((0, jsx_runtime_1.jsx)(MapaPlano_1.default, { stands: (stands !== null && stands !== void 0 ? stands : []).map((s) => {
                            var _a;
                            return ({
                                id: s.id,
                                codigo: s.codigo,
                                numero: s.numero,
                                sector: s.sector,
                                precio: Number((_a = s.precio_fijo) !== null && _a !== void 0 ? _a : Number(s.area) * Number(s.precio_m2)),
                                estado: s.estado,
                                habilitado: s.habilitado,
                            });
                        }), modo: "detalle", resaltado: (_a = seleccionado === null || seleccionado === void 0 ? void 0 : seleccionado.id) !== null && _a !== void 0 ? _a : null, filtroEstado: filtroEstado, filtroSector: filtroSector, onClickStand: (mapa) => {
                            var _a;
                            const completo = (_a = (stands !== null && stands !== void 0 ? stands : []).find((s) => s.id === mapa.id)) !== null && _a !== void 0 ? _a : null;
                            setSeleccionado(completo);
                            setHistorial(null);
                        } }))] }), seleccionado ? ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsxs)("div", { className: "encabezado-pagina", children: [(0, jsx_runtime_1.jsxs)("h2", { children: ["Stand ", seleccionado.codigo, " \u00B7 ", seleccionado.sector] }), (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => verHistorial(seleccionado), children: "Historial" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => setModal('editar'), children: "Editar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => setModal('habilitar'), children: seleccionado.habilitado ? 'Inhabilitar' : 'Habilitar' })] })] }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla", children: [(0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Estado" }), (0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: seleccionado.estado === 'vendido'
                                            ? 'roja'
                                            : seleccionado.estado === 'disponible'
                                                ? 'verde'
                                                : 'dorada', children: ESTADOS[seleccionado.estado] }), ' ', !seleccionado.habilitado ? (0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: "gris", children: "Inhabilitado" }) : null] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Ubicaci\u00F3n" }), (_b = seleccionado.ubicacion) !== null && _b !== void 0 ? _b : '—'] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "\u00C1rea" }), seleccionado.area, " m\u00B2"] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Precio por m\u00B2" }), (0, ui_1.dinero)(seleccionado.precio_m2)] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Precio fijo" }), seleccionado.precio_fijo ? (0, ui_1.dinero)(seleccionado.precio_fijo) : 'No aplica'] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Notas" }), (_c = seleccionado.notas) !== null && _c !== void 0 ? _c : '—'] })] }), historial ? ((0, jsx_runtime_1.jsxs)("div", { style: { marginTop: '1rem' }, children: [(0, jsx_runtime_1.jsx)("h3", { children: "Historial del stand" }), historial.operaciones.length === 0 ? ((0, jsx_runtime_1.jsx)("p", { className: "tenue", children: "Sin operaciones registradas." })) : ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "Operaci\u00F3n" }), (0, jsx_runtime_1.jsx)("th", { children: "Fase" }), (0, jsx_runtime_1.jsx)("th", { children: "Empresa" }), (0, jsx_runtime_1.jsx)("th", { children: "Ejecutivo" }), (0, jsx_runtime_1.jsx)("th", { children: "Precio" }), (0, jsx_runtime_1.jsx)("th", { children: "Paquete" }), (0, jsx_runtime_1.jsx)("th", { children: "Fecha" })] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: historial.operaciones.map((o) => {
                                                var _a;
                                                return ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("td", { className: "mono", children: o.codigo }), (0, jsx_runtime_1.jsx)("td", { children: o.fase }), (0, jsx_runtime_1.jsx)("td", { children: o.empresa }), (0, jsx_runtime_1.jsx)("td", { children: o.ejecutivo }), (0, jsx_runtime_1.jsx)("td", { children: (0, ui_1.dinero)(o.precio) }), (0, jsx_runtime_1.jsx)("td", { children: (_a = o.paquete) !== null && _a !== void 0 ? _a : '—' }), (0, jsx_runtime_1.jsx)("td", { children: (0, ui_1.fechaHora)(o.fecha) })] }, o.codigo));
                                            }) })] }) }))] })) : null] })) : null, modal === 'crear' || modal === 'editar' ? ((0, jsx_runtime_1.jsx)(ModalStand, { stand: modal === 'editar' ? seleccionado : null, onCerrar: () => setModal(null), onListado: (mensaje) => {
                    setModal(null);
                    setExito(mensaje);
                    cargar();
                } })) : null, modal === 'habilitar' && seleccionado ? ((0, jsx_runtime_1.jsx)(ModalHabilitacion, { stand: seleccionado, onCerrar: () => setModal(null), onListado: (mensaje) => {
                    setModal(null);
                    setExito(mensaje);
                    setSeleccionado(null);
                    cargar();
                } })) : null, modal === 'lote' ? ((0, jsx_runtime_1.jsx)(ModalLote, { existentes: (_d = stands === null || stands === void 0 ? void 0 : stands.length) !== null && _d !== void 0 ? _d : 0, onCerrar: () => setModal(null), onListado: (mensaje) => {
                    setModal(null);
                    setExito(mensaje);
                    cargar();
                } })) : null] }));
}
function ModalStand(props) {
    var _a, _b, _c, _d, _e, _f, _g, _h, _j, _k, _l, _m, _o, _p, _q, _r, _s;
    const editando = props.stand !== null;
    const [codigo, setCodigo] = (0, react_1.useState)((_b = (_a = props.stand) === null || _a === void 0 ? void 0 : _a.codigo) !== null && _b !== void 0 ? _b : '');
    const [numero, setNumero] = (0, react_1.useState)(String((_d = (_c = props.stand) === null || _c === void 0 ? void 0 : _c.numero) !== null && _d !== void 0 ? _d : ''));
    const [sector, setSector] = (0, react_1.useState)((_f = (_e = props.stand) === null || _e === void 0 ? void 0 : _e.sector) !== null && _f !== void 0 ? _f : '');
    const [ubicacion, setUbicacion] = (0, react_1.useState)((_h = (_g = props.stand) === null || _g === void 0 ? void 0 : _g.ubicacion) !== null && _h !== void 0 ? _h : '');
    const [area, setArea] = (0, react_1.useState)((_k = (_j = props.stand) === null || _j === void 0 ? void 0 : _j.area) !== null && _k !== void 0 ? _k : '9.00');
    const [precioM2, setPrecioM2] = (0, react_1.useState)((_m = (_l = props.stand) === null || _l === void 0 ? void 0 : _l.precio_m2) !== null && _m !== void 0 ? _m : '98.00');
    const [precioFijo, setPrecioFijo] = (0, react_1.useState)((_p = (_o = props.stand) === null || _o === void 0 ? void 0 : _o.precio_fijo) !== null && _p !== void 0 ? _p : '');
    const [notas, setNotas] = (0, react_1.useState)((_r = (_q = props.stand) === null || _q === void 0 ? void 0 : _q.notas) !== null && _r !== void 0 ? _r : '');
    const [error, setError] = (0, react_1.useState)(null);
    const [enviando, setEnviando] = (0, react_1.useState)(false);
    async function guardar() {
        setEnviando(true);
        setError(null);
        try {
            if (editando && props.stand) {
                await api_1.api.patch(`/v1/admin/stands/${props.stand.id}`, {
                    sector,
                    ubicacion: ubicacion || null,
                    area,
                    precio_m2: precioM2,
                    precio_fijo: precioFijo || null,
                    notas: notas || null,
                    version: props.stand.version,
                });
                props.onListado(`Stand ${props.stand.codigo} actualizado.`);
            }
            else {
                await api_1.api.post('/v1/admin/stands', {
                    codigo,
                    numero: Number(numero),
                    sector,
                    ubicacion: ubicacion || null,
                    area,
                    precio_m2: precioM2,
                    precio_fijo: precioFijo || null,
                    notas: notas || null,
                });
                props.onListado(`Stand ${codigo} creado.`);
            }
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setEnviando(false);
        }
    }
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: editando ? `Editar stand ${(_s = props.stand) === null || _s === void 0 ? void 0 : _s.codigo}` : 'Crear stand', onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, !editando ? ((0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "C\u00F3digo*", children: (0, jsx_runtime_1.jsx)("input", { value: codigo, onChange: (e) => setCodigo(e.target.value), placeholder: "S53", maxLength: 20 }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "N\u00FAmero*", children: (0, jsx_runtime_1.jsx)("input", { type: "number", min: 1, value: numero, onChange: (e) => setNumero(e.target.value) }) })] })) : null, (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Sector*", children: (0, jsx_runtime_1.jsx)("input", { value: sector, onChange: (e) => setSector(e.target.value) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Ubicaci\u00F3n", children: (0, jsx_runtime_1.jsx)("input", { value: ubicacion, onChange: (e) => setUbicacion(e.target.value) }) }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "\u00C1rea (m\u00B2)*", children: (0, jsx_runtime_1.jsx)("input", { value: area, onChange: (e) => setArea(e.target.value), inputMode: "decimal" }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Precio por m\u00B2 (USD)*", children: (0, jsx_runtime_1.jsx)("input", { value: precioM2, onChange: (e) => setPrecioM2(e.target.value), inputMode: "decimal" }) })] }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Precio fijo (opcional)", ayuda: "Si existe, reemplaza \u00E1rea \u00D7 precio por m\u00B2.", children: (0, jsx_runtime_1.jsx)("input", { value: precioFijo, onChange: (e) => setPrecioFijo(e.target.value), inputMode: "decimal" }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Notas", children: (0, jsx_runtime_1.jsx)("textarea", { value: notas, onChange: (e) => setNotas(e.target.value), rows: 2 }) }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cancelar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: guardar, disabled: enviando, children: enviando ? 'Guardando…' : 'Guardar' })] })] }));
}
function ModalHabilitacion(props) {
    const [motivo, setMotivo] = (0, react_1.useState)('');
    const [error, setError] = (0, react_1.useState)(null);
    const [enviando, setEnviando] = (0, react_1.useState)(false);
    const inhabilitando = props.stand.habilitado;
    async function guardar() {
        setEnviando(true);
        setError(null);
        try {
            await api_1.api.patch(`/v1/admin/stands/${props.stand.id}/habilitacion`, {
                habilitado: !inhabilitando,
                motivo: motivo || null,
            });
            props.onListado(`Stand ${props.stand.codigo} ${inhabilitando ? 'inhabilitado' : 'habilitado'}.`);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setEnviando(false);
        }
    }
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: `${inhabilitando ? 'Inhabilitar' : 'Habilitar'} stand ${props.stand.codigo}`, onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, inhabilitando ? ((0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "Solo se puede inhabilitar un stand Disponible (docs/07). El motivo queda en la auditor\u00EDa." })) : null, (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Motivo", children: (0, jsx_runtime_1.jsx)("input", { value: motivo, onChange: (e) => setMotivo(e.target.value), maxLength: 400 }) }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cancelar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: guardar, disabled: enviando, children: enviando ? 'Guardando…' : inhabilitando ? 'Inhabilitar' : 'Habilitar' })] })] }));
}
function ModalLote(props) {
    const [precioM2, setPrecioM2] = (0, react_1.useState)('98.00');
    const [area, setArea] = (0, react_1.useState)('9.00');
    const [sectoresTexto, setSectoresTexto] = (0, react_1.useState)('');
    const [error, setError] = (0, react_1.useState)(null);
    const [enviando, setEnviando] = (0, react_1.useState)(false);
    async function cargarLote() {
        setEnviando(true);
        setError(null);
        try {
            const sectores = sectoresTexto
                .split('\n')
                .map((linea) => linea.trim())
                .filter(Boolean);
            const lista = sectores.length > 0
                ? sectores
                : Array.from({ length: 13 }, (_, i) => `Sector ${i + 1}`);
            const porSector = Math.ceil(52 / lista.length);
            const nuevos = [];
            let numero = 1;
            for (const sector of lista) {
                for (let i = 0; i < porSector && numero <= 52; i += 1) {
                    nuevos.push({
                        codigo: `S${String(numero).padStart(2, '0')}`,
                        numero,
                        sector,
                        area,
                        precio_m2: precioM2,
                    });
                    numero += 1;
                }
            }
            const resultado = await api_1.api.post('/v1/admin/stands/lote', { precio_m2: precioM2, area, stands: nuevos });
            props.onListado(`Carga completada: ${resultado.creados} stands creados, ${resultado.omitidos} omitidos por existir.`);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setEnviando(false);
        }
    }
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: "Cargar los 52 stands", onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, (0, jsx_runtime_1.jsxs)(ui_1.Aviso, { tipo: "info", children: ["Alta de los 52 stands de 9 m\u00B2 de una sola vez (criterio de W1). Los c\u00F3digos que ya existen se omiten: repetir la carga no duplica nada. Actualmente hay ", props.existentes, ' ', "stands."] }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "\u00C1rea (m\u00B2)", children: (0, jsx_runtime_1.jsx)("input", { value: area, onChange: (e) => setArea(e.target.value), inputMode: "decimal" }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Precio por m\u00B2 (USD)", children: (0, jsx_runtime_1.jsx)("input", { value: precioM2, onChange: (e) => setPrecioM2(e.target.value), inputMode: "decimal" }) })] }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Sectores (uno por l\u00EDnea, opcional)", ayuda: "Si se deja vac\u00EDo se crean 13 sectores de 4 stands, numerados S01 a S52.", children: (0, jsx_runtime_1.jsx)("textarea", { value: sectoresTexto, onChange: (e) => setSectoresTexto(e.target.value), rows: 4 }) }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cancelar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: cargarLote, disabled: enviando, children: enviando ? 'Cargando…' : 'Cargar 52 stands' })] })] }));
}
