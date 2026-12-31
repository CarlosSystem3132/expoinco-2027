"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.default = IslaOperaciones;
const jsx_runtime_1 = require("react/jsx-runtime");
// Reservas y ventas (docs/03 §1 y §4, RF-04 y RF-45 a RF-49): lista con filtros,
// venta directa, detalle con saldo y pagos, registrar pago con cuenta y QR, transiciones,
// extender, cancelar, cambiar stand, cancelación parcial y documentos (propuesta/contrato).
const react_1 = require("react");
const api_1 = require("../lib/api");
const PanelShell_1 = __importDefault(require("./PanelShell"));
const MapaPlano_1 = __importDefault(require("./MapaPlano"));
const ui_1 = require("./ui");
// Fases de la operación según docs/04 (los estados reservado/vendido son del stand).
const FASES = {
    bloqueo: 'Bloqueado',
    negociacion: 'En negociación',
    reserva: 'Reservado',
    venta: 'Vendido',
    expirada: 'Expirada',
    cancelada: 'Cancelada',
};
const COLOR_FASE = {
    bloqueo: 'gris',
    negociacion: 'dorada',
    reserva: 'dorada',
    venta: 'verde',
    expirada: 'gris',
    cancelada: 'roja',
};
function IslaOperaciones() {
    const [operaciones, setOperaciones] = (0, react_1.useState)(null);
    const [empresas, setEmpresas] = (0, react_1.useState)([]);
    const [error, setError] = (0, react_1.useState)(null);
    const [exito, setExito] = (0, react_1.useState)(null);
    const [filtroFase, setFiltroFase] = (0, react_1.useState)('');
    const [ventaDirecta, setVentaDirecta] = (0, react_1.useState)(false);
    const [detalleId, setDetalleId] = (0, react_1.useState)(null);
    const cargar = (0, react_1.useCallback)(async () => {
        try {
            const [listaOperaciones, listaEmpresas] = await Promise.all([
                api_1.api.get('/v1/operaciones?incluir_cerradas=true'),
                api_1.api.get('/v1/empresas?limite=300'),
            ]);
            setOperaciones(listaOperaciones);
            setEmpresas(listaEmpresas);
            setError(null);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }, []);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    const nombreEmpresa = (0, react_1.useCallback)((id) => { var _a, _b; return (_b = (_a = empresas.find((e) => e.id === id)) === null || _a === void 0 ? void 0 : _a.razon_social) !== null && _b !== void 0 ? _b : id.slice(0, 8); }, [empresas]);
    const visibles = (0, react_1.useMemo)(() => (operaciones !== null && operaciones !== void 0 ? operaciones : []).filter((o) => !filtroFase || o.fase === filtroFase), [operaciones, filtroFase]);
    return ((0, jsx_runtime_1.jsxs)(PanelShell_1.default, { activo: "/operaciones", children: [(0, jsx_runtime_1.jsxs)("div", { className: "encabezado-pagina", children: [(0, jsx_runtime_1.jsx)("h1", { children: "Reservas y ventas" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: () => setVentaDirecta(true), children: "Venta directa" })] }), error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, exito ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "exito", children: exito }) : null, (0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", style: { marginBottom: '1rem' }, children: [(0, jsx_runtime_1.jsxs)("select", { value: filtroFase, onChange: (e) => setFiltroFase(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "", children: "Todas las fases" }), Object.entries(FASES).map(([clave, nombre]) => ((0, jsx_runtime_1.jsx)("option", { value: clave, children: nombre }, clave)))] }), (0, jsx_runtime_1.jsxs)("span", { className: "tenue", children: [visibles.length, " operaciones"] })] }), operaciones === null ? ((0, jsx_runtime_1.jsx)(ui_1.Cargando, {})) : visibles.length === 0 ? ((0, jsx_runtime_1.jsx)("p", { className: "tenue", children: "No hay operaciones con ese filtro." })) : ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "C\u00F3digo" }), (0, jsx_runtime_1.jsx)("th", { children: "Empresa" }), (0, jsx_runtime_1.jsx)("th", { children: "Stands" }), (0, jsx_runtime_1.jsx)("th", { children: "Fase" }), (0, jsx_runtime_1.jsx)("th", { children: "Forma de pago" }), (0, jsx_runtime_1.jsx)("th", { children: "Total" }), (0, jsx_runtime_1.jsx)("th", { children: "Vence" }), (0, jsx_runtime_1.jsx)("th", {})] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: visibles.map((operacion) => {
                                        var _a, _b;
                                        return ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("td", { className: "mono", children: operacion.codigo }), (0, jsx_runtime_1.jsx)("td", { children: nombreEmpresa(operacion.empresa_id) }), (0, jsx_runtime_1.jsx)("td", { children: operacion.stands
                                                        .filter((s) => s.activo)
                                                        .map((s) => { var _a; return (_a = s.codigo) !== null && _a !== void 0 ? _a : '—'; })
                                                        .join(', ') }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: (_a = COLOR_FASE[operacion.fase]) !== null && _a !== void 0 ? _a : 'gris', children: (_b = FASES[operacion.fase]) !== null && _b !== void 0 ? _b : operacion.fase }) }), (0, jsx_runtime_1.jsx)("td", { children: operacion.forma_pago === '2_cuotas'
                                                        ? 'Cuotas'
                                                        : operacion.forma_pago === 'contado'
                                                            ? 'Contado'
                                                            : '—' }), (0, jsx_runtime_1.jsx)("td", { children: (0, ui_1.dinero)(operacion.total) }), (0, jsx_runtime_1.jsx)("td", { children: (0, ui_1.fechaHora)(operacion.vence_en) }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => setDetalleId(operacion.id), children: "Abrir" }) })] }, operacion.id));
                                    }) })] }) }))] }), ventaDirecta ? ((0, jsx_runtime_1.jsx)(ModalVentaDirecta, { empresas: empresas, onCerrar: () => setVentaDirecta(false), onListado: (mensaje, operacionId) => {
                    setVentaDirecta(false);
                    setExito(mensaje);
                    cargar();
                    if (operacionId)
                        setDetalleId(operacionId);
                } })) : null, detalleId ? ((0, jsx_runtime_1.jsx)(ModalDetalleOperacion, { operacionId: detalleId, nombreEmpresa: nombreEmpresa, onCerrar: () => setDetalleId(null), onCambio: (mensaje) => {
                    setExito(mensaje);
                    cargar();
                } })) : null] }));
}
// --- Venta directa (docs/03 §4) -------------------------------------------------------
function ModalVentaDirecta(props) {
    const [stands, setStands] = (0, react_1.useState)(null);
    const [paquetes, setPaquetes] = (0, react_1.useState)([]);
    const [ejecutivos, setEjecutivos] = (0, react_1.useState)([]);
    const [error, setError] = (0, react_1.useState)(null);
    const [empresaModo, setEmpresaModo] = (0, react_1.useState)('existente');
    const [empresaId, setEmpresaId] = (0, react_1.useState)('');
    const [razonSocial, setRazonSocial] = (0, react_1.useState)('');
    const [correo, setCorreo] = (0, react_1.useState)('');
    const [whatsapp, setWhatsapp] = (0, react_1.useState)('');
    const [telefono, setTelefono] = (0, react_1.useState)('');
    const [rubroId, setRubroId] = (0, react_1.useState)('');
    const [pais, setPais] = (0, react_1.useState)('Bolivia');
    const [rubros, setRubros] = (0, react_1.useState)([]);
    const [contactoNombre, setContactoNombre] = (0, react_1.useState)('');
    const [contactoCargo, setContactoCargo] = (0, react_1.useState)('');
    const [seleccion, setSeleccion] = (0, react_1.useState)({}); // stand_id -> paquete_id('')
    const [paqueteFamiliar, setPaqueteFamiliar] = (0, react_1.useState)('');
    const [formaPago, setFormaPago] = (0, react_1.useState)('2_cuotas');
    const [descuentoPct, setDescuentoPct] = (0, react_1.useState)('');
    const [totalAjuste, setTotalAjuste] = (0, react_1.useState)('');
    const [motivoAjuste, setMotivoAjuste] = (0, react_1.useState)('');
    const [ejecutivoId, setEjecutivoId] = (0, react_1.useState)('');
    const [enviando, setEnviando] = (0, react_1.useState)(false);
    (0, react_1.useEffect)(() => {
        (async () => {
            try {
                const [listaStands, listaPaquetes, usuarios, listaRubros] = await Promise.all([
                    api_1.api.get('/v1/stands'),
                    api_1.api.get('/v1/paquetes'),
                    api_1.api.get('/v1/admin/usuarios?rol=ejecutivo&limite=200'),
                    api_1.api.get('/v1/rubros'),
                ]);
                setStands(listaStands.filter((s) => s.estado === 'disponible' && s.habilitado));
                setPaquetes(listaPaquetes.filter((p) => p.activo));
                setEjecutivos(usuarios.filter((u) => u.estado === 'activo'));
                setRubros(listaRubros.filter((r) => r.activo));
            }
            catch (e) {
                setError((0, ui_1.mensajeDeError)(e));
            }
        })();
    }, []);
    const paquetesIndividuales = paquetes.filter((p) => p.stands_incluidos === 1);
    const paquetesFamiliares = paquetes.filter((p) => p.stands_incluidos > 1);
    function alternarStand(standId) {
        setSeleccion((previa) => {
            const copia = { ...previa };
            if (standId in copia)
                delete copia[standId];
            else
                copia[standId] = paqueteFamiliar ? '' : '';
            return copia;
        });
    }
    async function registrarVenta() {
        setEnviando(true);
        setError(null);
        try {
            let idEmpresa = empresaId;
            if (empresaModo === 'nueva') {
                const creada = await api_1.api.post('/v1/empresas', {
                    razon_social: razonSocial,
                    correo: correo || null,
                    whatsapp: whatsapp || null,
                    telefono: telefono || null,
                    rubro_id: rubroId || null,
                    pais,
                    contacto_nombre: contactoNombre || null,
                    contacto_cargo: contactoCargo || null,
                    ejecutivo_id: ejecutivoId || null,
                });
                idEmpresa = creada.id;
            }
            const lineas = Object.entries(seleccion).map(([standId, paquetePorStand]) => ({
                stand_id: standId,
                paquete_id: paqueteFamiliar || paquetePorStand || null,
            }));
            const operacion = await api_1.api.post('/v1/operaciones', {
                empresa_id: idEmpresa,
                stands: lineas,
                origen: 'local',
                ejecutivo_id: ejecutivoId || null,
                forma_pago: formaPago,
                descuento_pct: descuentoPct || null,
                total_ajuste: totalAjuste || null,
                motivo_ajuste: motivoAjuste || null,
            });
            props.onListado(`Operación ${operacion.codigo} iniciada por ${(0, ui_1.dinero)(operacion.total)}. ` +
                'Registre el pago en el detalle: primera cuota deja la venta en reserva, pago completo la deja vendida.', operacion.id);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setEnviando(false);
        }
    }
    const cantidadStands = Object.keys(seleccion).length;
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: "Venta directa (docs/03 \u00A74)", onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, (0, jsx_runtime_1.jsx)("h3", { children: "1 \u00B7 Empresa" }), (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", style: { marginBottom: '0.6rem' }, children: [(0, jsx_runtime_1.jsxs)("label", { style: { display: 'flex', gap: '0.4rem', alignItems: 'center' }, children: [(0, jsx_runtime_1.jsx)("input", { type: "radio", checked: empresaModo === 'existente', onChange: () => setEmpresaModo('existente') }), "Existente"] }), (0, jsx_runtime_1.jsxs)("label", { style: { display: 'flex', gap: '0.4rem', alignItems: 'center' }, children: [(0, jsx_runtime_1.jsx)("input", { type: "radio", checked: empresaModo === 'nueva', onChange: () => setEmpresaModo('nueva') }), "Nueva"] })] }), empresaModo === 'existente' ? ((0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Empresa*", children: (0, jsx_runtime_1.jsxs)("select", { value: empresaId, onChange: (e) => setEmpresaId(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "", children: "Elija la empresa" }), props.empresas
                            .filter((e) => e.estado === 'activa')
                            .map((e) => ((0, jsx_runtime_1.jsx)("option", { value: e.id, children: e.razon_social }, e.id)))] }) })) : ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Raz\u00F3n social*", children: (0, jsx_runtime_1.jsx)("input", { value: razonSocial, onChange: (e) => setRazonSocial(e.target.value) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Rubro*", children: (0, jsx_runtime_1.jsxs)("select", { value: rubroId, onChange: (e) => setRubroId(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "", children: "Elija el rubro" }), rubros.map((r) => ((0, jsx_runtime_1.jsx)("option", { value: r.id, children: r.nombre }, r.id)))] }) })] }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Correo*", children: (0, jsx_runtime_1.jsx)("input", { type: "email", value: correo, onChange: (e) => setCorreo(e.target.value) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "WhatsApp*", ayuda: "WhatsApp o tel\u00E9fono, al menos uno.", children: (0, jsx_runtime_1.jsx)("input", { value: whatsapp, onChange: (e) => setWhatsapp(e.target.value), placeholder: "+59170000000" }) })] }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Pa\u00EDs*", children: (0, jsx_runtime_1.jsx)("input", { value: pais, onChange: (e) => setPais(e.target.value) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Tel\u00E9fono", children: (0, jsx_runtime_1.jsx)("input", { value: telefono, onChange: (e) => setTelefono(e.target.value) }) })] }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Contacto", children: (0, jsx_runtime_1.jsx)("input", { value: contactoNombre, onChange: (e) => setContactoNombre(e.target.value) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Cargo", children: (0, jsx_runtime_1.jsx)("input", { value: contactoCargo, onChange: (e) => setContactoCargo(e.target.value) }) })] })] })), (0, jsx_runtime_1.jsx)("h3", { children: "2 \u00B7 Stands y paquete" }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Paquete familiar (opcional)", ayuda: "Oro es por stand; Platino (2) y Diamante (3) cubren varios stands a la vez.", children: (0, jsx_runtime_1.jsxs)("select", { value: paqueteFamiliar, onChange: (e) => setPaqueteFamiliar(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "", children: "Sin paquete familiar (B\u00E1sico u Oro por stand)" }), paquetesFamiliares.map((p) => ((0, jsx_runtime_1.jsxs)("option", { value: p.id, children: [p.nombre, " \u00B7 ", (0, ui_1.dinero)(p.precio), " \u00B7 ", p.stands_incluidos, " stands"] }, p.id)))] }) }), stands === null ? ((0, jsx_runtime_1.jsx)(ui_1.Cargando, { texto: "Cargando stands disponibles\u2026" })) : ((0, jsx_runtime_1.jsx)(MapaPlano_1.default, { stands: stands.map((s) => {
                    var _a;
                    return ({
                        id: s.id,
                        codigo: s.codigo,
                        numero: s.numero,
                        sector: s.sector,
                        precio: Number((_a = s.precio_fijo) !== null && _a !== void 0 ? _a : Number(s.area) * Number(s.precio_m2)),
                        estado: 'disponible',
                        habilitado: true,
                    });
                }), modo: "seleccion", seleccionados: seleccion, onClickStand: (mapa) => alternarStand(mapa.id) })), !paqueteFamiliar && cantidadStands > 0 ? ((0, jsx_runtime_1.jsx)("div", { style: { marginTop: '0.6rem' }, children: Object.keys(seleccion).map((standId) => {
                    var _a;
                    return ((0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", style: { marginBottom: '0.3rem' }, children: [(0, jsx_runtime_1.jsxs)("span", { className: "tenue", children: ["Stand ", (_a = stands === null || stands === void 0 ? void 0 : stands.find((s) => s.id === standId)) === null || _a === void 0 ? void 0 : _a.codigo, ":"] }), (0, jsx_runtime_1.jsxs)("select", { value: seleccion[standId], onChange: (e) => setSeleccion((p) => ({ ...p, [standId]: e.target.value })), children: [(0, jsx_runtime_1.jsx)("option", { value: "", children: "B\u00E1sico (incluido)" }), paquetesIndividuales
                                        .filter((p) => p.nombre.toLowerCase() !== 'básico' && p.nombre.toLowerCase() !== 'basico')
                                        .map((p) => ((0, jsx_runtime_1.jsxs)("option", { value: p.id, children: [p.nombre, " \u00B7 ", (0, ui_1.dinero)(p.precio)] }, p.id)))] })] }, standId));
                }) })) : null, (0, jsx_runtime_1.jsx)("h3", { children: "3 \u00B7 Pago y condiciones" }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Forma de pago*", children: (0, jsx_runtime_1.jsxs)("select", { value: formaPago, onChange: (e) => setFormaPago(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "2_cuotas", children: "Cuotas (primera cuota \u2265 50 %)" }), (0, jsx_runtime_1.jsx)("option", { value: "contado", children: "Contado" })] }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Descuento (%)", ayuda: "Solo porcentajes permitidos por el Admin; la API lo valida.", children: (0, jsx_runtime_1.jsx)("input", { value: descuentoPct, onChange: (e) => setDescuentoPct(e.target.value), inputMode: "decimal" }) })] }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Ajuste del total (solo Admin)", ayuda: "Editable solo con motivo (docs/03 \u00A74).", children: (0, jsx_runtime_1.jsx)("input", { value: totalAjuste, onChange: (e) => setTotalAjuste(e.target.value), inputMode: "decimal" }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Motivo del ajuste", children: (0, jsx_runtime_1.jsx)("input", { value: motivoAjuste, onChange: (e) => setMotivoAjuste(e.target.value), maxLength: 400 }) })] }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Ejecutivo que cerr\u00F3", ayuda: "Autom\u00E1tico en la app; selector en el panel (docs/03 \u00A74).", children: (0, jsx_runtime_1.jsxs)("select", { value: ejecutivoId, onChange: (e) => setEjecutivoId(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "", children: "Sin ejecutivo ( Admin )" }), ejecutivos.map((e) => {
                            var _a;
                            return ((0, jsx_runtime_1.jsx)("option", { value: e.id, children: (_a = e.nombre) !== null && _a !== void 0 ? _a : e.correo }, e.id));
                        })] }) }), (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "Al iniciar, el precio y la promoci\u00F3n se congelan (RF-44). Despu\u00E9s registre el pago con su comprobante y n\u00FAmero de transacci\u00F3n: el sistema calcula la cuota m\u00EDnima del 50 %." }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cancelar venta" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: registrarVenta, disabled: enviando ||
                            cantidadStands === 0 ||
                            (empresaModo === 'existente' ? !empresaId : !razonSocial || (!correo && !whatsapp && !telefono)), children: enviando ? 'Iniciando…' : `Iniciar venta (${cantidadStands} stands)` })] })] }));
}
// --- Detalle de la operación: pagos, saldo, transiciones y excepciones -------------------
function ModalDetalleOperacion(props) {
    var _a, _b, _c;
    const [operacion, setOperacion] = (0, react_1.useState)(null);
    const [pagos, setPagos] = (0, react_1.useState)([]);
    const [saldo, setSaldo] = (0, react_1.useState)(null);
    const [error, setError] = (0, react_1.useState)(null);
    const [aviso, setAviso] = (0, react_1.useState)(null);
    const [ocupado, setOcupado] = (0, react_1.useState)(false);
    const [modal, setModal] = (0, react_1.useState)(null);
    const [pagoObjetivo, setPagoObjetivo] = (0, react_1.useState)(null);
    const [motivo, setMotivo] = (0, react_1.useState)('');
    const cargar = (0, react_1.useCallback)(async () => {
        try {
            const [o, listaPagos, s] = await Promise.all([
                api_1.api.get(`/v1/operaciones/${props.operacionId}`),
                api_1.api.get(`/v1/operaciones/${props.operacionId}/pagos`),
                api_1.api.get(`/v1/operaciones/${props.operacionId}/saldo`),
            ]);
            setOperacion(o);
            setPagos(listaPagos);
            setSaldo(s);
            setError(null);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }, [props.operacionId]);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    async function ejecutar(accion, mensaje) {
        setOcupado(true);
        setError(null);
        try {
            await accion();
            await cargar();
            setAviso(mensaje);
            props.onCambio(mensaje);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setOcupado(false);
            setModal(null);
            setMotivo('');
        }
    }
    const activa = operacion && ['bloqueo', 'negociacion', 'reserva'].includes(operacion.fase);
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: operacion ? `Operación ${operacion.codigo}` : 'Operación', onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, aviso ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "exito", children: aviso }) : null, !operacion ? ((0, jsx_runtime_1.jsx)(ui_1.Cargando, {})) : ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsxs)("div", { className: "rejilla", children: [(0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Empresa" }), props.nombreEmpresa(operacion.empresa_id)] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Fase" }), (0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: (_a = COLOR_FASE[operacion.fase]) !== null && _a !== void 0 ? _a : 'gris', children: (_b = FASES[operacion.fase]) !== null && _b !== void 0 ? _b : operacion.fase })] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Forma de pago" }), operacion.forma_pago === '2_cuotas' ? 'Cuotas' : operacion.forma_pago === 'contado' ? 'Contado' : '—'] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Subtotal \u00B7 Descuento \u00B7 Total" }), (0, ui_1.dinero)(operacion.subtotal), " \u00B7 ", operacion.descuento_pct, " % \u00B7 ", (0, jsx_runtime_1.jsx)("strong", { children: (0, ui_1.dinero)(operacion.total) })] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Vence" }), (0, ui_1.fechaHora)(operacion.vence_en)] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Extensiones" }), operacion.extensiones, " de 1"] })] }), (0, jsx_runtime_1.jsx)("h3", { children: "Stands" }), (0, jsx_runtime_1.jsx)("ul", { children: operacion.stands.map((linea) => {
                            var _a;
                            return ((0, jsx_runtime_1.jsxs)("li", { children: [(_a = linea.codigo) !== null && _a !== void 0 ? _a : linea.stand_id.slice(0, 8), " \u00B7 ", (0, ui_1.dinero)(linea.precio_aplicado), linea.activo ? '' : ' (retirado)'] }, linea.stand_id));
                        }) }), saldo ? ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsx)("h3", { children: "Saldo" }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla", children: [(0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Pagado" }), (0, ui_1.dinero)(saldo.pagado), " (", saldo.pagos_validos, " pagos)"] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Saldo" }), (0, jsx_runtime_1.jsx)("strong", { children: (0, ui_1.dinero)(saldo.saldo) }), saldo.saldo_vencido ? (0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: "roja", children: "Vencido" }) : null] }), (0, jsx_runtime_1.jsxs)("div", { children: [(0, jsx_runtime_1.jsx)("div", { className: "tenue", children: "Fecha l\u00EDmite de saldo" }), (_c = saldo.fecha_limite_saldo) !== null && _c !== void 0 ? _c : '—'] })] })] })) : null, (0, jsx_runtime_1.jsx)("h3", { children: "Pagos" }), pagos.length === 0 ? ((0, jsx_runtime_1.jsx)("p", { className: "tenue", children: "Sin pagos registrados." })) : ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "N.\u00BA" }), (0, jsx_runtime_1.jsx)("th", { children: "Monto" }), (0, jsx_runtime_1.jsx)("th", { children: "Transacci\u00F3n" }), (0, jsx_runtime_1.jsx)("th", { children: "Fecha" }), (0, jsx_runtime_1.jsx)("th", { children: "Conciliaci\u00F3n" }), (0, jsx_runtime_1.jsx)("th", { children: "Acciones" })] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: pagos.map((pago) => {
                                        var _a;
                                        return ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("td", { children: pago.numero }), (0, jsx_runtime_1.jsxs)("td", { children: [(0, ui_1.dinero)(pago.monto_usd), pago.moneda_recibida !== 'USD' ? ((0, jsx_runtime_1.jsxs)("div", { className: "tenue", children: [pago.monto_recibido, " ", pago.moneda_recibida, " \u00B7 TC ", pago.tipo_cambio] })) : null, pago.devolucion ? ((0, jsx_runtime_1.jsxs)("div", { className: "tenue", children: ["Devoluci\u00F3n: ", (0, ui_1.dinero)(pago.devolucion)] })) : null] }), (0, jsx_runtime_1.jsx)("td", { className: "mono", children: pago.numero_transaccion }), (0, jsx_runtime_1.jsx)("td", { children: (0, ui_1.fechaHora)(pago.fecha) }), (0, jsx_runtime_1.jsx)("td", { children: pago.anulado ? ((0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: "roja", children: "Anulado" })) : ((0, jsx_runtime_1.jsx)(ui_1.Insignia, { color: pago.conciliacion === 'conciliado'
                                                            ? 'verde'
                                                            : pago.conciliacion === 'observado'
                                                                ? 'roja'
                                                                : 'dorada', children: pago.conciliacion })) }), (0, jsx_runtime_1.jsx)("td", { children: !pago.anulado ? ((0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", children: [pago.conciliacion !== 'conciliado' ? ((0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", disabled: ocupado, onClick: () => ejecutar(() => api_1.api.post(`/v1/admin/pagos/${pago.id}/conciliar`, {
                                                                    accion: 'conciliado',
                                                                }), 'Pago conciliado.'), children: "Conciliar" })) : null, (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => {
                                                                    setPagoObjetivo(pago);
                                                                    setModal('anular');
                                                                }, children: "Anular" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => {
                                                                    setPagoObjetivo(pago);
                                                                    setModal('devolucion');
                                                                }, children: "Devoluci\u00F3n" })] })) : ((0, jsx_runtime_1.jsx)("span", { className: "tenue", children: (_a = pago.motivo_anulacion) !== null && _a !== void 0 ? _a : '' })) })] }, pago.id));
                                    }) })] }) })), (0, jsx_runtime_1.jsx)("h3", { children: "Acciones" }), (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", children: [activa ? ((0, jsx_runtime_1.jsx)("button", { className: "boton pequeno", onClick: () => setModal('pago'), children: "Registrar pago" })) : null, operacion.fase === 'bloqueo' ? ((0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", disabled: ocupado, onClick: () => ejecutar(() => api_1.api.post(`/v1/operaciones/${operacion.id}/transicion`, {
                                    disparador: 'inicio_manual',
                                }), 'Negociación iniciada.'), children: "Iniciar negociaci\u00F3n" })) : null, operacion.fase === 'negociacion' ? ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => setModal('extender'), disabled: operacion.extensiones >= 1, children: "Extender 3 d\u00EDas" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => setModal('cambiar'), children: "Cambiar stand" }), operacion.stands.filter((s) => s.activo).length > 1 &&
                                        operacion.stands.some((s) => s.activo && s.paquete_id) ? ((0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => setModal('parcial'), children: "Cancelaci\u00F3n parcial de paquete" })) : null] })) : null, activa ? ((0, jsx_runtime_1.jsx)("button", { className: "boton peligro pequeno", onClick: () => setModal('cancelar'), children: "Cancelar operaci\u00F3n" })) : null, (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => setModal('documento'), children: "Documentos" })] })] })), modal === 'pago' && operacion ? ((0, jsx_runtime_1.jsx)(ModalRegistrarPago, { operacion: operacion, saldo: saldo, onCerrar: () => setModal(null), onListado: (mensaje) => {
                    setModal(null);
                    setAviso(mensaje);
                    cargar();
                    props.onCambio(mensaje);
                } })) : null, modal === 'extender' && operacion ? ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: "Extender negociaci\u00F3n (3 d\u00EDas, una sola vez)", onCerrar: () => setModal(null), children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Motivo", children: (0, jsx_runtime_1.jsx)("input", { value: motivo, onChange: (e) => setMotivo(e.target.value), maxLength: 400 }) }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: () => setModal(null), children: "Volver" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", disabled: ocupado, onClick: () => ejecutar(() => api_1.api.post(`/v1/operaciones/${operacion.id}/extender${motivo ? `?motivo=${encodeURIComponent(motivo)}` : ''}`), 'Negociación extendida 3 días.'), children: "Extender" })] })] })) : null, modal === 'cancelar' && operacion ? ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: `Cancelar ${operacion.codigo}`, onCerrar: () => setModal(null), children: [(0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "Los stands vuelven a Disponible. Con pagos registrados, la cancelaci\u00F3n es solo del Admin con devoluci\u00F3n (docs/07, RF-45)." }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Motivo*", children: (0, jsx_runtime_1.jsx)("input", { value: motivo, onChange: (e) => setMotivo(e.target.value), maxLength: 400 }) }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: () => setModal(null), children: "Volver" }), (0, jsx_runtime_1.jsx)("button", { className: "boton peligro", disabled: ocupado || !motivo.trim(), onClick: () => ejecutar(() => api_1.api.post(`/v1/operaciones/${operacion.id}/cancelar`, { motivo }), 'Operación cancelada; stands liberados.'), children: "Cancelar operaci\u00F3n" })] })] })) : null, modal === 'cambiar' && operacion ? ((0, jsx_runtime_1.jsx)(ModalCambiarStand, { operacion: operacion, onCerrar: () => setModal(null), onListado: (mensaje) => {
                    setModal(null);
                    setAviso(mensaje);
                    cargar();
                    props.onCambio(mensaje);
                } })) : null, modal === 'parcial' && operacion ? ((0, jsx_runtime_1.jsx)(ModalCancelacionParcial, { operacion: operacion, onCerrar: () => setModal(null), onListado: (mensaje) => {
                    setModal(null);
                    setAviso(mensaje);
                    cargar();
                    props.onCambio(mensaje);
                } })) : null, modal === 'anular' && pagoObjetivo ? ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: `Anular pago n.º ${pagoObjetivo.numero}`, onCerrar: () => setModal(null), children: [(0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "Solo el Admin anula pagos, con motivo y auditor\u00EDa (RF-45). El estado del stand se recalcula con los pagos v\u00E1lidos." }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Motivo*", children: (0, jsx_runtime_1.jsx)("input", { value: motivo, onChange: (e) => setMotivo(e.target.value), maxLength: 400 }) }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: () => setModal(null), children: "Volver" }), (0, jsx_runtime_1.jsx)("button", { className: "boton peligro", disabled: ocupado || !motivo.trim(), onClick: () => ejecutar(() => api_1.api.post(`/v1/admin/pagos/${pagoObjetivo.id}/anular`, { motivo }), 'Pago anulado; saldo recalculado.'), children: "Anular pago" })] })] })) : null, modal === 'devolucion' && pagoObjetivo ? ((0, jsx_runtime_1.jsx)(ModalDevolucion, { pago: pagoObjetivo, onCerrar: () => setModal(null), onListado: (mensaje) => {
                    setModal(null);
                    setAviso(mensaje);
                    cargar();
                    props.onCambio(mensaje);
                } })) : null, modal === 'documento' && operacion ? ((0, jsx_runtime_1.jsx)(ModalDocumentos, { operacion: operacion, onCerrar: () => setModal(null), onListado: (mensaje) => {
                    setAviso(mensaje);
                } })) : null] }));
}
function ModalRegistrarPago(props) {
    const [cuentas, setCuentas] = (0, react_1.useState)([]);
    const [monto, setMonto] = (0, react_1.useState)('');
    const [moneda, setMoneda] = (0, react_1.useState)('USD');
    const [numeroTransaccion, setNumeroTransaccion] = (0, react_1.useState)('');
    const [cuentaPagoId, setCuentaPagoId] = (0, react_1.useState)('');
    const [formaPago, setFormaPago] = (0, react_1.useState)('');
    const [comprobante, setComprobante] = (0, react_1.useState)(null);
    const [error, setError] = (0, react_1.useState)(null);
    const [enviando, setEnviando] = (0, react_1.useState)(false);
    const [qrVisible, setQrVisible] = (0, react_1.useState)(null);
    (0, react_1.useEffect)(() => {
        api_1.api
            .get('/v1/cuentas')
            .then((lista) => setCuentas(lista.filter((c) => c.activa)))
            .catch(() => setCuentas([]));
    }, []);
    async function verQr(cuenta) {
        if (!cuenta.imagen_qr)
            return;
        try {
            const blob = await (0, api_1.descargarConSesion)(`/v1/archivos/${cuenta.imagen_qr}`);
            setQrVisible({ url: URL.createObjectURL(blob), banco: cuenta.banco });
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    async function registrar() {
        setEnviando(true);
        setError(null);
        try {
            let comprobanteId = null;
            if (comprobante) {
                const formulario = new FormData();
                formulario.append('archivo', comprobante);
                const subido = await api_1.api.subir('/v1/archivos', formulario);
                comprobanteId = subido.id;
            }
            const pago = await api_1.api.post(`/v1/operaciones/${props.operacion.id}/pagos`, {
                monto,
                moneda,
                numero_transaccion: numeroTransaccion,
                comprobante_id: comprobanteId,
                cuenta_pago_id: cuentaPagoId || null,
                forma_pago: formaPago || null,
            });
            props.onListado(`Pago n.º ${pago.numero} registrado por ${(0, ui_1.dinero)(pago.monto_usd)}. ` +
                'La fase del stand se actualizó según lo pagado.');
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setEnviando(false);
        }
    }
    const cuenta = cuentas.find((c) => c.id === cuentaPagoId);
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: `Registrar pago · ${props.operacion.codigo}`, onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, props.saldo ? ((0, jsx_runtime_1.jsxs)(ui_1.Aviso, { tipo: "info", children: ["Total ", (0, ui_1.dinero)(props.saldo.total), " \u00B7 pagado ", (0, ui_1.dinero)(props.saldo.pagado), " \u00B7 saldo", ' ', (0, jsx_runtime_1.jsx)("strong", { children: (0, ui_1.dinero)(props.saldo.saldo) }), ". La primera cuota debe cubrir al menos el 50 % (docs/07); con bolivianos se aplica el tipo de cambio del Admin y queda guardado en el pago (RF-49)."] })) : null, (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Monto*", children: (0, jsx_runtime_1.jsx)("input", { value: monto, onChange: (e) => setMonto(e.target.value), inputMode: "decimal" }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Moneda*", children: (0, jsx_runtime_1.jsxs)("select", { value: moneda, onChange: (e) => setMoneda(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "USD", children: "USD" }), (0, jsx_runtime_1.jsx)("option", { value: "BOB", children: "Bolivianos" })] }) })] }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "N.\u00BA de transacci\u00F3n o recibo*", ayuda: "Obligatorio y sin repetidos (RF-46).", children: (0, jsx_runtime_1.jsx)("input", { value: numeroTransaccion, onChange: (e) => setNumeroTransaccion(e.target.value), maxLength: 80 }) }), props.operacion.forma_pago === null ? ((0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Forma de pago de la venta*", children: (0, jsx_runtime_1.jsxs)("select", { value: formaPago, onChange: (e) => setFormaPago(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "", children: "Elija\u2026" }), (0, jsx_runtime_1.jsx)("option", { value: "2_cuotas", children: "Cuotas" }), (0, jsx_runtime_1.jsx)("option", { value: "contado", children: "Contado" })] }) })) : null, (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Cuenta de destino", children: (0, jsx_runtime_1.jsxs)("select", { value: cuentaPagoId, onChange: (e) => setCuentaPagoId(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "", children: "Sin especificar" }), cuentas.map((c) => ((0, jsx_runtime_1.jsxs)("option", { value: c.id, children: [c.banco, " \u00B7 ", c.numero, " \u00B7 ", c.moneda] }, c.id)))] }) }), cuenta ? ((0, jsx_runtime_1.jsxs)(ui_1.Aviso, { tipo: "info", children: ["Deposite a ", cuenta.banco, ", ", cuenta.titular, ", cuenta ", cuenta.numero, ".", ' ', cuenta.imagen_qr ? ((0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => verQr(cuenta), children: "Ver QR" })) : null] })) : null, qrVisible ? ((0, jsx_runtime_1.jsx)("div", { style: { textAlign: 'center' }, children: (0, jsx_runtime_1.jsx)("img", { className: "qr-vista", src: qrVisible.url, alt: `QR ${qrVisible.banco}` }) })) : null, (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Comprobante (PDF, JPG o PNG)*", ayuda: "Obligatorio al registrar cada pago (docs/03 \u00A74).", children: (0, jsx_runtime_1.jsx)("input", { type: "file", accept: "application/pdf,image/jpeg,image/png", onChange: (e) => { var _a, _b; return setComprobante((_b = (_a = e.target.files) === null || _a === void 0 ? void 0 : _a[0]) !== null && _b !== void 0 ? _b : null); } }) }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cancelar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: registrar, disabled: enviando || !monto || !numeroTransaccion || !comprobante, children: enviando ? 'Registrando…' : 'Registrar pago' })] })] }));
}
function ModalCambiarStand(props) {
    const [stands, setStands] = (0, react_1.useState)([]);
    const [standActual, setStandActual] = (0, react_1.useState)('');
    const [standNuevo, setStandNuevo] = (0, react_1.useState)('');
    const [motivo, setMotivo] = (0, react_1.useState)('');
    const [error, setError] = (0, react_1.useState)(null);
    const [enviando, setEnviando] = (0, react_1.useState)(false);
    (0, react_1.useEffect)(() => {
        api_1.api
            .get('/v1/stands')
            .then((lista) => setStands(lista.filter((s) => s.estado === 'disponible' && s.habilitado)))
            .catch(() => setStands([]));
    }, []);
    async function guardar() {
        setEnviando(true);
        setError(null);
        try {
            await api_1.api.post(`/v1/operaciones/${props.operacion.id}/cambiar-stand`, {
                stand_actual_id: standActual,
                stand_nuevo_id: standNuevo,
                motivo: motivo || null,
            });
            props.onListado('Stand cambiado con recálculo (RF-48).');
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setEnviando(false);
        }
    }
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: "Cambiar stand", onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Stand actual*", children: (0, jsx_runtime_1.jsxs)("select", { value: standActual, onChange: (e) => setStandActual(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "", children: "Elija\u2026" }), props.operacion.stands
                            .filter((s) => s.activo)
                            .map((s) => ((0, jsx_runtime_1.jsx)("option", { value: s.stand_id, children: s.codigo }, s.stand_id)))] }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Stand nuevo (disponible)*", children: (0, jsx_runtime_1.jsxs)("select", { value: standNuevo, onChange: (e) => setStandNuevo(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "", children: "Elija\u2026" }), stands.map((s) => ((0, jsx_runtime_1.jsxs)("option", { value: s.id, children: [s.codigo, " \u00B7 ", s.sector] }, s.id)))] }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Motivo", children: (0, jsx_runtime_1.jsx)("input", { value: motivo, onChange: (e) => setMotivo(e.target.value), maxLength: 400 }) }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cancelar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: guardar, disabled: enviando || !standActual || !standNuevo, children: enviando ? 'Cambiando…' : 'Cambiar stand' })] })] }));
}
function ModalCancelacionParcial(props) {
    const activos = props.operacion.stands.filter((s) => s.activo);
    const [retirar, setRetirar] = (0, react_1.useState)({});
    const [motivo, setMotivo] = (0, react_1.useState)('');
    const [error, setError] = (0, react_1.useState)(null);
    const [enviando, setEnviando] = (0, react_1.useState)(false);
    const [paquetesIndividuales, setPaquetesIndividuales] = (0, react_1.useState)([]);
    const [paqueteDestino, setPaqueteDestino] = (0, react_1.useState)('');
    (0, react_1.useEffect)(() => {
        api_1.api
            .get('/v1/paquetes')
            .then((lista) => setPaquetesIndividuales(lista.filter((p) => p.activo && p.stands_incluidos === 1)))
            .catch(() => setPaquetesIndividuales([]));
    }, []);
    // Si tras retirar queda un solo stand, la API exige el paquete destino (docs/07).
    const quedan = activos.length - Object.values(retirar).filter(Boolean).length;
    const exigePaqueteDestino = quedan === 1;
    async function guardar() {
        setEnviando(true);
        setError(null);
        try {
            await api_1.api.post(`/v1/operaciones/${props.operacion.id}/cancelar-parcial`, {
                stands_retirar: Object.entries(retirar)
                    .filter(([, v]) => v)
                    .map(([id]) => id),
                paquete_destino_id: exigePaqueteDestino ? paqueteDestino || null : null,
                motivo,
            });
            props.onListado('Cancelación parcial hecha; total recalculado (RF-48).');
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setEnviando(false);
        }
    }
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: "Cancelaci\u00F3n parcial", onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "Cancelaci\u00F3n parcial de un paquete (docs/07, RF-48): los stands restantes pasan al paquete de su cantidad (2: Platino; 1: B\u00E1sico u Oro) y el total se recalcula. Los retirados vuelven a Disponible; con pagos registrados, solo el Admin." }), activos.map((s) => {
                var _a;
                return ((0, jsx_runtime_1.jsxs)("label", { style: { display: 'flex', gap: '0.5rem', alignItems: 'center' }, children: [(0, jsx_runtime_1.jsx)("input", { type: "checkbox", checked: (_a = retirar[s.stand_id]) !== null && _a !== void 0 ? _a : false, onChange: (e) => setRetirar((p) => ({ ...p, [s.stand_id]: e.target.checked })) }), "Retirar ", s.codigo, " (", (0, ui_1.dinero)(s.precio_aplicado), ")"] }, s.stand_id));
            }), exigePaqueteDestino ? ((0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Paquete del stand restante*", ayuda: "Con un solo stand restante se elige B\u00E1sico u Oro (docs/07).", children: (0, jsx_runtime_1.jsxs)("select", { value: paqueteDestino, onChange: (e) => setPaqueteDestino(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "", children: "Elija el paquete\u2026" }), paquetesIndividuales.map((p) => ((0, jsx_runtime_1.jsxs)("option", { value: p.id, children: [p.nombre, " \u00B7 ", (0, ui_1.dinero)(p.precio)] }, p.id)))] }) })) : null, (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Motivo*", children: (0, jsx_runtime_1.jsx)("input", { value: motivo, onChange: (e) => setMotivo(e.target.value), maxLength: 400 }) }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cancelar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton peligro", onClick: guardar, disabled: enviando ||
                            !motivo.trim() ||
                            !Object.values(retirar).some(Boolean) ||
                            (exigePaqueteDestino && !paqueteDestino), children: enviando ? 'Aplicando…' : 'Aplicar cancelación parcial' })] })] }));
}
function ModalDevolucion(props) {
    const [monto, setMonto] = (0, react_1.useState)('');
    const [motivo, setMotivo] = (0, react_1.useState)('');
    const [error, setError] = (0, react_1.useState)(null);
    const [enviando, setEnviando] = (0, react_1.useState)(false);
    async function guardar() {
        setEnviando(true);
        setError(null);
        try {
            await api_1.api.post(`/v1/admin/pagos/${props.pago.id}/devolucion`, { monto, motivo });
            props.onListado('Devolución registrada con motivo y auditoría (RF-45).');
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setEnviando(false);
        }
    }
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: `Registrar devolución · pago n.º ${props.pago.numero}`, onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, (0, jsx_runtime_1.jsxs)(ui_1.Aviso, { tipo: "info", children: ["Pago de ", (0, ui_1.dinero)(props.pago.monto_usd), ". La devoluci\u00F3n no puede superar lo pagado."] }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Monto a devolver (USD)*", children: (0, jsx_runtime_1.jsx)("input", { value: monto, onChange: (e) => setMonto(e.target.value), inputMode: "decimal" }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Motivo*", children: (0, jsx_runtime_1.jsx)("input", { value: motivo, onChange: (e) => setMotivo(e.target.value), maxLength: 400 }) }), (0, jsx_runtime_1.jsxs)("div", { className: "modal-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cancelar" }), (0, jsx_runtime_1.jsx)("button", { className: "boton peligro", onClick: guardar, disabled: enviando || !monto || !motivo.trim(), children: enviando ? 'Registrando…' : 'Registrar devolución' })] })] }));
}
function ModalDocumentos(props) {
    const [plantillas, setPlantillas] = (0, react_1.useState)([]);
    const [documentos, setDocumentos] = (0, react_1.useState)([]);
    const [plantillaVersionId, setPlantillaVersionId] = (0, react_1.useState)('');
    const [error, setError] = (0, react_1.useState)(null);
    const [enviando, setEnviando] = (0, react_1.useState)(false);
    const [documentoId, setDocumentoId] = (0, react_1.useState)(null);
    const cargar = (0, react_1.useCallback)(async () => {
        try {
            const [lista, docs] = await Promise.all([
                api_1.api.get('/v1/plantillas?solo_publicadas=true'),
                api_1.api.get(`/v1/empresas/${props.operacion.empresa_id}/documentos`),
            ]);
            setPlantillas(lista.filter((p) => ['propuesta', 'contrato'].includes(p.tipo)));
            setDocumentos(docs);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }, [props.operacion.empresa_id]);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    async function generar() {
        setEnviando(true);
        setError(null);
        try {
            const documento = await api_1.api.post('/v1/documentos', {
                plantilla_version_id: plantillaVersionId,
                empresa_id: props.operacion.empresa_id,
                operacion_id: props.operacion.id,
            });
            setDocumentoId(documento.id);
            props.onListado('Documento generado desde la plantilla publicada.');
            cargar();
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setEnviando(false);
        }
    }
    async function descargar(id) {
        try {
            // La ruta devuelve el PDF directamente (Content-Disposition: attachment).
            const blob = await (0, api_1.descargarConSesion)(`/v1/documentos/${id}/archivo`);
            const url = URL.createObjectURL(blob);
            window.open(url, '_blank');
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    async function enviar(id) {
        try {
            const resultado = await api_1.api.post(`/v1/documentos/${id}/enviar`, {});
            props.onListado(`Documento puesto en la cola de envíos (${resultado.estado}).`);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    return ((0, jsx_runtime_1.jsxs)(ui_1.Modal, { titulo: "Documentos de la operaci\u00F3n", onCerrar: props.onCerrar, children: [error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "Solo se generan documentos desde plantillas publicadas (docs/09). El env\u00EDo usa el buz\u00F3n de EMC y queda en el registro central de env\u00EDos." }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Generar desde plantilla publicada", children: (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", children: [(0, jsx_runtime_1.jsxs)("select", { value: plantillaVersionId, onChange: (e) => setPlantillaVersionId(e.target.value), children: [(0, jsx_runtime_1.jsx)("option", { value: "", children: "Elija plantilla\u2026" }), plantillas.map((p) => {
                                    const publicada = p.versiones.find((v) => v.estado === 'publicada');
                                    return publicada ? ((0, jsx_runtime_1.jsxs)("option", { value: publicada.id, children: [p.nombre, " (", p.tipo, ") \u00B7 v", publicada.numero] }, p.id)) : null;
                                })] }), (0, jsx_runtime_1.jsx)("button", { className: "boton pequeno", onClick: generar, disabled: enviando || !plantillaVersionId, children: enviando ? 'Generando…' : 'Generar PDF' })] }) }), documentos.length === 0 ? ((0, jsx_runtime_1.jsx)("p", { className: "tenue", children: "Esta empresa a\u00FAn no tiene documentos." })) : ((0, jsx_runtime_1.jsx)("div", { className: "tabla-envoltura", style: { maxHeight: '10rem', overflowY: 'auto' }, children: (0, jsx_runtime_1.jsxs)("table", { className: "tabla", children: [(0, jsx_runtime_1.jsx)("thead", { children: (0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("th", { children: "Documento" }), (0, jsx_runtime_1.jsx)("th", { children: "Fecha" }), (0, jsx_runtime_1.jsx)("th", { children: "Acciones" })] }) }), (0, jsx_runtime_1.jsx)("tbody", { children: documentos.map((d) => ((0, jsx_runtime_1.jsxs)("tr", { children: [(0, jsx_runtime_1.jsx)("td", { className: "mono", children: d.id.slice(0, 8) }), (0, jsx_runtime_1.jsx)("td", { children: (0, ui_1.fechaHora)(d.creado_en) }), (0, jsx_runtime_1.jsx)("td", { children: (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => descargar(d.id), children: "Ver PDF" }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", onClick: () => enviar(d.id), children: "Enviar por correo" })] }) })] }, d.id))) })] }) })), documentoId ? (0, jsx_runtime_1.jsxs)(ui_1.Aviso, { tipo: "exito", children: ["\u00DAltimo documento generado: ", documentoId.slice(0, 8), "."] }) : null, (0, jsx_runtime_1.jsx)("div", { className: "modal-acciones", children: (0, jsx_runtime_1.jsx)("button", { className: "boton secundario", onClick: props.onCerrar, children: "Cerrar" }) })] }));
}
