"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.default = IslaConfiguracion;
const jsx_runtime_1 = require("react/jsx-runtime");
// Configuración (docs/03 §1 «Configuración», RF-08, RF-11): empresa, horario, evento,
// reservas, pagos, rubros, textos legales y web. Cada sección se guarda en su clave de
// configuración de la API; los valores vigentes que usa el sistema se muestran al lado.
const react_1 = require("react");
const api_1 = require("../lib/api");
const PanelShell_1 = __importDefault(require("./PanelShell"));
const ui_1 = require("./ui");
const PESTANAS = [
    { id: 'empresa', nombre: 'Empresa' },
    { id: 'horario', nombre: 'Horario' },
    { id: 'evento', nombre: 'Evento' },
    { id: 'reservas', nombre: 'Reservas' },
    { id: 'pagos', nombre: 'Pagos' },
    { id: 'rubros', nombre: 'Rubros' },
    { id: 'textos', nombre: 'Textos legales' },
    { id: 'web', nombre: 'Web' },
];
function IslaConfiguracion() {
    const [pestana, setPestana] = (0, react_1.useState)('empresa');
    const [config, setConfig] = (0, react_1.useState)({});
    const [parametros, setParametros] = (0, react_1.useState)(null);
    const [rubros, setRubros] = (0, react_1.useState)(null);
    const [error, setError] = (0, react_1.useState)(null);
    const [exito, setExito] = (0, react_1.useState)(null);
    const [guardando, setGuardando] = (0, react_1.useState)(false);
    const cargar = (0, react_1.useCallback)(async () => {
        var _a;
        try {
            const [lista, vigentes, listaRubros] = await Promise.all([
                api_1.api.get('/v1/admin/configuracion'),
                api_1.api.get('/v1/parametros'),
                api_1.api.get('/v1/rubros'),
            ]);
            const mapa = {};
            for (const fila of lista)
                mapa[fila.clave] = ((_a = fila.valor) !== null && _a !== void 0 ? _a : {});
            setConfig(mapa);
            setParametros(vigentes);
            setRubros(listaRubros);
            setError(null);
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }, []);
    (0, react_1.useEffect)(() => {
        cargar();
    }, [cargar]);
    function valor(clave, campo) {
        var _a;
        const v = (_a = config[clave]) === null || _a === void 0 ? void 0 : _a[campo];
        return v === null || v === undefined ? '' : String(v);
    }
    async function guardarClave(clave, campos) {
        var _a;
        setGuardando(true);
        setError(null);
        setExito(null);
        try {
            // Se conservan los demás campos de la clave y solo se actualizan los editados.
            const actual = { ...((_a = config[clave]) !== null && _a !== void 0 ? _a : {}) };
            for (const [campo, v] of Object.entries(campos)) {
                if (v === '' || v === undefined)
                    delete actual[campo];
                else
                    actual[campo] = v;
            }
            await api_1.api.put('/v1/admin/configuracion', { clave, valor: actual });
            setExito('Configuración guardada. El sistema la usa de inmediato.');
            cargar();
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
        finally {
            setGuardando(false);
        }
    }
    return ((0, jsx_runtime_1.jsxs)(PanelShell_1.default, { activo: "/configuracion", children: [(0, jsx_runtime_1.jsxs)("div", { className: "encabezado-pagina", children: [(0, jsx_runtime_1.jsx)("h1", { children: "Configuraci\u00F3n" }), (0, jsx_runtime_1.jsx)("a", { className: "boton secundario", href: "/cuentas-qr", children: "Cuentas y QR de pago" })] }), error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, exito ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "exito", children: exito }) : null, (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "Los datos legales, el NIT, las cuentas, el logo y las cl\u00E1usulas los registra y publica el Admin desde aqu\u00ED: el sistema no los trae precargados (docs/11 \u00A711.4, RF-08)." }), (0, jsx_runtime_1.jsx)("div", { className: "pesta\u00F1as", children: PESTANAS.map((p) => ((0, jsx_runtime_1.jsx)("button", { className: pestana === p.id ? 'activa' : '', onClick: () => setPestana(p.id), children: p.nombre }, p.id))) }), Object.keys(config).length === 0 && !error ? (0, jsx_runtime_1.jsx)(ui_1.Cargando, {}) : null, pestana === 'empresa' ? ((0, jsx_runtime_1.jsx)(SeccionEmpresa, { valor: valor, guardar: guardarClave, guardando: guardando })) : null, pestana === 'horario' ? ((0, jsx_runtime_1.jsx)(SeccionHorario, { valor: valor, guardar: guardarClave, guardando: guardando })) : null, pestana === 'evento' ? ((0, jsx_runtime_1.jsx)(SeccionEvento, { valor: valor, guardar: guardarClave, guardando: guardando })) : null, pestana === 'reservas' ? ((0, jsx_runtime_1.jsx)(SeccionReservas, { valor: valor, guardar: guardarClave, guardando: guardando, parametros: parametros })) : null, pestana === 'pagos' ? ((0, jsx_runtime_1.jsx)(SeccionPagos, { valor: valor, guardar: guardarClave, guardando: guardando })) : null, pestana === 'rubros' ? (0, jsx_runtime_1.jsx)(SeccionRubros, { rubros: rubros, onCambio: cargar }) : null, pestana === 'textos' ? ((0, jsx_runtime_1.jsx)(SeccionTextos, { valor: valor, guardar: guardarClave, guardando: guardando })) : null, pestana === 'web' ? (0, jsx_runtime_1.jsx)(SeccionWeb, { valor: valor, guardar: guardarClave, guardando: guardando }) : null] }));
}
function SeccionEmpresa(props) {
    const [campos, setCampos] = (0, react_1.useState)({});
    const v = (campo) => { var _a; return (_a = campos[campo]) !== null && _a !== void 0 ? _a : props.valor('empresa', campo); };
    const cambiar = (campo) => (e) => setCampos((previos) => ({ ...previos, [campo]: e.target.value }));
    return ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Datos de la empresa" }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Raz\u00F3n social*", children: (0, jsx_runtime_1.jsx)("input", { value: v('razon_social'), onChange: cambiar('razon_social') }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "NIT*", children: (0, jsx_runtime_1.jsx)("input", { value: v('nit'), onChange: cambiar('nit') }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Correo de env\u00EDo*", ayuda: "Todo correo sale del buz\u00F3n de EMC (docs/09).", children: (0, jsx_runtime_1.jsx)("input", { type: "email", value: v('correo_envio'), onChange: cambiar('correo_envio') }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Contacto*", children: (0, jsx_runtime_1.jsx)("input", { value: v('contacto'), onChange: cambiar('contacto') }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Direcci\u00F3n*", children: (0, jsx_runtime_1.jsx)("input", { value: v('direccion'), onChange: cambiar('direccion') }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Tel\u00E9fono", children: (0, jsx_runtime_1.jsx)("input", { value: v('telefono'), onChange: cambiar('telefono') }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Web", children: (0, jsx_runtime_1.jsx)("input", { value: v('web'), onChange: cambiar('web') }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Ciudad", children: (0, jsx_runtime_1.jsx)("input", { value: v('ciudad'), onChange: cambiar('ciudad') }) })] }), (0, jsx_runtime_1.jsx)("div", { className: "fila-acciones", children: (0, jsx_runtime_1.jsx)("button", { className: "boton", disabled: props.guardando, onClick: () => props.guardar('empresa', campos), children: "Guardar datos de la empresa" }) })] }));
}
function SeccionHorario(props) {
    const [campos, setCampos] = (0, react_1.useState)({});
    const v = (campo) => { var _a; return (_a = campos[campo]) !== null && _a !== void 0 ? _a : props.valor('horario', campo); };
    const cambiar = (campo) => (e) => setCampos((previos) => ({ ...previos, [campo]: e.target.value }));
    return ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Horario y zona" }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Zona horaria", ayuda: "El sistema opera en America/La_Paz (T6).", children: (0, jsx_runtime_1.jsx)("input", { value: v('zona') || 'America/La_Paz', onChange: cambiar('zona') }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "D\u00EDas de atenci\u00F3n", children: (0, jsx_runtime_1.jsx)("input", { value: v('dias'), onChange: cambiar('dias'), placeholder: "lunes a s\u00E1bado" }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Hora de apertura", children: (0, jsx_runtime_1.jsx)("input", { type: "time", value: v('hora_apertura'), onChange: cambiar('hora_apertura') }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Hora de cierre", children: (0, jsx_runtime_1.jsx)("input", { type: "time", value: v('hora_cierre'), onChange: cambiar('hora_cierre') }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Ventana operativa para avisos", children: (0, jsx_runtime_1.jsx)("input", { value: v('ventana_operativa'), onChange: cambiar('ventana_operativa'), placeholder: "08:00 a 20:00" }) })] }), (0, jsx_runtime_1.jsx)("div", { className: "fila-acciones", children: (0, jsx_runtime_1.jsx)("button", { className: "boton", disabled: props.guardando, onClick: () => props.guardar('horario', campos), children: "Guardar horario" }) })] }));
}
function SeccionEvento(props) {
    const [campos, setCampos] = (0, react_1.useState)({});
    const v = (campo) => { var _a; return (_a = campos[campo]) !== null && _a !== void 0 ? _a : props.valor('evento', campo); };
    const cambiar = (campo) => (e) => setCampos((previos) => ({ ...previos, [campo]: e.target.value }));
    return ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Evento" }), (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "Datos publicados: Expo Inmobiliaria y Construcci\u00F3n EMC El Alto 2027, 21 al 23 de abril de 2027. La cuenta regresiva del sitio los lee de aqu\u00ED (RF-17)." }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Nombre", children: (0, jsx_runtime_1.jsx)("input", { value: v('nombre'), onChange: cambiar('nombre') }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Lugar", children: (0, jsx_runtime_1.jsx)("input", { value: v('lugar'), onChange: cambiar('lugar') }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Fecha de inicio", children: (0, jsx_runtime_1.jsx)("input", { type: "date", value: v('fecha_inicio'), onChange: cambiar('fecha_inicio') }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Fecha de fin", children: (0, jsx_runtime_1.jsx)("input", { type: "date", value: v('fecha_fin'), onChange: cambiar('fecha_fin') }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Meta de ocupaci\u00F3n (%)", children: (0, jsx_runtime_1.jsx)("input", { type: "number", min: 1, max: 100, value: v('meta_ocupacion'), onChange: cambiar('meta_ocupacion') }) })] }), (0, jsx_runtime_1.jsx)("div", { className: "fila-acciones", children: (0, jsx_runtime_1.jsx)("button", { className: "boton", disabled: props.guardando, onClick: () => props.guardar('evento', campos), children: "Guardar evento" }) })] }));
}
function SeccionReservas(props) {
    const [campos, setCampos] = (0, react_1.useState)({});
    const v = (campo) => { var _a; return (_a = campos[campo]) !== null && _a !== void 0 ? _a : props.valor('reservas', campo); };
    const cambiar = (campo) => (e) => setCampos((previos) => ({ ...previos, [campo]: e.target.value }));
    return ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Reservas y plazos" }), props.parametros ? ((0, jsx_runtime_1.jsxs)(ui_1.Aviso, { tipo: "info", children: ["Valores vigentes en el sistema ahora mismo: retenci\u00F3n ", props.parametros.retencion_minutos, ' ', "min \u00B7 negociaci\u00F3n ", props.parametros.negociacion_dias, " d\u00EDas \u00B7 aviso", ' ', props.parametros.aviso_vencimiento_horas, " h antes \u00B7 zona ", props.parametros.zona_horaria, "."] })) : null, (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Retenci\u00F3n del formulario (minutos)", ayuda: "10 minutos por defecto (docs/07).", children: (0, jsx_runtime_1.jsx)("input", { type: "number", min: 1, value: v('retencion_minutos'), onChange: cambiar('retencion_minutos') }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "D\u00EDas de negociaci\u00F3n", ayuda: "3 d\u00EDas por defecto; la extensi\u00F3n dura 3 d\u00EDas.", children: (0, jsx_runtime_1.jsx)("input", { type: "number", min: 1, value: v('negociacion_dias'), onChange: cambiar('negociacion_dias') }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Aviso de vencimiento (horas)", children: (0, jsx_runtime_1.jsx)("input", { type: "number", min: 1, value: v('aviso_vencimiento_horas'), onChange: cambiar('aviso_vencimiento_horas') }) })] }), (0, jsx_runtime_1.jsx)("div", { className: "fila-acciones", children: (0, jsx_runtime_1.jsx)("button", { className: "boton", disabled: props.guardando, onClick: () => props.guardar('reservas', campos), children: "Guardar plazos" }) })] }));
}
function SeccionPagos(props) {
    const [campos, setCampos] = (0, react_1.useState)({});
    const v = (campo) => { var _a; return (_a = campos[campo]) !== null && _a !== void 0 ? _a : props.valor('pagos', campo); };
    const cambiar = (campo) => (e) => setCampos((previos) => ({ ...previos, [campo]: e.target.value }));
    return ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Pagos" }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Moneda base", ayuda: "USD. Se admiten bolivianos con tipo de cambio (RF-49).", children: (0, jsx_runtime_1.jsx)("input", { value: v('moneda_base') || 'USD', onChange: cambiar('moneda_base') }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Tipo de cambio (Bs por USD)", ayuda: "Sin \u00E9l no se aceptan pagos en bolivianos.", children: (0, jsx_runtime_1.jsx)("input", { value: v('tipo_cambio'), onChange: cambiar('tipo_cambio'), inputMode: "decimal", placeholder: "6.96" }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Descuento m\u00E1ximo del ejecutivo (%)", ayuda: "Sin definici\u00F3n, el permitido es 0 (docs/07).", children: (0, jsx_runtime_1.jsx)("input", { value: v('descuento_max_pct'), onChange: cambiar('descuento_max_pct'), inputMode: "decimal" }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Vigencia de documentos (horas)", children: (0, jsx_runtime_1.jsx)("input", { value: v('vigencia_documentos_horas'), onChange: cambiar('vigencia_documentos_horas'), inputMode: "numeric" }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Fecha l\u00EDmite de saldo", ayuda: "Por defecto, 15 d\u00EDas antes de la feria (docs/07).", children: (0, jsx_runtime_1.jsx)("input", { type: "date", value: v('fecha_limite_saldo'), onChange: cambiar('fecha_limite_saldo') }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Cuenta m\u00EDnima (%)", ayuda: "La primera cuota es de al menos el 50 % (docs/07).", children: (0, jsx_runtime_1.jsx)("input", { value: v('cuota_minima_pct') || '50', onChange: cambiar('cuota_minima_pct'), inputMode: "decimal" }) })] }), (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", children: [(0, jsx_runtime_1.jsx)("button", { className: "boton", disabled: props.guardando, onClick: () => props.guardar('pagos', campos), children: "Guardar par\u00E1metros de pago" }), (0, jsx_runtime_1.jsx)("a", { className: "boton secundario", href: "/cuentas-qr", children: "Administrar cuentas y QR" })] })] }));
}
function SeccionRubros(props) {
    const [nombre, setNombre] = (0, react_1.useState)('');
    const [error, setError] = (0, react_1.useState)(null);
    async function crear() {
        setError(null);
        try {
            await api_1.api.post('/v1/admin/rubros', { nombre });
            setNombre('');
            props.onCambio();
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    async function alternar(rubro) {
        setError(null);
        try {
            // La ruta DELETE alterna el estado del rubro en la API (lo desactiva si está activo).
            await api_1.api.delete(`/v1/admin/rubros/${rubro.id}`);
            props.onCambio();
        }
        catch (e) {
            setError((0, ui_1.mensajeDeError)(e));
        }
    }
    return ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Cat\u00E1logo de rubros" }), (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "Cat\u00E1logo inicial tomado del sitio publicado (docs/11 \u00A711.5, pregunta P3). El Admin lo edita aqu\u00ED; las empresas y el formulario web lo usan." }), error ? (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "error", children: error }) : null, (0, jsx_runtime_1.jsxs)("div", { className: "fila-acciones", style: { marginBottom: '1rem' }, children: [(0, jsx_runtime_1.jsx)("input", { value: nombre, onChange: (e) => setNombre(e.target.value), placeholder: "Nuevo rubro", maxLength: 120 }), (0, jsx_runtime_1.jsx)("button", { className: "boton", onClick: crear, disabled: !nombre.trim(), children: "Agregar rubro" })] }), props.rubros === null ? ((0, jsx_runtime_1.jsx)(ui_1.Cargando, {})) : ((0, jsx_runtime_1.jsx)("div", { className: "fila-acciones", children: props.rubros.map((rubro) => ((0, jsx_runtime_1.jsx)("span", { className: `insignia ${rubro.activo ? 'verde' : 'gris'}`, style: { cursor: 'pointer' }, title: rubro.activo ? 'Clic para desactivar' : 'Clic para reactivar', onClick: () => alternar(rubro), children: rubro.nombre }, rubro.id))) }))] }));
}
function SeccionTextos(props) {
    const [campos, setCampos] = (0, react_1.useState)({});
    const v = (campo) => { var _a; return (_a = campos[campo]) !== null && _a !== void 0 ? _a : props.valor('textos_legales', campo); };
    return ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Textos legales y cl\u00E1usulas" }), (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "Textos revisados legalmente y aprobados por el propietario (docs/11 \u00A711.3): se registran y publican desde aqu\u00ED y las plantillas de contrato los usan." }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Cl\u00E1usulas del contrato", children: (0, jsx_runtime_1.jsx)("textarea", { rows: 8, value: v('clausulas'), onChange: (e) => setCampos((previos) => ({ ...previos, clausulas: e.target.value })) }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Textos legales del sitio", children: (0, jsx_runtime_1.jsx)("textarea", { rows: 5, value: v('textos'), onChange: (e) => setCampos((previos) => ({ ...previos, textos: e.target.value })) }) }), (0, jsx_runtime_1.jsx)("div", { className: "fila-acciones", children: (0, jsx_runtime_1.jsx)("button", { className: "boton", disabled: props.guardando, onClick: () => props.guardar('textos_legales', campos), children: "Publicar textos legales" }) })] }));
}
function SeccionWeb(props) {
    const [campos, setCampos] = (0, react_1.useState)({});
    const v = (campo) => { var _a; return (_a = campos[campo]) !== null && _a !== void 0 ? _a : props.valor('web', campo); };
    const cambiar = (campo) => (e) => setCampos((previos) => ({ ...previos, [campo]: e.target.value }));
    return ((0, jsx_runtime_1.jsxs)("div", { className: "tarjeta", children: [(0, jsx_runtime_1.jsx)("h2", { children: "Sitio web" }), (0, jsx_runtime_1.jsx)(ui_1.Aviso, { tipo: "info", children: "El sitio existente lee estos datos de la API (RF-17). Las cifras de impacto, empresas, auspiciadores y sedes publicadas no forman parte de esta plataforma y no se tocan (docs/11 \u00A711.8)." }), (0, jsx_runtime_1.jsxs)("div", { className: "rejilla-2", children: [(0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "URL del sitio", children: (0, jsx_runtime_1.jsx)("input", { value: v('url'), onChange: cambiar('url'), placeholder: "https://www.expoinmobiliariayconstruccion.com" }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Correo de contacto publicado", children: (0, jsx_runtime_1.jsx)("input", { value: v('contacto_correo'), onChange: cambiar('contacto_correo'), placeholder: "ventas@expoinmobiliariayconstruccion.com" }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Tel\u00E9fono de contacto publicado", children: (0, jsx_runtime_1.jsx)("input", { value: v('contacto_telefono'), onChange: cambiar('contacto_telefono') }) }), (0, jsx_runtime_1.jsx)(ui_1.Campo, { etiqueta: "Texto de bienvenida", children: (0, jsx_runtime_1.jsx)("input", { value: v('texto_bienvenida'), onChange: cambiar('texto_bienvenida') }) })] }), (0, jsx_runtime_1.jsx)("div", { className: "fila-acciones", children: (0, jsx_runtime_1.jsx)("button", { className: "boton", disabled: props.guardando, onClick: () => props.guardar('web', campos), children: "Guardar datos de la web" }) })] }));
}
