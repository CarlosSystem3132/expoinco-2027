// Acceso al panel: correo y contraseña (docs/03 §1, docs/06). Cambio obligatorio de
// contraseña en el primer inicio (docs/11 §11.6).
import { useState, type FormEvent } from 'react';
import { iniciarSesion } from '../../lib/panel/auth';
import { Aviso, Campo, mensajeDeError } from './ui';

export default function IslaLogin() {
  const [correo, setCorreo] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function entrar(evento: FormEvent) {
    evento.preventDefault();
    setError(null);
    setEnviando(true);
    try {
      const usuario = await iniciarSesion(correo.trim(), password);
      if (usuario.debe_cambiar_password) {
        window.location.href = '/panel/cambiar-password';
      } else if (usuario.rol !== 'admin') {
        setError('Este panel es solo para el Administrador. Los ejecutivos usan su app.');
      } else {
        window.location.href = '/panel/inventario';
      }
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
        <div className="submarca">
          Panel comercial · Expo Inmobiliaria y Construcción · EMC El Alto 2027
        </div>
        {error ? <Aviso tipo="error">{error}</Aviso> : null}
        <form onSubmit={entrar}>
          <Campo etiqueta="Correo">
            <input
              type="email"
              value={correo}
              onChange={(e) => setCorreo(e.target.value)}
              autoComplete="username"
              required
              placeholder="admin@emc.com"
            />
          </Campo>
          <Campo etiqueta="Contraseña">
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              required
            />
          </Campo>
          <button className="boton" type="submit" disabled={enviando} style={{ width: '100%' }}>
            {enviando ? 'Entrando…' : 'Iniciar sesión'}
          </button>
        </form>
        <p className="tenue" style={{ marginTop: '1rem' }}>
          El acceso de los ejecutivos es desde su app. ¿Problemas? Escríbase con el administrador
          del sistema.
        </p>
      </div>
    </div>
  );
}
