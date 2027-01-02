// Chat web de preguntas frecuentes, sin IA (RF-16, docs/05 §3). Responde desde las FAQ
// publicadas; sin coincidencia ofrece el formulario corto (origen chat) y el wa.me del
// ejecutivo asignado, con el mismo botón «Abrir WhatsApp» si el navegador lo bloquea.
import { useEffect, useRef, useState } from 'react';
import {
  apiPublica,
  ErrorPublico,
  type PreguntaPublica,
  type RespuestaContacto,
} from '../lib/api';
import '../styles/w4.css';
import TurnstileWidget from './TurnstileWidget';

interface Mensaje {
  autor: 'sitio' | 'visitante';
  texto: string;
}

export default function ChatWeb() {
  const [abierto, setAbierto] = useState(false);
  const [preguntas, setPreguntas] = useState<PreguntaPublica[]>([]);
  const [mensajes, setMensajes] = useState<Mensaje[]>([
    {
      autor: 'sitio',
      texto: '¡Hola! Soy el asistente de EXPOINCO 2027. Pregúntame por fechas, precios, stands o cómo reservar.',
    },
  ]);
  const [entrada, setEntrada] = useState('');
  const [chatId, setChatId] = useState<string | null>(null);
  const [ocupado, setOcupado] = useState(false);
  const [ofrecerFormulario, setOfrecerFormulario] = useState(false);
  const finRef = useRef<HTMLDivElement>(null);

  // Formulario corto del chat (origen chat).
  const [empresa, setEmpresa] = useState('');
  const [whatsapp, setWhatsapp] = useState('');
  const [enviando, setEnviando] = useState(false);
  const [respuestaContacto, setRespuestaContacto] = useState<RespuestaContacto | null>(null);
  const [turnstileToken, setTurnstileToken] = useState('');
  const [turnstileLlave, setTurnstileLlave] = useState(0);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!abierto || preguntas.length > 0) return;
    apiPublica.faq().then(setPreguntas).catch(() => setPreguntas([]));
  }, [abierto, preguntas.length]);

  useEffect(() => {
    finRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [mensajes, abierto]);

  async function preguntar(texto: string) {
    const limpio = texto.trim();
    if (!limpio || ocupado) return;
    setEntrada('');
    setMensajes((m) => [...m, { autor: 'visitante', texto: limpio }]);
    setOcupado(true);
    try {
      const respuesta = await apiPublica.chat(limpio, chatId, turnstileToken || null);
      setTurnstileLlave((k) => k + 1);
      if (respuesta.chat_id) setChatId(respuesta.chat_id);
      setMensajes((m) => [...m, { autor: 'sitio', texto: respuesta.respuesta }]);
      if (!respuesta.coincide) setOfrecerFormulario(true);
    } catch (e) {
      setMensajes((m) => [
        ...m,
        {
          autor: 'sitio',
          texto:
            e instanceof ErrorPublico
              ? e.message
              : 'No pude responder en este momento. Déjanos tus datos y un ejecutivo te contactará.',
        },
      ]);
      setOfrecerFormulario(true);
    } finally {
      setOcupado(false);
    }
  }

  async function enviarFormulario() {
    setEnviando(true);
    setError(null);
    try {
      const resultado = await apiPublica.contacto({
        empresa: empresa.trim(),
        whatsapp: whatsapp.trim(),
        consulta: mensajes.filter((m) => m.autor === 'visitante').slice(-1)[0]?.texto ?? null,
        origen: 'chat',
        turnstile_token: turnstileToken || null,
      });
      setTurnstileLlave((k) => k + 1);
      setRespuestaContacto(resultado);
      setMensajes((m) => [
        ...m,
        {
          autor: 'sitio',
          texto: `Gracias. Te atenderá ${resultado.ejecutivo.nombre || 'un ejecutivo'} por WhatsApp (${resultado.referencia}).`,
        },
      ]);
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
        <div className="w4-chat-panel" role="dialog" aria-label="Chat de preguntas frecuentes">
          <div className="w4-chat-cabecera">
            <span>Asistente EXPOINCO</span>
            <button type="button" className="btn-filter-stand" onClick={() => setAbierto(false)}>
              ✕
            </button>
          </div>
          <div className="w4-chat-mensajes">
            {mensajes.map((m, i) => (
              <div key={i} className={`w4-chat-burbuja ${m.autor}`}>
                {m.texto}
              </div>
            ))}
            <div ref={finRef} />
          </div>
          {preguntas.length > 0 ? (
            <div className="w4-chat-faq">
              {preguntas.slice(0, 4).map((p) => (
                <button key={p.id} type="button" onClick={() => preguntar(p.pregunta)}>
                  {p.pregunta}
                </button>
              ))}
            </div>
          ) : null}

          {ofrecerFormulario ? (
            <div className="w4-chat-form">
              {respuestaContacto ? (
                <a
                  className="btn btn-primary"
                  style={{ width: '100%', justifyContent: 'center' }}
                  href={respuestaContacto.whatsapp_url}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  {respuestaContacto.texto_boton_abrir_whatsapp || 'Abrir WhatsApp'}
                </a>
              ) : (
                <>
                  <p style={{ margin: '0 0 6px' }}>
                    Déjanos tus datos y un ejecutivo te contactará por WhatsApp:
                  </p>
                  {error ? <div className="w4-aviso error">{error}</div> : null}
                  <div className="w4-rejilla-2">
                    <div className="w4-campo">
                      <label htmlFor="chat-empresa">Empresa*</label>
                      <input id="chat-empresa" value={empresa} onChange={(e) => setEmpresa(e.target.value)} maxLength={200} />
                    </div>
                    <div className="w4-campo">
                      <label htmlFor="chat-whatsapp">WhatsApp*</label>
                      <input id="chat-whatsapp" value={whatsapp} onChange={(e) => setWhatsapp(e.target.value)} placeholder="+59170000000" maxLength={30} />
                    </div>
                  </div>
                  <TurnstileWidget onToken={setTurnstileToken} llave={turnstileLlave} />
                  <button
                    type="button"
                    className="btn btn-primary"
                    style={{ width: '100%', justifyContent: 'center' }}
                    disabled={!empresa.trim() || whatsapp.trim().length < 6 || enviando}
                    onClick={enviarFormulario}
                  >
                    {enviando ? 'Enviando…' : 'Enviar y abrir WhatsApp'}
                  </button>
                </>
              )}
            </div>
          ) : null}

          <div className="w4-chat-entrada">
            <input
              value={entrada}
              onChange={(e) => setEntrada(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') preguntar(entrada);
              }}
              placeholder="Escribe tu pregunta…"
              maxLength={2000}
              aria-label="Tu pregunta"
            />
            <button type="button" className="btn btn-primary" disabled={ocupado} onClick={() => preguntar(entrada)}>
              ➤
            </button>
          </div>
        </div>
      ) : null}

      <button type="button" className="w4-chat-boton" onClick={() => setAbierto((v) => !v)}>
        💬 Chat
      </button>
    </>
  );
}
