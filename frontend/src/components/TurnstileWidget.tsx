// Widget Turnstile reutilizable para los formularios públicos (RNF-08).
// Sin PUBLIC_TURNSTILE_SITE_KEY no renderiza nada y el formulario sigue normal.
import { useEffect, useRef } from 'react';
import { cargarTurnstile, montarTurnstile, turnstileActivo } from '../lib/turnstile';

interface Props {
  /** Se invoca con el token fresco (o '' si venció). */
  onToken: (token: string) => void;
  /** Cambia este valor para obtener un token nuevo (los tokens son de un solo uso). */
  llave?: number;
}

export default function TurnstileWidget({ onToken, llave = 0 }: Props) {
  const contenedor = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!turnstileActivo() || !contenedor.current) return;
    let limpiar: (() => void) | null = null;
    let cancelado = false;
    cargarTurnstile()
      .then(() => {
        if (!cancelado && contenedor.current) {
          limpiar = montarTurnstile(contenedor.current, onToken);
        }
      })
      .catch(() => onToken(''));
    return () => {
      cancelado = true;
      limpiar?.();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [llave]);

  if (!turnstileActivo()) return null;
  return <div ref={contenedor} className="w4-turnstile" style={{ margin: '10px 0' }} />;
}
