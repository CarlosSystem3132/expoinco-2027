"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.NOMBRE_ESTADO = void 0;
exports.default = MapaPlano;
const jsx_runtime_1 = require("react/jsx-runtime");
// Plano de stands del panel con el MISMO diseño del plano de la página pública (petición
// del propietario, docs/15 entrada 21): misma arena de óvalos, pasillo, accesos, tipografía,
// colores base y mapa de coordenadas del sitio (InteractivePlano.tsx). Aquí se amplían los
// estados que el Admin necesita distinguir (los cinco de docs/07 más inhabilitado) y los
// modos de uso: ver detalle o elegir stands para una venta.
const react_1 = require("react");
// Coordenadas del plano oficial del Polideportivo: las mismas del sitio público.
const STAND_COORDS = {
    1: { x: 434, y: 292, tx: 451, ty: 304 }, 2: { x: 434, y: 264, tx: 451, ty: 276 },
    3: { x: 434, y: 236, tx: 451, ty: 248 }, 4: { x: 343, y: 168, tx: 360, ty: 180 },
    5: { x: 304, y: 168, tx: 321, ty: 180 }, 6: { x: 212, y: 236, tx: 229, ty: 248 },
    7: { x: 212, y: 264, tx: 229, ty: 276 }, 8: { x: 212, y: 292, tx: 229, ty: 304 },
    9: { x: 212, y: 372, tx: 229, ty: 384 }, 10: { x: 212, y: 400, tx: 229, ty: 412 },
    11: { x: 212, y: 428, tx: 229, ty: 440 }, 12: { x: 304, y: 496, tx: 321, ty: 508 },
    13: { x: 343, y: 496, tx: 360, ty: 508 }, 14: { x: 434, y: 428, tx: 451, ty: 440 },
    15: { x: 434, y: 400, tx: 451, ty: 412 }, 16: { x: 434, y: 372, tx: 451, ty: 384 },
    17: { x: 382, y: 456, tx: 399, ty: 468 }, 18: { x: 382, y: 428, tx: 399, ty: 440 },
    19: { x: 382, y: 400, tx: 399, ty: 412 }, 20: { x: 382, y: 372, tx: 399, ty: 384 },
    21: { x: 382, y: 344, tx: 399, ty: 356 }, 22: { x: 382, y: 292, tx: 399, ty: 304 },
    23: { x: 382, y: 264, tx: 399, ty: 276 }, 24: { x: 382, y: 236, tx: 399, ty: 248 },
    25: { x: 382, y: 208, tx: 399, ty: 220 }, 26: { x: 343, y: 456, tx: 360, ty: 468 },
    27: { x: 343, y: 428, tx: 360, ty: 440 }, 28: { x: 343, y: 400, tx: 360, ty: 412 },
    29: { x: 343, y: 372, tx: 360, ty: 384 }, 30: { x: 343, y: 344, tx: 360, ty: 356 },
    31: { x: 343, y: 292, tx: 360, ty: 304 }, 32: { x: 343, y: 264, tx: 360, ty: 276 },
    33: { x: 343, y: 236, tx: 360, ty: 248 }, 34: { x: 343, y: 208, tx: 360, ty: 220 },
    35: { x: 304, y: 456, tx: 321, ty: 468 }, 36: { x: 304, y: 428, tx: 321, ty: 440 },
    37: { x: 304, y: 400, tx: 321, ty: 412 }, 38: { x: 304, y: 372, tx: 321, ty: 384 },
    39: { x: 304, y: 344, tx: 321, ty: 356 }, 40: { x: 304, y: 292, tx: 321, ty: 304 },
    41: { x: 304, y: 264, tx: 321, ty: 276 }, 42: { x: 304, y: 236, tx: 321, ty: 248 },
    43: { x: 304, y: 208, tx: 321, ty: 220 }, 44: { x: 265, y: 456, tx: 282, ty: 468 },
    45: { x: 265, y: 428, tx: 282, ty: 440 }, 46: { x: 265, y: 400, tx: 282, ty: 412 },
    47: { x: 265, y: 372, tx: 282, ty: 384 }, 48: { x: 265, y: 344, tx: 282, ty: 356 },
    49: { x: 265, y: 292, tx: 282, ty: 304 }, 50: { x: 265, y: 264, tx: 282, ty: 276 },
    51: { x: 265, y: 236, tx: 282, ty: 248 }, 52: { x: 265, y: 208, tx: 282, ty: 220 },
};
exports.NOMBRE_ESTADO = {
    disponible: 'Disponible',
    bloqueado: 'Bloqueado',
    negociacion: 'En negociación',
    reservado: 'Reservado',
    vendido: 'Vendido',
};
function MapaPlano(props) {
    const [tooltip, setTooltip] = (0, react_1.useState)({ show: false, x: 0, y: 0, text: '' });
    const contenedor = (0, react_1.useRef)(null);
    const porNumero = (0, react_1.useMemo)(() => {
        const mapa = new Map();
        for (const stand of props.stands)
            mapa.set(stand.numero, stand);
        return mapa;
    }, [props.stands]);
    const cantidad = Math.max(52, ...props.stands.map((s) => s.numero));
    function atenuado(stand) {
        if (!stand)
            return true;
        if (props.modo === 'seleccion') {
            // En la venta directa solo cuentan los disponibles y habilitados.
            return stand.estado !== 'disponible' || !stand.habilitado;
        }
        if (props.filtroSector && stand.sector !== props.filtroSector)
            return true;
        if (props.filtroEstado === 'inhabilitado')
            return stand.habilitado;
        if (props.filtroEstado)
            return stand.estado !== props.filtroEstado;
        return false;
    }
    function clic(stand) {
        if (!stand || atenuado(stand))
            return;
        props.onClickStand(stand);
    }
    function moverRaton(e) {
        const target = e.target.closest('.stand-node');
        if (!target || !contenedor.current) {
            setTooltip((previo) => ({ ...previo, show: false }));
            return;
        }
        const numero = parseInt(target.getAttribute('data-id') || '', 10);
        const stand = porNumero.get(numero);
        if (!stand)
            return;
        const rect = contenedor.current.getBoundingClientRect();
        const estado = stand.habilitado ? exports.NOMBRE_ESTADO[stand.estado] : 'Inhabilitado';
        setTooltip({
            show: true,
            x: e.clientX - rect.left,
            y: e.clientY - rect.top,
            text: `STAND ${stand.codigo} · ${estado} · $us ${stand.precio.toLocaleString('es-BO')}`,
        });
    }
    function tecla(e, numero) {
        if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            clic(porNumero.get(numero));
        }
    }
    return ((0, jsx_runtime_1.jsxs)("div", { className: "mapa-arena", children: [(0, jsx_runtime_1.jsxs)("div", { className: "venue-caption", children: [(0, jsx_runtime_1.jsx)("span", { children: "Polideportivo H\u00E9roes de Octubre \u00B7 El Alto" }), (0, jsx_runtime_1.jsxs)("span", { children: [props.stands.length, " stands \u00B7 plano en vivo"] })] }), (0, jsx_runtime_1.jsxs)("div", { className: "arena-svg-container", ref: contenedor, onClick: (e) => {
                    const target = e.target.closest('.stand-node');
                    if (!target)
                        return;
                    const numero = parseInt(target.getAttribute('data-id') || '', 10);
                    clic(porNumero.get(numero));
                }, onMouseMove: moverRaton, onMouseLeave: () => setTooltip((previo) => ({ ...previo, show: false })), children: [tooltip.show ? ((0, jsx_runtime_1.jsx)("div", { className: "stand-hover-tooltip", style: { display: 'block', left: `${tooltip.x}px`, top: `${tooltip.y}px` }, children: tooltip.text })) : null, (0, jsx_runtime_1.jsxs)("svg", { className: "arena-map-svg", viewBox: "90 60 500 520", xmlns: "http://www.w3.org/2000/svg", role: "group", "aria-label": "Plano de stands del Polideportivo H\u00E9roes de Octubre", children: [(0, jsx_runtime_1.jsx)("rect", { x: "90", y: "60", width: "500", height: "520", fill: "#14120f" }), (0, jsx_runtime_1.jsx)("ellipse", { cx: "340", cy: "330", rx: "245", ry: "230", fill: "#1e1b16", stroke: "#484133", strokeWidth: "2" }), (0, jsx_runtime_1.jsx)("ellipse", { cx: "340", cy: "330", rx: "230", ry: "215", fill: "#28241c", stroke: "#544c3c", strokeWidth: "1.5" }), (0, jsx_runtime_1.jsx)("text", { x: "340", y: "114", fill: "#c9c4b6", fontSize: "9", fontFamily: "'JetBrains Mono',monospace", fontWeight: "700", letterSpacing: "1.5", textAnchor: "middle", children: "ESCENARIO / ZONA PREFERENCIAL" }), (0, jsx_runtime_1.jsx)("ellipse", { cx: "340", cy: "330", rx: "210", ry: "195", fill: "#181511", stroke: "#fbf8f2", strokeWidth: "2.5" }), (0, jsx_runtime_1.jsx)("ellipse", { cx: "340", cy: "330", rx: "202", ry: "187", fill: "none", stroke: "rgba(255,255,255,0.25)", strokeWidth: "1", strokeDasharray: "4,4" }), (0, jsx_runtime_1.jsx)("rect", { x: "256", y: "200", width: "168", height: "288", rx: "5", fill: "rgba(0,0,0,0.12)", stroke: "#fbf8f2", strokeWidth: "1.5", strokeDasharray: "4,3" }), (0, jsx_runtime_1.jsx)("rect", { x: "258", y: "320", width: "164", height: "20", fill: "rgba(0,0,0,0.22)", rx: "2" }), (0, jsx_runtime_1.jsx)("text", { x: "340", y: "333", fill: "rgba(255,255,255,0.85)", fontSize: "8", fontFamily: "'JetBrains Mono',monospace", fontWeight: "700", letterSpacing: "2", textAnchor: "middle", children: "PASILLO" }), (0, jsx_runtime_1.jsx)("text", { x: "340", y: "156", fill: "#ffffff", fontSize: "8.5", fontFamily: "'JetBrains Mono',monospace", fontWeight: "700", letterSpacing: "1.5", textAnchor: "middle", children: "\u25B2 ACCESO NORTE \u25B2" }), (0, jsx_runtime_1.jsx)("text", { x: "340", y: "555", fill: "#e8e4d8", fontSize: "8.5", fontFamily: "'JetBrains Mono',monospace", fontWeight: "700", letterSpacing: "1.5", textAnchor: "middle", children: "\u25BC ACCESO PRINCIPAL SUR \u25BC" }), Array.from({ length: cantidad }, (_, i) => i + 1).map((numero) => {
                                const coords = STAND_COORDS[numero];
                                const stand = porNumero.get(numero);
                                if (!coords || !stand)
                                    return null;
                                const estaSeleccionado = (props.seleccionados ? stand.id in props.seleccionados : false) ||
                                    props.resaltado === stand.id;
                                return ((0, jsx_runtime_1.jsxs)("g", { className: [
                                        'stand-node',
                                        `estado-${stand.habilitado ? stand.estado : 'inhabilitado'}`,
                                        estaSeleccionado ? 'active' : '',
                                        atenuado(stand) ? 'dimmed' : '',
                                    ].join(' '), "data-id": numero, role: "button", tabIndex: atenuado(stand) ? -1 : 0, "aria-pressed": estaSeleccionado, "aria-label": `Stand ${stand.codigo}, ${stand.habilitado ? exports.NOMBRE_ESTADO[stand.estado] : 'Inhabilitado'}`, onKeyDown: (e) => tecla(e, numero), children: [(0, jsx_runtime_1.jsx)("rect", { className: "stand-box", x: coords.x, y: coords.y, width: "34", height: "24", rx: "3" }), (0, jsx_runtime_1.jsx)("text", { className: "stand-num", x: coords.tx, y: coords.ty, children: numero })] }, numero));
                            })] })] }), (0, jsx_runtime_1.jsxs)("div", { className: "leyenda-arena", children: [(0, jsx_runtime_1.jsxs)("span", { children: [(0, jsx_runtime_1.jsx)("i", { className: "muestra estado-disponible" }), " Disponible"] }), (0, jsx_runtime_1.jsxs)("span", { children: [(0, jsx_runtime_1.jsx)("i", { className: "muestra estado-bloqueado" }), " Bloqueado"] }), (0, jsx_runtime_1.jsxs)("span", { children: [(0, jsx_runtime_1.jsx)("i", { className: "muestra estado-negociacion" }), " En negociaci\u00F3n"] }), (0, jsx_runtime_1.jsxs)("span", { children: [(0, jsx_runtime_1.jsx)("i", { className: "muestra estado-reservado" }), " Reservado"] }), (0, jsx_runtime_1.jsxs)("span", { children: [(0, jsx_runtime_1.jsx)("i", { className: "muestra estado-vendido" }), " Vendido"] }), (0, jsx_runtime_1.jsxs)("span", { children: [(0, jsx_runtime_1.jsx)("i", { className: "muestra estado-inhabilitado" }), " Inhabilitado"] })] })] }));
}
