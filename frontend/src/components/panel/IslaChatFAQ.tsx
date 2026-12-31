// Chat y FAQ (docs/03 §1, RF-09 y RF-16): preguntas frecuentes con prueba y activación,
// configuración del chat del sitio e historial de conversaciones web.
import { useCallback, useEffect, useState } from 'react';
import { api } from '../../lib/panel/api';
import PanelShell from './PanelShell';
import { Aviso, Campo, Cargando, Insignia, Modal, fechaHora, mensajeDeError } from './ui';

interface Pregunta {
  id: string;
  pregunta: string;
  respuesta: string;
  palabras_clave: string | null;
  activa: boolean;
}

interface ConfigChat {
  mensaje_sin_coincidencia: string;
  caracteres_por_mensaje: number;
  mensajes_por_ip: number;
  ventana_minutos: number;
}

interface ChatHistorial {
  id: string;
  fecha: string;
  intencion: string | null;
  derivada: boolean;
  mensajes: { autor: string; texto: string; fecha: string }[];
}

export default function IslaChatFAQ() {
  const [pestana, setPestana] = useState<'preguntas' | 'configuracion' | 'historial'>('preguntas');
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);

  return (
    <PanelShell activo="/panel/chat-faq">
      <div className="encabezado-pagina">
        <h1>Chat y FAQ</h1>
      </div>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      {exito ? <Aviso tipo="exito">{exito}</Aviso> : null}
      <div className="pestañas">
        <button
          className={pestana === 'preguntas' ? 'activa' : ''}
          onClick={() => setPestana('preguntas')}
        >
          Preguntas
        </button>
        <button
          className={pestana === 'configuracion' ? 'activa' : ''}
          onClick={() => setPestana('configuracion')}
        >
          Configuración
        </button>
        <button
          className={pestana === 'historial' ? 'activa' : ''}
          onClick={() => setPestana('historial')}
        >
          Historial
        </button>
      </div>
      {pestana === 'preguntas' ? <PestanaPreguntas onError={setError} onExito={setExito} /> : null}
      {pestana === 'configuracion' ? <PestanaConfiguracion onError={setError} onExito={setExito} /> : null}
      {pestana === 'historial' ? <PestanaHistorial onError={setError} /> : null}
    </PanelShell>
  );
}

interface Acciones {
  onError: (mensaje: string) => void;
  onExito: (mensaje: string) => void;
}

