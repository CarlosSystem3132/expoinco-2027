// Sesión del panel: access token solo en memoria, refresh en cookie httpOnly (docs/06, T17).
import { api } from './api';

export interface UsuarioSesion {
  id: string;
  correo: string;
  rol: 'admin' | 'ejecutivo';
  nombre: string | null;
  apellido: string | null;
  whatsapp: string;
  debe_cambiar_password: boolean;
}

interface RespuestaLogin {
  access_token: string;
  refresh_token: string;
  expira_en_minutos: number;
  debe_cambiar_password: boolean;
  usuario: UsuarioSesion;
}

// El access token vive únicamente en memoria: nunca en localStorage ni cookies legibles.
let accessToken: string | null = null;
let usuario: UsuarioSesion | null = null;
const BASE: string = import.meta.env.PUBLIC_API_URL ?? 'http://localhost:8000';

type Oyente = (u: UsuarioSesion | null) => void;
const oyentes = new Set<Oyente>();

export function suscribirSesion(oyente: Oyente): () => void {
  oyentes.add(oyente);
  return () => oyentes.delete(oyente);
}

function notificar() {
  for (const oyente of oyentes) oyente(usuario);
}

export function usuarioActual(): UsuarioSesion | null {
  return usuario;
}

export function asegurarToken(): string | null {
  return accessToken;
}

export function cerrarSesionLocal(): void {
  accessToken = null;
  usuario = null;
  notificar();
}

/** Inicia sesión. Devuelve el usuario; el refresh queda en la cookie httpOnly. */
export async function iniciarSesion(correo: string, password: string): Promise<UsuarioSesion> {
  const respuesta = await fetch(`${BASE}/v1/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ correo, password, dispositivo: 'panel-web' }),
    credentials: 'include',
  });
  const datos = await respuesta.json();
  if (!respuesta.ok) {
    throw new Error(datos?.mensaje ?? 'No se pudo iniciar sesión.');
  }
  const login = datos as RespuestaLogin;
  accessToken = login.access_token;
  usuario = login.usuario;
  notificar();
  return login.usuario;
}

/** Renueva el access token usando la cookie httpOnly (sin exponer el refresh al JS). */
export async function renovarSesion(): Promise<boolean> {
  try {
    const respuesta = await fetch(`${BASE}/v1/auth/refresh`, {
      method: 'POST',
      credentials: 'include',
    });
    if (!respuesta.ok) return false;
    const datos = (await respuesta.json()) as { access_token: string };
    accessToken = datos.access_token;
    return true;
  } catch {
    return false;
  }
}

/** Garantiza sesión al cargar una página del panel: renueva con la cookie si hace falta. */
export async function asegurarSesion(): Promise<UsuarioSesion | null> {
  if (accessToken && usuario) return usuario;
  const renovado = await renovarSesion();
  if (!renovado) {
    cerrarSesionLocal();
    return null;
  }
  try {
    usuario = await api.get<UsuarioSesion>('/v1/auth/yo');
  } catch {
    cerrarSesionLocal();
    return null;
  }
  notificar();
  return usuario;
}

/** Cierra la sesión en la API (revoca el refresh) y limpia el estado local. */
export async function cerrarSesion(): Promise<void> {
  try {
    await fetch(`${BASE}/v1/auth/logout`, { method: 'POST', credentials: 'include' });
  } catch {
    // Sin red: la limpieza local sigue siendo correcta.
  }
  cerrarSesionLocal();
}

/** Cambio de contraseña (obligatorio en el primer inicio, docs/11 §11.6). La API revoca
 * todas las sesiones: hay que iniciar sesión de nuevo con la contraseña nueva. */
export async function cambiarPassword(passwordActual: string, passwordNueva: string): Promise<void> {
  await api.post('/v1/auth/password', {
    password_actual: passwordActual,
    password_nueva: passwordNueva,
  });
  cerrarSesionLocal();
}
