// Cliente HTTP del panel. La URL base viene de PUBLIC_API_URL (T16). Errores con la forma
// {codigo, mensaje, detalles} de docs/06 (T10); 401 dispara una renovación por cookie httpOnly.
import { asegurarToken, renovarSesion, cerrarSesionLocal } from './auth';

const BASE: string = import.meta.env.PUBLIC_API_URL ?? 'http://localhost:8000';

export class ErrorApi extends Error {
  codigo: string;
  detalles: unknown;
  status: number;

  constructor(status: number, codigo: string, mensaje: string, detalles: unknown) {
    super(mensaje);
    this.status = status;
    this.codigo = codigo;
    this.detalles = detalles;
  }
}

type Opciones = {
  metodo?: 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE';
  cuerpo?: unknown;
  formData?: FormData;
  cabeceras?: Record<string, string>;
  reintento?: boolean;
};

async function ejecutar<T>(ruta: string, opciones: Opciones = {}): Promise<T> {
  const token = asegurarToken();
  const cabeceras: Record<string, string> = { ...(opciones.cabeceras ?? {}) };
  if (token) cabeceras['Authorization'] = `Bearer ${token}`;
  if (opciones.cuerpo !== undefined) cabeceras['Content-Type'] = 'application/json';

  const respuesta = await fetch(`${BASE}${ruta}`, {
    method: opciones.metodo ?? 'GET',
    headers: cabeceras,
    body:
      opciones.formData ??
      (opciones.cuerpo !== undefined ? JSON.stringify(opciones.cuerpo) : undefined),
    credentials: 'include', // cookie httpOnly del token de renovación (docs/06)
  });

  if (respuesta.status === 401 && !opciones.reintento) {
    // El access token venció: una renovación con la cookie y un único reintento.
    const renovado = await renovarSesion();
    if (renovado) {
      return ejecutar<T>(ruta, { ...opciones, reintento: true });
    }
    cerrarSesionLocal();
    throw new ErrorApi(401, 'sesion_expirada', 'La sesión expiró. Inicie sesión de nuevo.', null);
  }

  if (respuesta.status === 204) {
    return undefined as T;
  }

  let datos: unknown = null;
  try {
    datos = await respuesta.json();
  } catch {
    datos = null;
  }

  if (!respuesta.ok) {
    const error = (datos ?? {}) as { codigo?: string; mensaje?: string; detalles?: unknown };
    throw new ErrorApi(
      respuesta.status,
      error.codigo ?? 'error',
      error.mensaje ?? 'Ocurrió un error inesperado.',
      error.detalles ?? null,
    );
  }
  return datos as T;
}

export const api = {
  get: <T>(ruta: string) => ejecutar<T>(ruta),
  post: <T>(ruta: string, cuerpo?: unknown, cabeceras?: Record<string, string>) =>
    ejecutar<T>(ruta, { metodo: 'POST', cuerpo, cabeceras }),
  patch: <T>(ruta: string, cuerpo?: unknown) => ejecutar<T>(ruta, { metodo: 'PATCH', cuerpo }),
  put: <T>(ruta: string, cuerpo?: unknown) => ejecutar<T>(ruta, { metodo: 'PUT', cuerpo }),
  delete: <T>(ruta: string) => ejecutar<T>(ruta, { metodo: 'DELETE' }),
  subir: <T>(ruta: string, formData: FormData) => ejecutar<T>(ruta, { metodo: 'POST', formData }),
  base: BASE,
};

/** Descarga un archivo privado de la API con la sesión (vista previa de QR, descargas). */
export async function descargarConSesion(ruta: string): Promise<Blob> {
  const token = asegurarToken();
  const respuesta = await fetch(`${BASE}${ruta}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    credentials: 'include',
  });
  if (!respuesta.ok) {
    throw new ErrorApi(respuesta.status, 'descarga_fallida', 'No se pudo descargar el archivo.', null);
  }
  return respuesta.blob();
}
