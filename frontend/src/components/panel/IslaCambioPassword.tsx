// Cambio obligatorio de contraseña en el primer inicio (docs/11 §11.6). La API revoca
// todas las sesiones al cambiarla: después se inicia sesión de nuevo.
import { useState, type FormEvent } from 'react';
import { cambiarPassword } from '../../lib/panel/auth';
import { Aviso, Campo, mensajeDeError } from './ui';

export default function IslaCambioPassword() {
  const [actual, setActual] = useState('');
  const [nueva, setNueva] = useState('');
  const [confirmacion, setConfirmacion] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [listo, setListo] = useState(false);
  const [enviando, setEnviando] = useState(false);

  async function guardar(evento: FormEvent) {
    evento.preventDefault();
    setError(null);
    if (nueva.length < 10) {
      setError('La contraseña nueva debe tener al menos 10 caracteres.');
      return;
    }
    if (nueva !== confirmacion) {
      setError('La confirmación no coincide con la contraseña nueva.');
      return;
    }
    setEnviando(true);
    try {
      await cambiarPassword(actual, nueva);
      setListo(true);
      setTimeout(() => {
        window.location.href = '/panel/login';
      }, 2500);
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="acceso-fondo">
      <div className="acceso-tarjeta">
        <div className="marca">
          EXPO<span>INCO</span>
        </div>
        <div className="submarca">Cambio de contraseña obligatorio</div>
        {listo ? (
          <Aviso tipo="exito">
            Contraseña actualizada. Por seguridad se cerraron todas las sesiones; lo llevo al
            inicio de sesión…
          </Aviso>
        ) : (
          <>
            <Aviso tipo="info">
              Es su primer inicio de sesión con una contraseña temporal. Defina una propia para
              continuar.
            </Aviso>
            {error ? <Aviso tipo="error">{error}</Aviso> : null}
            <form onSubmit={guardar}>
              <Campo etiqueta="Contraseña actual (la temporal)">
                <input
                  type="password"
                  value={actual}
                  onChange={(e) => setActual(e.target.value)}
                  autoComplete="current-password"
                  required
                />
              </Campo>
              <Campo etiqueta="Contraseña nueva" ayuda="Mínimo 10 caracteres.">
                <input
                  type="password"
                  value={nueva}
                  onChange={(e) => setNueva(e.target.value)}
                  autoComplete="new-password"
                  minLength={10}
                  required
                />
              </Campo>
              <Campo etiqueta="Confirmar contraseña nueva">
                <input
                  type="password"
                  value={confirmacion}
                  onChange={(e) => setConfirmacion(e.target.value)}
                  autoComplete="new-password"
                  minLength={10}
                  required
                />
              </Campo>
              <button className="boton" type="submit" disabled={enviando} style={{ width: '100%' }}>
                {enviando ? 'Guardando…' : 'Cambiar contraseña'}
              </button>
            </form>
          </>
        )}
      </div>
    </div>
  );
}
