// Cliente de la API pública para el sitio (docs/03 §2, W4). Sin sesión: solo rutas
// /v1/public. La URL llega de PUBLIC_API_URL; nunca se escribe en el código (T16).

const BASE: string = import.meta.env.PUBLIC_API_URL ?? 'http://localhost:8000';

export interface StandPublico {
  id: string;
  codigo: string;
  numero: number;
  sector: string;
  ubicacion: string | null;
  area: string;
  precio_m2: string;
  precio_fijo: string | null;
  estado_web: 'disponible' | 'reservado' | 'vendido' | 'inhabilitado';
  habilitado: boolean;
}

export interface PaquetePublico {
  id: string;
  nombre: string;
  descripcion: string | null;
  precio: string;
  stands_incluidos: number;
  aplica_a: string;
  activo: boolean;
  orden: number;
  beneficios: { posicion_stand: number; texto: string; orden: number }[];
}

export interface EventoPublico {
  id: string;
  nombre: string;
  fecha_inicio: string;
  fecha_fin: string;
  lugar: string;
  meta_ocupacion: number;
}

export interface PromocionPublica {
  id: string;
  nombre: string;
  tipo: 'porcentaje' | 'monto';
  valor: string;
  detalle: string | null;
  desde: string | null;
  hasta: string | null;
}

export interface Retencion {
  stands: string[];
  token_sesion: string;
  vence_en: string;
  minutos: number;
  mensaje: string;
}

export interface RespuestaReserva {
  codigo: string;
  operacion_id: string;
  empresa_id: string;
  empresa_creada: boolean;
  stands: string[];
  estado_web: string;
  total_referencial: string;
  ejecutivo: { nombre?: string; whatsapp?: string; correo?: string };
  constancia: { documento_id: string; url: string; vence_en: string } | null;
  confirmacion_enviada: boolean;
  whatsapp_url: string;
  texto_whatsapp: string;
  texto_boton_abrir_whatsapp: string;
}

export interface RespuestaContacto {
  empresa_id: string;
  empresa_creada: boolean;
  origen: string;
  referencia: string;
  ejecutivo: { nombre: string; whatsapp: string };
  whatsapp_url: string;
  texto_whatsapp: string;
  texto_boton_abrir_whatsapp: string;
}

export interface RespuestaChat {
  respuesta: string;
  coincide: boolean;
  derivar?: boolean;
  chat_id?: string;
}

export interface PreguntaPublica {
  id: string;
  pregunta: string;
  respuesta: string;
}

export class ErrorPublico extends Error {
  codigo: string;
  constructor(codigo: string, mensaje: string) {
    super(mensaje);
    this.codigo = codigo;
  }
}

async function pedir<T>(ruta: string, opciones?: RequestInit): Promise<T> {
  const respuesta = await fetch(`${BASE}${ruta}`, {
    ...opciones,
    headers: { 'Content-Type': 'application/json', ...(opciones?.headers ?? {}) },
  });
  const texto = await respuesta.text();
  const datos = texto ? JSON.parse(texto) : null;
  if (!respuesta.ok) {
    throw new ErrorPublico(
      datos?.codigo ?? 'error',
      datos?.mensaje ?? 'No se pudo completar la solicitud.',
    );
  }
  return datos as T;
}

export const apiPublica = {
  base: BASE,
  stands: () => pedir<StandPublico[]>('/v1/public/stands'),
  paquetes: () => pedir<PaquetePublico[]>('/v1/public/paquetes'),
  evento: () => pedir<EventoPublico>('/v1/public/evento'),
  promociones: () => pedir<PromocionPublica[]>('/v1/public/promociones'),
  faq: () => pedir<PreguntaPublica[]>('/v1/public/faq'),

  retener: (stands: string[], tokenSesion: string) =>
    pedir<Retencion>('/v1/public/retenciones', {
      method: 'POST',
      body: JSON.stringify({ stands, token_sesion: tokenSesion }),
    }),
  liberarRetencion: (tokenSesion: string) =>
    pedir<{ liberadas: number }>(`/v1/public/retenciones/${tokenSesion}`, { method: 'DELETE' }),

  confirmarReserva: (cuerpo: {
    empresa: string;
    contacto_nombre: string;
    contacto_cargo?: string | null;
    correo?: string | null;
    rubro?: string | null;
    pais: string;
    whatsapp: string;
    telefono?: string | null;
    stands: { stand_id: string; paquete_id?: string | null }[];
    token_sesion?: string | null;
    turnstile_token?: string | null;
  }) =>
    pedir<RespuestaReserva>('/v1/public/reservas', {
      method: 'POST',
      headers: { 'Idempotency-Key': `reserva-${Date.now()}-${Math.random().toString(36).slice(2)}` },
      body: JSON.stringify(cuerpo),
    }),

  contacto: (cuerpo: {
    empresa: string;
    contacto_nombre?: string | null;
    correo?: string | null;
    rubro?: string | null;
    pais?: string | null;
    whatsapp: string;
    consulta?: string | null;
    origen: 'whatsapp_web' | 'chat';
    turnstile_token?: string | null;
  }) =>
    pedir<RespuestaContacto>('/v1/public/contactos', {
      method: 'POST',
      body: JSON.stringify({ pais: 'Bolivia', ...cuerpo }),
    }),

  chat: (mensaje: string, chatId?: string | null, turnstileToken?: string | null) =>
    pedir<RespuestaChat>('/v1/public/chat', {
      method: 'POST',
      body: JSON.stringify({
        mensaje,
        chat_id: chatId ?? null,
        turnstile_token: turnstileToken ?? null,
      }),
    }),
};

/** Token de sesión anónimo para la retención del formulario (RF-51). */
export function tokenDeSesion(): string {
  const guardado = sessionStorage.getItem('expoinco_token_sesion');
  if (guardado) return guardado;
  const nuevo = `web-${crypto.randomUUID()}`;
  sessionStorage.setItem('expoinco_token_sesion', nuevo);
  return nuevo;
}

export function dinero(valor: string | number): string {
  const numero = typeof valor === 'string' ? Number(valor) : valor;
  return `USD ${numero.toLocaleString('es-BO', { maximumFractionDigits: 2 })}`;
}
