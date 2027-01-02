// Botón flotante de WhatsApp con formulario y asignación equitativa (RF-15, docs/05 §2).
// Sin números fijos ni API de WhatsApp: la API devuelve el enlace wa.me del ejecutivo
// asignado; si el navegador bloquea la apertura, queda el botón «Abrir WhatsApp».
import { useState } from 'react';
import { apiPublica, ErrorPublico, type RespuestaContacto } from '../lib/api';
import '../styles/w4.css';
import TurnstileWidget from './TurnstileWidget';

export default function WhatsappFlotante() {
  const [abierto, setAbierto] = useState(false);
  const [empresa, setEmpresa] = useState('');
  const [contacto, setContacto] = useState('');
  const [correo, setCorreo] = useState('');
  const [rubro, setRubro] = useState('');
  const [pais, setPais] = useState('Bolivia');
  const [whatsapp, setWhatsapp] = useState('');
  const [consulta, setConsulta] = useState('');
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [respuesta, setRespuesta] = useState<RespuestaContacto | null>(null);
  const [turnstileToken, setTurnstileToken] = useState('');

  const valido = empresa.trim() && whatsapp.trim().length >= 6;

  async function enviar() {
    setEnviando(true);
    setError(null);
    try {
      const resultado = await apiPublica.contacto({
        empresa: empresa.trim(),
        contacto_nombre: contacto.trim() || null,
        correo: correo.trim() || null,
        rubro: rubro.trim() || null,
        pais: pais.trim() || 'Bolivia',
        whatsapp: whatsapp.trim(),
        consulta: consulta.trim() || null,
        origen: 'whatsapp_web',
        turnstile_token: turnstileToken || null,
      });
      setRespuesta(resultado);
      // La empresa abre WhatsApp en el navegador y queda redirigida a su ejecutivo.
      window.open(resultado.whatsapp_url, '_blank', 'noopener');
    } catch (e) {
      setError(e instanceof ErrorPublico ? e.message : 'No se pudo enviar. Intenta de nuevo.');
    } finally {
      setEnviando(false);
    }
  }

  return (
    <>
      {abierto ? (
        <div className="w4-wa-form" role="dialog" aria-label="Consultar por WhatsApp">
          {respuesta ? (
            <>
              <h4>¡Listo, {respuesta.referencia}!</h4>
              <p style={{ fontSize: '0.86rem' }}>
                Te atendará <strong>{respuesta.ejecutivo.nombre || 'nuestro ejecutivo'}</strong> por
                WhatsApp. Si el navegador no abrió WhatsApp, usa el botón:
              </p>
              <a
                className="btn btn-primary"
                style={{ width: '100%', justifyContent: 'center', marginTop: '8px' }}
                href={respuesta.whatsapp_url}
                target="_blank"
                rel="noopener noreferrer"
              >
                {respuesta.texto_boton_abrir_whatsapp || 'Abrir WhatsApp'}
              </a>
              <button
                type="button"
                className="btn-filter-stand"
                style={{ marginTop: '8px', width: '100%' }}
                onClick={() => {
                  setRespuesta(null);
                  setAbierto(false);
                }}
              >
                Cerrar
              </button>
            </>
          ) : (
            <>
              <h4>¿Consultas? Escríbenos</h4>
              <p style={{ fontSize: '0.82rem', opacity: 0.85, marginTop: 0 }}>
                Déjanos tus datos y te conectamos por WhatsApp con un ejecutivo.
              </p>
              {error ? <div className="w4-aviso error">{error}</div> : null}
              <div className="w4-campo">
                <label htmlFor="wa-empresa">Empresa*</label>
                <input id="wa-empresa" value={empresa} onChange={(e) => setEmpresa(e.target.value)} maxLength={200} />
              </div>
              <div className="w4-campo">
                <label htmlFor="wa-contacto">Contacto</label>
                <input id="wa-contacto" value={contacto} onChange={(e) => setContacto(e.target.value)} maxLength={160} />
              </div>
              <div className="w4-rejilla-2">
                <div className="w4-campo">
                  <label htmlFor="wa-correo">Correo</label>
                  <input id="wa-correo" type="email" value={correo} onChange={(e) => setCorreo(e.target.value)} maxLength={180} />
                </div>
                <div className="w4-campo">
                  <label htmlFor="wa-rubro">Rubro</label>
                  <input id="wa-rubro" value={rubro} onChange={(e) => setRubro(e.target.value)} maxLength={120} />
                </div>
              </div>
              <div className="w4-campo">
                <label htmlFor="wa-numero">Tu WhatsApp* (con código de país)</label>
                <input id="wa-numero" value={whatsapp} onChange={(e) => setWhatsapp(e.target.value)} placeholder="+59170000000" maxLength={30} />
              </div>
              <div className="w4-campo">
                <label htmlFor="wa-consulta">Consulta</label>
                <textarea id="wa-consulta" rows={2} value={consulta} onChange={(e) => setConsulta(e.target.value)} maxLength={1000} />
              </div>
              <TurnstileWidget onToken={setTurnstileToken} />
              <div className="w4-modal-acciones">
                <button type="button" className="btn-filter-stand" onClick={() => setAbierto(false)}>
                  Cancelar
                </button>
                <button type="button" className="btn btn-primary" disabled={!valido || enviando} onClick={enviar}>
                  {enviando ? 'Conectando…' : 'Ir a WhatsApp'}
                </button>
              </div>
            </>
          )}
        </div>
      ) : null}

      <div className="whatsapp-float-container">
        <button
          type="button"
          className="whatsapp-float"
          aria-label="Contactar por WhatsApp"
          onClick={() => {
            setRespuesta(null);
            setAbierto((v) => !v);
          }}
        >
          <div className="whatsapp-float-pulse"></div>
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M12.04 2c-5.46 0-9.91 4.45-9.91 9.91 0 1.75.46 3.45 1.32 4.95L2.05 22l5.25-1.38c1.45.79 3.08 1.21 4.74 1.21 5.46 0 9.91-4.45 9.91-9.91 0-2.65-1.03-5.14-2.9-7.01A9.816 9.816 0 0 0 12.04 2zM17.5 14.33c-.24.68-1.2 1.26-1.68 1.34-.46.07-.99.1-3.08-.75-2.45-1-4.04-3.5-4.16-3.66-.12-.17-1-1.34-1-2.55s.63-1.81.86-2.05c.23-.24.5-.3.67-.3.17 0 .34.01.49.01.16 0 .37-.06.57.43.21.5.71 1.73.77 1.86.06.12.1.27.02.43-.08.17-.12.27-.24.41-.12.14-.26.31-.37.42-.12.12-.25.25-.11.49.14.24.63 1.04 1.35 1.68.93.83 1.71 1.09 1.95 1.21.24.12.38.1.52-.06.14-.17.6-1.01.76-1.35.16-.35.32-.29.54-.21.22.08 1.4.66 1.64.78.24.12.4.18.46.28.06.1.06.6-.18 1.28z"></path>
          </svg>
        </button>
        <div className="whatsapp-tooltip">
          <span className="whatsapp-tooltip-dot"></span>¿Consultas? Escríbenos
        </div>
      </div>
    </>
  );
}
