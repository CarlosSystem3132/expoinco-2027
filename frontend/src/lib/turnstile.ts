// Verificación anti-bots Turnstile en los formularios públicos (RNF-08, docs/20 §8).
// La Site Key llega de PUBLIC_TURNSTILE_SITE_KEY. Vacía = desactivado (por defecto):
// los formularios funcionan sin captcha, igual que el backend con TURNSTILE_ACTIVO=false.

const SITE_KEY: string = import.meta.env.PUBLIC_TURNSTILE_SITE_KEY ?? '';

declare global {
  interface Window {
    turnstile?: {
      render: (contenedor: HTMLElement, opciones: Record<string, unknown>) => string;
      remove: (id: string) => void;
      reset: (id: string) => void;
    };
  }
}

export function turnstileActivo(): boolean {
  return SITE_KEY.trim().length > 0;
}

let cargando: Promise<void> | null = null;

/** Carga el script oficial de Turnstile una sola vez. */
export function cargarTurnstile(): Promise<void> {
  if (!turnstileActivo()) return Promise.resolve();
  if (window.turnstile) return Promise.resolve();
  if (cargando) return cargando;
  cargando = new Promise<void>((resolver, rechazar) => {
    const script = document.createElement('script');
    script.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
    script.async = true;
    script.onload = () => resolver();
    script.onerror = () => {
      cargando = null;
      rechazar(new Error('No se pudo cargar la verificación anti-bots.'));
    };
    document.head.appendChild(script);
  });
  return cargando;
}

/**
 * Renderiza el widget en el contenedor y entrega el token a `alResolver`.
 * Devuelve una función para limpiarlo. Los tokens de Turnstile son de un solo uso:
 * tras cada envío hay que volver a llamar (el componente lo hace con su `llave`).
 */
export function montarTurnstile(
  contenedor: HTMLElement,
  alResolver: (token: string) => void,
): () => void {
  if (!turnstileActivo() || !window.turnstile) return () => {};
  const id = window.turnstile.render(contenedor, {
    sitekey: SITE_KEY,
    language: 'es',
    size: 'flexible',
    callback: (token: string) => alResolver(token),
    'expired-callback': () => alResolver(''),
    'error-callback': () => alResolver(''),
  });
  return () => {
    try {
      window.turnstile?.remove(id);
    } catch {
      // el contenedor pudo desmontarse antes
    }
  };
}