function PestanaPreguntas(props: Acciones) {
  const [preguntas, setPreguntas] = useState<Pregunta[] | null>(null);
  const [editando, setEditando] = useState<Pregunta | 'nueva' | null>(null);
  const [prueba, setPrueba] = useState('');
  const [resultadoPrueba, setResultadoPrueba] = useState<string | null>(null);

  const cargar = useCallback(async () => {
    try {
      setPreguntas(await api.get<Pregunta[]>('/v1/admin/faq'));
    } catch (e) {
      props.onError(mensajeDeError(e));
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function activar(pregunta: Pregunta) {
    try {
      await api.post(`/v1/admin/faq/${pregunta.id}/activacion?activa=${!pregunta.activa}`, {});
      props.onExito(`Pregunta ${pregunta.activa ? 'desactivada' : 'activada'}.`);
      cargar();
    } catch (e) {
      props.onError(mensajeDeError(e));
    }
  }

  async function probar() {
    try {
      const resultado = await api.post<{ respuesta?: string; coincidencia?: boolean; mensaje?: string }>(
        '/v1/admin/faq/probar',
        { pregunta: prueba },
      );
      setResultadoPrueba(
        resultado.respuesta ?? resultado.mensaje ?? 'Sin coincidencia: respondería el mensaje por defecto.',
      );
    } catch (e) {
      props.onError(mensajeDeError(e));
    }
  }

  return (
    <div className="tarjeta">
      <Aviso tipo="info">
        El chat del sitio responde con estas preguntas, sin IA (RF-16). Solo las activas se
        muestran al público.
      </Aviso>
      <div className="fila-acciones" style={{ marginBottom: '1rem' }}>
        <button className="boton" onClick={() => setEditando('nueva')}>
          Nueva pregunta
        </button>
        <input
          placeholder="Probar una pregunta como si fuera un visitante"
          value={prueba}
          onChange={(e) => setPrueba(e.target.value)}
          style={{ minWidth: '18rem' }}
        />
        <button className="boton secundario" onClick={probar} disabled={prueba.trim().length < 2}>
          Probar
        </button>
      </div>
      {resultadoPrueba ? <Aviso tipo="info">Respuesta del chat: {resultadoPrueba}</Aviso> : null}
      {preguntas === null ? (
        <Cargando />
      ) : preguntas.length === 0 ? (
        <p className="tenue">Todavía no hay preguntas frecuentes.</p>
      ) : (
        <div className="tabla-envoltura">
          <table className="tabla">
            <thead>
              <tr>
                <th>Pregunta</th>
                <th>Respuesta</th>
                <th>Palabras clave</th>
                <th>Estado</th>
                <th>Acciones</th>
              </tr>
            </thead>
            <tbody>
              {preguntas.map((pregunta) => (
                <tr key={pregunta.id}>
                  <td>
                    <strong>{pregunta.pregunta}</strong>
                  </td>
                  <td>{pregunta.respuesta}</td>
                  <td className="tenue">{pregunta.palabras_clave ?? '—'}</td>
                  <td>
                    <Insignia color={pregunta.activa ? 'verde' : 'gris'}>
                      {pregunta.activa ? 'Activa' : 'Inactiva'}
                    </Insignia>
                  </td>
                  <td>
                    <div className="fila-acciones">
                      <button className="boton secundario pequeno" onClick={() => setEditando(pregunta)}>
                        Editar
                      </button>
                      <button className="boton secundario pequeno" onClick={() => activar(pregunta)}>
                        {pregunta.activa ? 'Desactivar' : 'Activar'}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {editando ? (
        <ModalPregunta
          pregunta={editando === 'nueva' ? null : editando}
          onCerrar={() => setEditando(null)}
          onListado={(mensaje) => {
            setEditando(null);
            props.onExito(mensaje);
            cargar();
          }}
        />
      ) : null}
    </div>
  );
}

function ModalPregunta(props: {
  pregunta: Pregunta | null;
  onCerrar: () => void;
  onListado: (mensaje: string) => void;
}) {
  const editando = props.pregunta !== null;
  const [pregunta, setPregunta] = useState(props.pregunta?.pregunta ?? '');
  const [respuesta, setRespuesta] = useState(props.pregunta?.respuesta ?? '');
  const [palabrasClave, setPalabrasClave] = useState(props.pregunta?.palabras_clave ?? '');
  const [activa, setActiva] = useState(props.pregunta?.activa ?? true);
  const [error, setError] = useState<string | null>(null);

  async function guardar() {
    setError(null);
    try {
      if (editando && props.pregunta) {
        await api.patch(`/v1/admin/faq/${props.pregunta.id}`, {
          pregunta,
          respuesta,
          palabras_clave: palabrasClave || null,
          activa,
        });
        props.onListado('Pregunta actualizada.');
      } else {
        await api.post('/v1/admin/faq', {
          pregunta,
          respuesta,
          palabras_clave: palabrasClave || null,
          activa,
        });
        props.onListado('Pregunta creada.');
      }
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  return (
    <Modal titulo={editando ? 'Editar pregunta' : 'Nueva pregunta'} onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      <Campo etiqueta="Pregunta*">
        <input value={pregunta} onChange={(e) => setPregunta(e.target.value)} maxLength={300} />
      </Campo>
      <Campo etiqueta="Respuesta*">
        <textarea rows={3} value={respuesta} onChange={(e) => setRespuesta(e.target.value)} maxLength={1200} />
      </Campo>
      <Campo etiqueta="Palabras clave" ayuda="Separadas por coma; mejoran la coincidencia del chat.">
        <input value={palabrasClave} onChange={(e) => setPalabrasClave(e.target.value)} maxLength={300} />
      </Campo>
      <label style={{ display: 'flex', gap: '0.4rem', alignItems: 'center', marginBottom: '1rem' }}>
        <input type="checkbox" checked={activa} onChange={(e) => setActiva(e.target.checked)} />
        Activa (visible en el chat del sitio)
      </label>
      <div className="modal-acciones">
        <button className="boton secundario" onClick={props.onCerrar}>
          Cancelar
        </button>
        <button className="boton" onClick={guardar} disabled={!pregunta.trim() || !respuesta.trim()}>
          Guardar
        </button>
      </div>
    </Modal>
  );
}

function PestanaConfiguracion(props: Acciones) {
  const [config, setConfig] = useState<ConfigChat | null>(null);
  const [campos, setCampos] = useState<Record<string, string>>({});

  const cargar = useCallback(async () => {
    try {
      setConfig(await api.get<ConfigChat>('/v1/admin/chat/config'));
    } catch (e) {
      props.onError(mensajeDeError(e));
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function guardar() {
    try {
      await api.put('/v1/admin/chat/config', {
        mensaje_sin_coincidencia: campos.mensaje_sin_coincidencia ?? config?.mensaje_sin_coincidencia,
        caracteres_por_mensaje: Number(campos.caracteres_por_mensaje ?? config?.caracteres_por_mensaje),
        mensajes_por_ip: Number(campos.mensajes_por_ip ?? config?.mensajes_por_ip),
        ventana_minutos: Number(campos.ventana_minutos ?? config?.ventana_minutos),
      });
      props.onExito('Configuración del chat guardada; el sitio la usa de inmediato.');
      cargar();
    } catch (e) {
      props.onError(mensajeDeError(e));
    }
  }

  if (!config) return <Cargando />;
  const v = (campo: keyof ConfigChat) => campos[campo] ?? String(config[campo]);
  return (
    <div className="tarjeta">
      <h2>Configuración del chat del sitio</h2>
      <Campo etiqueta="Mensaje sin coincidencia">
        <textarea
          rows={2}
          value={v('mensaje_sin_coincidencia')}
          onChange={(e) => setCampos((p) => ({ ...p, mensaje_sin_coincidencia: e.target.value }))}
          maxLength={500}
        />
      </Campo>
      <div className="rejilla-2">
        <Campo etiqueta="Caracteres por mensaje">
          <input
            type="number"
            min={50}
            max={2000}
            value={v('caracteres_por_mensaje')}
            onChange={(e) => setCampos((p) => ({ ...p, caracteres_por_mensaje: e.target.value }))}
          />
        </Campo>
        <Campo etiqueta="Mensajes por IP">
          <input
            type="number"
            min={1}
            max={200}
            value={v('mensajes_por_ip')}
            onChange={(e) => setCampos((p) => ({ ...p, mensajes_por_ip: e.target.value }))}
          />
        </Campo>
        <Campo etiqueta="Ventana (minutos)">
          <input
            type="number"
            min={1}
            max={120}
            value={v('ventana_minutos')}
            onChange={(e) => setCampos((p) => ({ ...p, ventana_minutos: e.target.value }))}
          />
        </Campo>
      </div>
      <div className="fila-acciones">
        <button className="boton" onClick={guardar}>
          Guardar configuración
        </button>
      </div>
    </div>
  );
}

function PestanaHistorial(props: { onError: (mensaje: string) => void }) {
  const [chats, setChats] = useState<ChatHistorial[] | null>(null);
  const [abierto, setAbierto] = useState<ChatHistorial | null>(null);

  useEffect(() => {
    api
      .get<ChatHistorial[]>('/v1/admin/chats?limite=100')
      .then(setChats)
      .catch((e) => props.onError(mensajeDeError(e)));
  }, []);

  return (
    <div className="tarjeta">
      <Aviso tipo="info">Historial del chat del sitio: fecha, intención, derivación y texto (RF-09).</Aviso>
      {chats === null ? (
        <Cargando />
      ) : chats.length === 0 ? (
        <p className="tenue">Sin conversaciones todavía.</p>
      ) : (
        <div className="tabla-envoltura">
          <table className="tabla">
            <thead>
              <tr>
                <th>Fecha</th>
                <th>Intención</th>
                <th>Derivada</th>
                <th>Mensajes</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {chats.map((chat) => (
                <tr key={chat.id}>
                  <td>{fechaHora(chat.fecha)}</td>
                  <td>{chat.intencion ?? '—'}</td>
                  <td>
                    <Insignia color={chat.derivada ? 'dorada' : 'gris'}>
                      {chat.derivada ? 'Derivada' : 'No'}
                    </Insignia>
                  </td>
                  <td>{chat.mensajes.length}</td>
                  <td>
                    <button className="boton secundario pequeno" onClick={() => setAbierto(chat)}>
                      Ver
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {abierto ? (
        <Modal titulo="Conversación del chat" onCerrar={() => setAbierto(null)}>
          {abierto.mensajes.map((m, i) => (
            <p key={i}>
              <strong>{m.autor === 'visitante' ? 'Visitante' : 'Chat'}:</strong> {m.texto}
            </p>
          ))}
          <div className="modal-acciones">
            <button className="boton secundario" onClick={() => setAbierto(null)}>
              Cerrar
            </button>
          </div>
        </Modal>
      ) : null}
    </div>
  );
}
