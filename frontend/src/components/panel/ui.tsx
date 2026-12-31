// Componentes compartidos del panel: campos, botones, avisos y modal, en español (T13).
import type { ReactNode } from 'react';

export function Campo(props: {
  etiqueta: string;
  children: ReactNode;
  ayuda?: string;
}) {
  return (
    <div className="campo">
      <label>{props.etiqueta}</label>
      {props.children}
      {props.ayuda ? <span className="ayuda">{props.ayuda}</span> : null}
    </div>
  );
}

export function Aviso(props: { tipo: 'error' | 'exito' | 'info'; children: ReactNode }) {
  return <div className={`aviso ${props.tipo}`}>{props.children}</div>;
}

export function Insignia(props: {
  color: 'verde' | 'gris' | 'roja' | 'dorada';
  children: ReactNode;
}) {
  return <span className={`insignia ${props.color}`}>{props.children}</span>;
}

export function Cargando(props: { texto?: string }) {
  return <p className="cargando">{props.texto ?? 'Cargando…'}</p>;
}

export function Modal(props: { titulo: string; onCerrar: () => void; children: ReactNode }) {
  return (
    <div className="modal-fondo" onClick={props.onCerrar}>
      <div className="modal-caja" onClick={(e) => e.stopPropagation()}>
        <h2>{props.titulo}</h2>
        {props.children}
      </div>
    </div>
  );
}

/** Muestra el mensaje de un ErrorApi o de un error cualquiera. */
export function mensajeDeError(error: unknown): string {
  if (error instanceof Error) return error.message;
  return 'Ocurrió un error inesperado.';
}

/** Formato de dinero: decimal con dos decimales y moneda al final (T5). */
export function dinero(valor: string | number): string {
  const numero = typeof valor === 'string' ? Number(valor) : valor;
  if (Number.isNaN(numero)) return String(valor);
  return `${numero.toFixed(2)} USD`;
}

export function fechaHora(iso: string | null): string {
  if (!iso) return '—';
  try {
    return new Date(iso).toLocaleString('es-BO', {
      dateStyle: 'short',
      timeStyle: 'short',
      timeZone: 'America/La_Paz', // presentación en La Paz (T6)
    });
  } catch {
    return iso;
  }
}
