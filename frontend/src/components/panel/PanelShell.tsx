// Estructura del panel: menú de docs/03 §1. En escritorio el menú es lateral fijo; en
// pantallas pequeñas (≤900 px) se oculta y se abre con un botón hamburguesa en una barra
// superior fija, con cajón deslizante y velo (petición del propietario, docs/15 entrada 21).
// Guarda de sesión: sin sesión → /login; con cambio de contraseña pendiente →
// /cambiar-password. La API valida todos los permisos (T3).
import { useEffect, useState, type ReactNode } from 'react';
import {
  asegurarSesion,
  cerrarSesion,
  usuarioActual,
  type UsuarioSesion,
} from '../../lib/panel/auth';
import { Aviso, Cargando } from './ui';

interface ItemMenu {
  nombre: string;
  ruta?: string;
  fase?: string;
}

// Menú completo de docs/03 §1, íntegro tras W3 (docs/10).
const MENU: ItemMenu[] = [
  { nombre: 'Inicio', ruta: '/panel/inicio' },
  { nombre: 'Empresas', ruta: '/panel/empresas' },
  { nombre: 'Plano e inventario', ruta: '/panel/inventario' },
  { nombre: 'Paquetes', ruta: '/panel/paquetes' },
  { nombre: 'Reservas y ventas', ruta: '/panel/operaciones' },
  { nombre: 'Pagos', ruta: '/panel/pagos' },
  { nombre: 'Promociones y comunicados', ruta: '/panel/promociones' },
  { nombre: 'Plantillas', ruta: '/panel/plantillas' },
  { nombre: 'Envíos', ruta: '/panel/envios' },
  { nombre: 'Ejecutivos', ruta: '/panel/ejecutivos' },
  { nombre: 'Chat y FAQ', ruta: '/panel/chat-faq' },
  { nombre: 'Reportes', ruta: '/panel/reportes' },
  { nombre: 'Agentes IA', ruta: '/panel/agentes-ia' },
  { nombre: 'Configuración', ruta: '/panel/configuracion' },
  { nombre: 'Auditoría', ruta: '/panel/auditoria' },
];

export default function PanelShell(props: { activo: string; children: ReactNode }) {
  const [usuario, setUsuario] = useState<UsuarioSesion | null>(usuarioActual());
  const [estado, setEstado] = useState<'cargando' | 'lista' | 'sin-sesion'>('cargando');
  const [menuAbierto, setMenuAbierto] = useState(false);

  useEffect(() => {
    let vivo = true;
    asegurarSesion().then((u) => {
      if (!vivo) return;
      if (!u) {
        setEstado('sin-sesion');
        window.location.href = '/panel/login';
        return;
      }
      if (u.debe_cambiar_password) {
        window.location.href = '/panel/cambiar-password';
        return;
      }
      if (u.rol !== 'admin') {
        setEstado('sin-sesion');
        window.location.href = '/panel/login';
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
    return (
      <div className="contenido">
        <Cargando texto="Verificando la sesión…" />
      </div>
    );
  }

  const seccionActiva =
    MENU.find((item) => item.ruta === props.activo)?.nombre ?? 'Panel';

  return (
    <div className="panel">
      {/* Barra superior solo en pantallas pequeñas: botón hamburguesa y sección activa. */}
      <header className="barra-movil">
        <button
          type="button"
          className="boton-hamburguesa"
          aria-label={menuAbierto ? 'Cerrar menú' : 'Abrir menú'}
          aria-expanded={menuAbierto}
          aria-controls="menu-lateral"
          onClick={() => setMenuAbierto((abierto) => !abierto)}
        >
          <span />
          <span />
          <span />
        </button>
        <div className="marca-movil">
          EXPO<span>INCO</span>
        </div>
        <div className="seccion-movil">{seccionActiva}</div>
      </header>

      {/* Velo oscuro detrás del cajón; tocarlo cierra el menú. */}
      {menuAbierto ? (
        <div className="velo-menu activo" onClick={() => setMenuAbierto(false)} aria-hidden="true" />
      ) : null}

      <nav id="menu-lateral" className={`lateral ${menuAbierto ? 'abierto' : ''}`} aria-label="Menú del panel">
        <div className="marca">
          EXPOINCO
          <button
            type="button"
            className="cerrar-menu-movil"
            aria-label="Cerrar menú"
            onClick={() => setMenuAbierto(false)}
          >
            ✕
          </button>
        </div>
        <div className="submarca">Panel comercial · EMC El Alto 2027</div>
        {MENU.map((item) =>
          item.ruta ? (
            <a
              key={item.nombre}
              href={item.ruta}
              className={props.activo === item.ruta ? 'activo' : ''}
              onClick={() => setMenuAbierto(false)}
            >
              {item.nombre}
            </a>
          ) : (
            <a key={item.nombre} className="deshabilitado" aria-disabled="true" title={`Llega en la fase ${item.fase}`}>
              {item.nombre}
              <span className="fase">{item.fase}</span>
            </a>
          ),
        )}
        <div className="sesion">
          <div>{usuario?.nombre ?? usuario?.correo}</div>
          <div className="tenue" style={{ color: '#9a9a9a' }}>
            {usuario?.correo}
          </div>
          <button
            className="boton secundario pequeno"
            style={{ marginTop: '0.6rem' }}
            onClick={async () => {
              await cerrarSesion();
              window.location.href = '/panel/login';
            }}
          >
            Cerrar sesión
          </button>
        </div>
      </nav>
      <main className="contenido">{props.children}</main>
    </div>
  );
}

/** Aviso reutilizable para secciones que llegan en fases posteriores (docs/10). */
export function Proximamente(props: { seccion: string; fase: string }) {
  return (
    <Aviso tipo="info">
      {props.seccion} llega en la fase {props.fase} del plan de desarrollo (docs/10). La API ya
      está lista; esta pantalla se construye en esa fase.
    </Aviso>
  );
}
