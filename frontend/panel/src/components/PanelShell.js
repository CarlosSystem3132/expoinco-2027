"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.default = PanelShell;
exports.Proximamente = Proximamente;
const jsx_runtime_1 = require("react/jsx-runtime");
// Estructura del panel: menú de docs/03 §1. En escritorio el menú es lateral fijo; en
// pantallas pequeñas (≤900 px) se oculta y se abre con un botón hamburguesa en una barra
// superior fija, con cajón deslizante y velo (petición del propietario, docs/15 entrada 21).
// Guarda de sesión: sin sesión → /login; con cambio de contraseña pendiente →
// /cambiar-password. La API valida todos los permisos (T3).
const react_1 = require("react");
const auth_1 = require("../lib/auth");
const ui_1 = require("./ui");
// Menú completo de docs/03 §1, íntegro tras W3 (docs/10).
const MENU = [
    { nombre: 'Inicio', ruta: '/inicio' },
    { nombre: 'Empresas', ruta: '/empresas' },
    { nombre: 'Plano e inventario', ruta: '/inventario' },
    { nombre: 'Paquetes', ruta: '/paquetes' },
    { nombre: 'Reservas y ventas', ruta: '/operaciones' },
    { nombre: 'Pagos', ruta: '/pagos' },
    { nombre: 'Promociones y comunicados', ruta: '/promociones' },
    { nombre: 'Plantillas', ruta: '/plantillas' },
    { nombre: 'Envíos', ruta: '/envios' },
    { nombre: 'Ejecutivos', ruta: '/ejecutivos' },
    { nombre: 'Chat y FAQ', ruta: '/chat-faq' },
    { nombre: 'Reportes', ruta: '/reportes' },
    { nombre: 'Agentes IA', ruta: '/agentes-ia' },
    { nombre: 'Configuración', ruta: '/configuracion' },
    { nombre: 'Auditoría', ruta: '/auditoria' },
];
function PanelShell(props) {
    var _a, _b, _c;
    const [usuario, setUsuario] = (0, react_1.useState)((0, auth_1.usuarioActual)());
    const [estado, setEstado] = (0, react_1.useState)('cargando');
    const [menuAbierto, setMenuAbierto] = (0, react_1.useState)(false);
    (0, react_1.useEffect)(() => {
        let vivo = true;
        (0, auth_1.asegurarSesion)().then((u) => {
            if (!vivo)
                return;
            if (!u) {
                setEstado('sin-sesion');
                window.location.href = '/login';
                return;
            }
            if (u.debe_cambiar_password) {
                window.location.href = '/cambiar-password';
                return;
            }
            if (u.rol !== 'admin') {
                setEstado('sin-sesion');
                window.location.href = '/login';
                return;
            }
            setUsuario(u);
            setEstado('lista');
        });
        return () => {
            vivo = false;
        };
    }, []);
    if (estado === 'cargando') {
        return ((0, jsx_runtime_1.jsx)("div", { className: "contenido", children: (0, jsx_runtime_1.jsx)(ui_1.Cargando, { texto: "Verificando la sesi\u00F3n\u2026" }) }));
    }
    const seccionActiva = (_b = (_a = MENU.find((item) => item.ruta === props.activo)) === null || _a === void 0 ? void 0 : _a.nombre) !== null && _b !== void 0 ? _b : 'Panel';
    return ((0, jsx_runtime_1.jsxs)("div", { className: "panel", children: [(0, jsx_runtime_1.jsxs)("header", { className: "barra-movil", children: [(0, jsx_runtime_1.jsxs)("button", { type: "button", className: "boton-hamburguesa", "aria-label": menuAbierto ? 'Cerrar menú' : 'Abrir menú', "aria-expanded": menuAbierto, "aria-controls": "menu-lateral", onClick: () => setMenuAbierto((abierto) => !abierto), children: [(0, jsx_runtime_1.jsx)("span", {}), (0, jsx_runtime_1.jsx)("span", {}), (0, jsx_runtime_1.jsx)("span", {})] }), (0, jsx_runtime_1.jsxs)("div", { className: "marca-movil", children: ["EXPO", (0, jsx_runtime_1.jsx)("span", { children: "INCO" })] }), (0, jsx_runtime_1.jsx)("div", { className: "seccion-movil", children: seccionActiva })] }), menuAbierto ? ((0, jsx_runtime_1.jsx)("div", { className: "velo-menu", onClick: () => setMenuAbierto(false), "aria-hidden": "true" })) : null, (0, jsx_runtime_1.jsxs)("nav", { id: "menu-lateral", className: `lateral ${menuAbierto ? 'abierto' : ''}`, "aria-label": "Men\u00FA del panel", children: [(0, jsx_runtime_1.jsxs)("div", { className: "marca", children: ["EXPOINCO", (0, jsx_runtime_1.jsx)("button", { type: "button", className: "cerrar-menu-movil", "aria-label": "Cerrar men\u00FA", onClick: () => setMenuAbierto(false), children: "\u2715" })] }), (0, jsx_runtime_1.jsx)("div", { className: "submarca", children: "Panel comercial \u00B7 EMC El Alto 2027" }), MENU.map((item) => item.ruta ? ((0, jsx_runtime_1.jsx)("a", { href: item.ruta, className: props.activo === item.ruta ? 'activo' : '', onClick: () => setMenuAbierto(false), children: item.nombre }, item.nombre)) : ((0, jsx_runtime_1.jsxs)("a", { className: "deshabilitado", "aria-disabled": "true", title: `Llega en la fase ${item.fase}`, children: [item.nombre, (0, jsx_runtime_1.jsx)("span", { className: "fase", children: item.fase })] }, item.nombre))), (0, jsx_runtime_1.jsxs)("div", { className: "sesion", children: [(0, jsx_runtime_1.jsx)("div", { children: (_c = usuario === null || usuario === void 0 ? void 0 : usuario.nombre) !== null && _c !== void 0 ? _c : usuario === null || usuario === void 0 ? void 0 : usuario.correo }), (0, jsx_runtime_1.jsx)("div", { className: "tenue", style: { color: '#9a9a9a' }, children: usuario === null || usuario === void 0 ? void 0 : usuario.correo }), (0, jsx_runtime_1.jsx)("button", { className: "boton secundario pequeno", style: { marginTop: '0.6rem' }, onClick: async () => {
                                    await (0, auth_1.cerrarSesion)();
                                    window.location.href = '/login';
                                }, children: "Cerrar sesi\u00F3n" })] })] }), (0, jsx_runtime_1.jsx)("main", { className: "contenido", children: props.children })] }));
}
/** Aviso reutilizable para secciones que llegan en fases posteriores (docs/10). */
function Proximamente(props) {
    return ((0, jsx_runtime_1.jsxs)(ui_1.Aviso, { tipo: "info", children: [props.seccion, " llega en la fase ", props.fase, " del plan de desarrollo (docs/10). La API ya est\u00E1 lista; esta pantalla se construye en esa fase."] }));
}
