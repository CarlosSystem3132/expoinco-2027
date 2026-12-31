"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.default = IslaPaquetes;
const jsx_runtime_1 = require("react/jsx-runtime");
// Paquetes (docs/03 §1, RF-05): lista, creación, edición con beneficios por stand
// incluido ordenables, activar/desactivar y reordenar. Con ventas no se elimina (la API
// lo rechaza y aquí se explica).
const react_1 = require("react");
const api_1 = require("../lib/api");
const PanelShell_1 = __importDefault(require("./PanelShell"));
const ui_1 = require("./ui");
function IslaPaquetes() {
    const [paquetes, setPaquetes] = (0, react_1.useState)(null);
    const [error, setError] = (0, react_1.useState)(null);
    const [exito, setExito] = (0, react_1.useState)(null);
    const [editando, setEditando] = (0, react_1.useState)(null);
    const cargar = (0, react_1.useCallback)(async () => {
        try {
            setPaquetes(await api_1.api.get('/v1/paquetes'));
            setError(null);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }, []);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    async function activar(paquete) {
        try {
            await api_1.api.patch(`/v1/admin/paquetes/${paquete.id}`, { activo: !paquete.activo });
            setExito(`Paquete ${paquete.nombre} ${paquete.activo ? 'desactivado' : 'activado'}.`);
            cargar();
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    async function mover(indice, direccion) {
        if (!paquetes)
            return;
        const destino = indice + direccion;
        if (destino < 0 || destino >= paquetes.length)
            return;
        const copia = [...paquetes];
        [copia[indice], copia[destino]] = [copia[destino], copia[indice]];
        try {
            await api_1.api.post('/v1/admin/paquetes/orden', { orden: copia.map((p) => p.id) });
            setExito('Orden actualizado.');
            cargar();
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    async function eliminar(paquete) {
        setError(null);
        try {
            await api_1.api.delete(`/v1/admin/paquetes/${paquete.id}`);
            setExito(`Paquete ${paquete.nombre} eliminado.`);
            cargar();
        }
        catch (e) {
            if (e instanceof api_1.ErrorApi && e.codigo === 'paquete_con_ventas') {
                setError(`El paquete ${paquete.nombre} tiene ventas: no se elimina, se desactiva (docs/03). Use «Desactivar».`);
            }
            else {
                setError((0, ui_1.mensajeDeError)(e));
            }
        }
    }
    return ((0, jsx_runtime_1.jsxs)(PanelShell_1.default, { activo: "/paquetes", children: [(0, jsx_runtime_1.jsxs)("div", { className: "encabezado-pagina", children: [(0, jsx_runtime_1.jsx)("h1", { children: "Paquetes" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: () => setEditando('nuevo'), children: "Crear paquete" })] }), error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, exito ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "exito", children: exito }) : null, (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "Precios iniciales de docs/07 y docs/11 \u00A77.1: B\u00E1sico 882 (1 stand), Oro 1.800 (1 stand), Platino 2.850 (2 stands), Diamante 3.800 (3 stands). El Admin los edita aqu\u00ED (RF-05). El B\u00E1sico no se anuncia en el sitio porque todo stand lo incluye por defecto (docs/11 \u00A711.3)." }), (0, jsx_runtime_1.jsx)("div", { className: "tarjeta", children: paquetes === null ? ((0, jsx_runtime_1.jsx)(ui_1.Cargando, {})) : ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "Orden" }), (0, jsx_runtime_1.jsx)("th", { children: "Nombre" }), (0, jsx_runtime_1.jsx)("th", { children: "Precio" }), (0, jsx_runtime_1.jsx)("th", { children: "Stands incluidos" }), (0, jsx_runtime_1.jsx)("th", { children: "Beneficios" }), (0, jsx_runtime_1.jsx)("th", { children: "Estado" }), (0, jsx_runtime_1.jsx)("th", { children: "Acciones" })] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: paquetes.map((paquete, indice) => {
                                    var _a;
                                    return ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => mover(indice, -1), disabled: indice === 0, children: "\u2191" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => mover(indice, 1), disabled: indice === paquetes.length - 1, children: "\u2193" })] }) }), (0, jsx_runtime_1.jsxs)("td", { children: [(0, jsx_runtime_1.jsx)("strong", { children: paquete.nombre }), (0, jsx_runtime_1.jsx)("div", { className: "tenue", children: (_a = paquete.descripcion) !== null && _a !== void 0 ? _a : '—' })] }), (0, jsx_runtime_1.jsx)("td", { children: (0, ui_1.dinero)(paquete.precio) }), (0, jsx_runtime_1.jsx)("td", { children: paquete.stands_incluidos }), (0, jsx_runtime_1.jsx)("td", { children: paquete.beneficios.length === 0 ? ((0, jsx_runtime_1.jsx)("span", { className: "tenue", children: "Sin beneficios" })) : ((0, jsx_runtime_1.jsx)("ul", { style: { margin: 0, paddingLeft: '1.1rem' }, children: paquete.beneficios.map((b, i) => ((0, jsx_runtime_1.jsxs)("li", { children: [paquete.stands_incluidos > 1 ? (0, jsx_runtime_1.jsxs)("strong", { children: ["Stand ", b.posicion_stand, ": "] }) : null, b.texto] }, i))) })) }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: paquete.activo ? 'verde' : 'gris', children: paquete.activo ? 'Activo' : 'Inactivo' }) }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => setEditando(paquete), children: "Editar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => activar(paquete), children: paquete.activo ? 'Desactivar' : 'Activar' }), (0, jsx_runtime_1.jsx)("button", { className: "boton peligro pequeno", onClick: () => eliminar(paquete), children: "Eliminar" })] }) })] }, paquete.id));
                                }) })] }) })) }), editando ? ((0, jsx_runtime_1.jsx)(ModalPaquete, { paquete: editando === 'nuevo' ? null : editando, onCerrar: () => setEditando(null), onListado: (mensaje) => {
                    setEditando(null);
                    setExito(mensaje);
                    cargar();
                } })) : null] }));
}
function ModalPaquete(props) {
    var _a, _b, _c, _d, _e, _f, _g, _h, _j, _k, _l, _m;
    const editando = props.paquete !== null;
    const [nombre, setNombre] = (0, react_1.useState)((_b = (_a = props.paquete) === null || _a === void 0 ? void 0 : _a.nombre) !== null && _b !== void 0 ? _b : '');
    const [descripcion, setDescripcion] = (0, react_1.useState)((_d = (_c = props.paquete) === null || _c === void 0 ? void 0 : _c.descripcion) !== null && _d !== void 0 ? _d : '');
    const [precio, setPrecio] = (0, react_1.useState)((_f = (_e = props.paquete) === null || _e === void 0 ? void 0 : _e.precio) !== null && _f !== void 0 ? _f : '');
    const [standsIncluidos, setStandsIncluidos] = (0, react_1.useState)((_h = (_g = props.paquete) === null || _g === void 0 ? void 0 : _g.stands_incluidos) !== null && _h !== void 0 ? _h : 1);
    const [activo, setActivo] = (0, react_1.useState)((_k = (_j = props.paquete) === null || _j === void 0 ? void 0 : _j.activo) !== null && _k !== void 0 ? _k : true);
    const [beneficios, setBeneficios] = (0, react_1.useState)(((_l = props.paquete) === null || _l === void 0 ? void 0 : _l.beneficios.length)
        ? props.paquete.beneficios
        : [{ posicion_stand: 1, texto: '', orden: 0 }]);
    const [error, setError] = (0, react_1.useState)(null);
    const [enviando, setEnviando] = (0, react_1.useState)(false);
    function cambiarStands(cantidad) {
        setStandsIncluidos(cantidad);
        // Un beneficio editable por cada stand incluido (docs/03).
        setBeneficios((previos) => {
            const nuevos = [...previos];
            for (let posicion = 1; posicion <= cantidad; posicion += 1) {
                if (!nuevos.some((b) => b.posicion_stand === posicion)) {
                    nuevos.push({ posicion_stand: posicion, texto: '', orden: posicion });
                }
            }
            return nuevos.filter((b) => b.posicion_stand <= cantidad);
        });
    }
    async function guardar() {
        setEnviando(true);
        setError(null);
        const beneficiosLimpios = beneficios
            .filter((b) => b.texto.trim())
            .map((b, indice) => ({ posicion_stand: b.posicion_stand, texto: b.texto.trim(), orden: indice }));
        try {
            if (editando && props.paquete) {
                await api_1.api.patch(`/v1/admin/paquetes/${props.paquete.id}`, {
                    nombre,
                    descripcion: descripcion || null,
                    precio,
                    stands_incluidos: standsIncluidos,
                    activo,
                    beneficios: beneficiosLimpios,
                });
                props.onListado(`Paquete ${nombre} actualizado.`);
            }
            else {
                await api_1.api.post('/v1/admin/paquetes', {
                    nombre,
                    descripcion: descripcion || null,
                    precio,
                    stands_incluidos: standsIncluidos,
                    activo,
                    beneficios: beneficiosLimpios,
                });
                props.onListado(`Paquete ${nombre} creado.`);
            }
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setEnviando(false);
        }
    }
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: editando ? `Editar paquete ${(_m = props.paquete) === null || _m === void 0 ? void 0 : _m.nombre}` : 'Crear paquete', onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Nombre*", children: (0, jsx_runtime_1.jsx)("input", { value: nombre, onChange: (e) => setNombre(e.target.value), maxLength: 60 }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Precio (USD)*", children: (0, jsx_runtime_1.jsx)("input", { value: precio, onChange: (e) => setPrecio(e.target.value), inputMode: "decimal", placeholder: "1800.00" }) })] }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Descripci\u00F3n", children: (0, jsx_runtime_1.jsx)("textarea", { value: descripcion, onChange: (e) => setDescripcion(e.target.value), rows: 2, maxLength: 400 }) }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Stands incluidos*", ayuda: "1, 2 o 3 (docs/03).", children: (0, jsx_runtime_1.jsxs)("select", { value: standsIncluidos, onChange: (e) => cambiarStands(Number(e.target.value)), children: [(0, jsx_runtime_1.jsx)("option", { value: 1, children: "1 stand" }), (0, jsx_runtime_1.jsx)("option", { value: 2, children: "2 stands" }), (0, jsx_runtime_1.jsx)("option", { value: 3, children: "3 stands" })] }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Estado", children: (0, jsx_runtime_1.jsxs)("select", { value: activo ? 'si' : 'no', onChange: (e) => setActivo(e.target.value === 'si'), children: [(0, jsx_runtime_1.jsx)("option", { value: "si", children: "Activo" }), (0, jsx_runtime_1.jsx)("option", { value: "no", children: "Inactivo" })] }) })] }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Beneficios por cada stand incluido*", ayuda: "Se muestran en el sitio y en los documentos; el orden importa.", children: beneficios.map((beneficio, indice) => ((0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", style: { marginBottom: '0.4rem' }, children: [standsIncluidos > 1 ? (0, jsx_runtime_1.jsxs)("span", { className: "tenue", children: ["Stand ", beneficio.posicion_stand] }) : null, (0, jsx_runtime_1.jsx)("input", { value: beneficio.texto, onChange: (e) => setBeneficios((previos) => previos.map((b, i) => (i === indice ? { ...b, texto: e.target.value } : b))), maxLength: 300, style: { flex: 1 }, placeholder: "Ej.: Logotipo en la campa\u00F1a publicitaria" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => setBeneficios((previos) => {
                                if (indice === 0)
                                    return previos;
                                const copia = [...previos];
                                [copia[indice - 1], copia[indice]] = [copia[indice], copia[indice - 1]];
                                return copia;
                            }), disabled: indice === 0, children: "\u2191" })] }, `${beneficio.posicion_stand}-${indice}`))) }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cancelar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: guardar, disabled: enviando, children: enviando ? 'Guardando…' : 'Guardar' })] })] }));
}
