// Agentes IA (docs/03 §1 «Agentes IA», RF-38 a RF-41, RF-10): bandeja de propuestas con
// aprobar, editar y descartar (nada se aplica sin aprobación), ajustes del agente,
// proveedores con claves que solo se escriben, y gobierno: conocimiento oficial, límites y
// consulta auditada de conversaciones comerciales.
import { useCallback, useEffect, useState } from 'react';
import { api } from '../../lib/panel/api';
import PanelShell from './PanelShell';
import { Aviso, Campo, Cargando, Insignia, Modal, fechaHora, mensajeDeError } from './ui';

interface Propuesta {
  id: string;
  area: string;
  motivo: string;
  datos_usados: string | null;
  contenido: Record<string, unknown>;
  // La API crea las propuestas en estado «propuesta»; al resolverlas pasan a aprobada,
  // editada o descartada (admin_agente_service.py).
  estado: 'propuesta' | 'aprobada' | 'editada' | 'descartada' | string;
  resultado: string | null;
  creado_en: string;
}

interface AjustesAgente {
  nivel: 'sugerir' | 'preparar' | 'automatico';
  hora_analisis: string;
  cupo_diario: number;
}

interface EstadoIA {
  proveedores: { proveedor: string; modelo: string | null; prioridad: number; clave_definida: boolean }[];
  tope_diario: number;
  hora_analisis: string;
  nivel: string;
  llamadas_hoy: number;
}

interface ProveedoresPermitidos {
  permitidos?: string[];
  tiempo_max_respuesta_s?: number;
  tope_llamadas_diarias_ejecutivo?: number;
  tope_llamadas_diarias_admin?: number;
}

interface Conocimiento {
  id: string;
  titulo: string;
  texto: string;
  obligatorio: boolean;
  activa: boolean;
}

interface Conversacion {
  id: string;
  empresa_id: string | null;
  ejecutivo_id: string | null;
  direccion: string;
  texto: string;
  fecha: string;
  respondido_por: string;
}

const NOMBRE_AREA: Record<string, string> = {
  resumen_diario: 'Resumen diario',
  cartera: 'Cartera',
  cobros: 'Cobros',
  inventario: 'Inventario',
  chat_web: 'Chat web',
  envios: 'Envíos',
  ejecutivos: 'Ejecutivos',
};

const NOMBRE_NIVEL: Record<string, string> = {
  sugerir: 'Sugerir (solo muestra)',
  preparar: 'Preparar (defecto)',
  automatico: 'Automático (solo alertas, tareas y resumen)',
};

export default function IslaAgentesIA() {
  const [pestana, setPestana] = useState<'bandeja' | 'ajustes' | 'proveedores' | 'gobierno'>(
    'bandeja',
  );
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);

  return (
    <PanelShell activo="/panel/agentes-ia">
      <div className="encabezado-pagina">
        <h1>Agentes IA</h1>
      </div>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      {exito ? <Aviso tipo="exito">{exito}</Aviso> : null}
      <div className="pestañas">
        <button className={pestana === 'bandeja' ? 'activa' : ''} onClick={() => setPestana('bandeja')}>
          Bandeja
        </button>
        <button className={pestana === 'ajustes' ? 'activa' : ''} onClick={() => setPestana('ajustes')}>
          Ajustes del agente
        </button>
        <button
          className={pestana === 'proveedores' ? 'activa' : ''}
          onClick={() => setPestana('proveedores')}
        >
          Proveedores del Admin
        </button>
        <button
          className={pestana === 'gobierno' ? 'activa' : ''}
          onClick={() => setPestana('gobierno')}
        >
          Gobierno
        </button>
      </div>
      {pestana === 'bandeja' ? <PestanaBandeja onError={setError} onExito={setExito} /> : null}
      {pestana === 'ajustes' ? <PestanaAjustes onError={setError} onExito={setExito} /> : null}
      {pestana === 'proveedores' ? <PestanaProveedores onError={setError} onExito={setExito} /> : null}
      {pestana === 'gobierno' ? <PestanaGobierno onError={setError} onExito={setExito} /> : null}
    </PanelShell>
  );
}

interface Acciones {
  onError: (mensaje: string) => void;
  onExito: (mensaje: string) => void;
}

function PestanaBandeja(props: Acciones) {
  const [propuestas, setPropuestas] = useState<Propuesta[] | null>(null);
  const [filtroEstado, setFiltroEstado] = useState('propuesta');
  const [analizando, setAnalizando] = useState(false);
  const [editando, setEditando] = useState<Propuesta | null>(null);

  const cargar = useCallback(async () => {
    try {
      const parametros = filtroEstado ? `?estado=${filtroEstado}` : '';
      setPropuestas(await api.get<Propuesta[]>(`/v1/admin/agente/bandeja${parametros}`));
    } catch (e) {
      props.onError(mensajeDeError(e));
    }
  }, [filtroEstado]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function analizar() {
    setAnalizando(true);
    try {
      const resultado = await api.post<{ propuestas_generadas: number }>('/v1/admin/agente/analizar', {});
      props.onExito(
        resultado.propuestas_generadas === 0
          ? 'Análisis hecho: no hay propuestas nuevas (la idempotencia evita duplicados).'
          : `Análisis hecho: ${resultado.propuestas_generadas} propuestas nuevas en la bandeja.`,
      );
      cargar();
    } catch (e) {
      props.onError(mensajeDeError(e));
    } finally {
      setAnalizando(false);
    }
  }

  async function resolver(propuesta: Propuesta, accion: 'aprobar' | 'descartar') {
    try {
      await api.post(`/v1/admin/agente/propuestas/${propuesta.id}/resolver`, { accion });
      props.onExito(
        accion === 'aprobar'
          ? 'Propuesta aprobada: la API ejecutó el efecto y quedó en la auditoría.'
          : 'Propuesta descartada; no se aplicó nada.',
      );
      cargar();
    } catch (e) {
      props.onError(mensajeDeError(e));
    }
  }

  return (
    <div className="tarjeta">
      <Aviso tipo="info">
        El agente propone; usted decide. Nada se aplica sin su aprobación y todo queda en la
        auditoría (RF-39, docs/08).
      </Aviso>
      <div className="fila-acciones" style={{ marginBottom: '1rem' }}>
        <button className="boton" onClick={analizar} disabled={analizando}>
          {analizando ? 'Analizando…' : 'Analizar ahora'}
        </button>
        <select value={filtroEstado} onChange={(e) => setFiltroEstado(e.target.value)}>
          <option value="propuesta">Pendientes</option>
          <option value="aprobada">Aprobadas</option>
          <option value="descartada">Descartadas</option>
          <option value="">Todas</option>
        </select>
      </div>
      {propuestas === null ? (
        <Cargando />
      ) : propuestas.length === 0 ? (
        <p className="tenue">No hay propuestas en esta vista.</p>
      ) : (
        <div className="tabla-envoltura">
          <table className="tabla">
            <thead>
              <tr>
                <th>Área</th>
                <th>Motivo</th>
                <th>Datos usados</th>
                <th>Estado</th>
                <th>Fecha</th>
                <th>Acciones</th>
              </tr>
            </thead>
            <tbody>
              {propuestas.map((propuesta) => (
                <tr key={propuesta.id}>
                  <td>
                    <strong>{NOMBRE_AREA[propuesta.area] ?? propuesta.area}</strong>
                  </td>
                  <td>
                    {propuesta.motivo}
                    {propuesta.resultado ? <div className="tenue">{propuesta.resultado}</div> : null}
                  </td>
                  <td className="tenue">{propuesta.datos_usados ?? '—'}</td>
                  <td>
                    <Insignia
                      color={
                        propuesta.estado === 'propuesta'
                          ? 'dorada'
                          : propuesta.estado === 'descartada'
                            ? 'gris'
                            : 'verde'
                      }
                    >
                      {propuesta.estado}
                    </Insignia>
                  </td>
                  <td>{fechaHora(propuesta.creado_en)}</td>
                  <td>
                    {propuesta.estado === 'propuesta' ? (
                      <div className="fila-acciones">
                        <button className="boton pequeno" onClick={() => resolver(propuesta, 'aprobar')}>
                          Aprobar
                        </button>
                        <button className="boton secundario pequeno" onClick={() => setEditando(propuesta)}>
                          Editar
                        </button>
                        <button
                          className="boton peligro pequeno"
                          onClick={() => resolver(propuesta, 'descartar')}
                        >
                          Descartar
                        </button>
                      </div>
                    ) : (
                      <span className="tenue">Resuelta</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {editando ? (
        <ModalEditarPropuesta
          propuesta={editando}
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

function ModalEditarPropuesta(props: {
  propuesta: Propuesta;
  onCerrar: () => void;
  onListado: (mensaje: string) => void;
}) {
  const [motivo, setMotivo] = useState(props.propuesta.motivo);
  const [contenido, setContenido] = useState(JSON.stringify(props.propuesta.contenido, null, 2));
  const [error, setError] = useState<string | null>(null);

  async function guardar() {
    setError(null);
    try {
      const edicion = JSON.parse(contenido) as Record<string, unknown>;
      await api.post(`/v1/admin/agente/propuestas/${props.propuesta.id}/resolver`, {
        accion: 'editar',
        edicion: { ...edicion, motivo },
      });
      props.onListado('Propuesta editada y aprobada con sus cambios, en la auditoría.');
    } catch (e) {
      setError(e instanceof SyntaxError ? 'El contenido debe ser JSON válido.' : mensajeDeError(e));
    }
  }

  return (
    <Modal titulo={`Editar propuesta · ${NOMBRE_AREA[props.propuesta.area] ?? props.propuesta.area}`} onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      <Campo etiqueta="Motivo">
        <input value={motivo} onChange={(e) => setMotivo(e.target.value)} />
      </Campo>
      <Campo etiqueta="Contenido (JSON)" ayuda="La edición reemplaza el contenido antes de aplicar.">
        <textarea rows={8} className="mono" value={contenido} onChange={(e) => setContenido(e.target.value)} />
      </Campo>
      <div className="modal-acciones">
        <button className="boton secundario" onClick={props.onCerrar}>
          Cancelar
        </button>
        <button className="boton" onClick={guardar}>
          Guardar y aprobar
        </button>
      </div>
    </Modal>
  );
}

function PestanaAjustes(props: Acciones) {
  const [ajustes, setAjustes] = useState<AjustesAgente | null>(null);
  const [nivel, setNivel] = useState('preparar');
  const [hora, setHora] = useState('07:00');
  const [cupo, setCupo] = useState('15');

  const cargar = useCallback(async () => {
    try {
      const datos = await api.get<AjustesAgente>('/v1/admin/agente/ajustes');
      setAjustes(datos);
      setNivel(datos.nivel);
      setHora(datos.hora_analisis);
      setCupo(String(datos.cupo_diario));
    } catch (e) {
      props.onError(mensajeDeError(e));
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function guardar() {
    try {
      await api.put('/v1/admin/agente/ajustes', {
        nivel,
        hora_analisis: hora,
        cupo_diario: Number(cupo),
      });
      props.onExito('Ajustes del agente guardados.');
      cargar();
    } catch (e) {
      props.onError(mensajeDeError(e));
    }
  }

  if (!ajustes) return <Cargando />;
  return (
    <div className="tarjeta">
      <h2>Ajustes del agente del Admin</h2>
      <Aviso tipo="info">
        Incluso en nivel automático, el agente solo aplica alertas, tareas y el resumen diario;
        nunca precios, estados de stands, pagos, cancelaciones ni bloqueos (docs/08).
      </Aviso>
      <div className="rejilla-2">
        <Campo etiqueta="Nivel de autonomía">
          <select value={nivel} onChange={(e) => setNivel(e.target.value)}>
            {Object.entries(NOMBRE_NIVEL).map(([clave, nombre]) => (
              <option key={clave} value={clave}>
                {nombre}
              </option>
            ))}
          </select>
        </Campo>
        <Campo etiqueta="Hora del análisis diario">
          <input type="time" value={hora} onChange={(e) => setHora(e.target.value)} />
        </Campo>
        <Campo etiqueta="Cupo diario de propuestas">
          <input type="number" min={1} max={200} value={cupo} onChange={(e) => setCupo(e.target.value)} />
        </Campo>
      </div>
      <div className="fila-acciones">
        <button className="boton" onClick={guardar}>
          Guardar ajustes
        </button>
      </div>
    </div>
  );
}

function PestanaProveedores(props: Acciones) {
  const [estado, setEstado] = useState<EstadoIA | null>(null);
  const [proveedor, setProveedor] = useState<'gemini' | 'groq' | 'openrouter'>('gemini');
  const [clave, setClave] = useState('');
  const [modelo, setModelo] = useState('');
  const [prioridad, setPrioridad] = useState('1');
  const [guardando, setGuardando] = useState(false);

  const cargar = useCallback(async () => {
    try {
      setEstado(await api.get<EstadoIA>('/v1/admin/ia/estado'));
    } catch (e) {
      props.onError(mensajeDeError(e));
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function guardarClave() {
    setGuardando(true);
    try {
      await api.post('/v1/admin/ia/claves', {
        proveedor,
        clave,
        modelo: modelo || null,
        prioridad: Number(prioridad),
      });
      setClave('');
      props.onExito('Clave guardada cifrada en el servidor; no se vuelve a mostrar (RNF-04).');
      cargar();
    } catch (e) {
      props.onError(mensajeDeError(e));
    } finally {
      setGuardando(false);
    }
  }

  if (!estado) return <Cargando />;
  return (
    <div className="tarjeta">
      <h2>Proveedores de IA del Admin</h2>
      <Aviso tipo="info">
        Las claves se guardan cifradas y NUNCA se devuelven al navegador (RNF-04). Sin claves o sin
        cupo, el agente sigue funcionando con reglas locales.
      </Aviso>
      <div className="rejilla" style={{ marginBottom: '1rem' }}>
        <div>
          <div className="tenue">Llamadas hoy</div>
          <strong>{estado.llamadas_hoy}</strong> de {estado.tope_diario}
        </div>
        <div>
          <div className="tenue">Nivel · Hora</div>
          <strong>
            {estado.nivel} · {estado.hora_analisis}
          </strong>
        </div>
      </div>
      {estado.proveedores.length === 0 ? (
        <p className="tenue">Ningún proveedor tiene clave todavía: el agente trabaja con reglas.</p>
      ) : (
        <div className="tabla-envoltura" style={{ marginBottom: '1rem' }}>
          <table className="tabla">
            <thead>
              <tr>
                <th>Proveedor</th>
                <th>Modelo</th>
                <th>Prioridad</th>
                <th>Clave</th>
              </tr>
            </thead>
            <tbody>
              {estado.proveedores.map((p) => (
                <tr key={p.proveedor}>
                  <td>{p.proveedor}</td>
                  <td>{p.modelo ?? '—'}</td>
                  <td>{p.prioridad}</td>
                  <td>
                    <Insignia color={p.clave_definida ? 'verde' : 'gris'}>
                      {p.clave_definida ? 'Definida' : 'Sin definir'}
                    </Insignia>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <h3>Registrar o reemplazar clave</h3>
      <div className="rejilla-2">
        <Campo etiqueta="Proveedor*">
          <select value={proveedor} onChange={(e) => setProveedor(e.target.value as typeof proveedor)}>
            <option value="gemini">Gemini</option>
            <option value="groq">Groq</option>
            <option value="openrouter">OpenRouter</option>
          </select>
        </Campo>
        <Campo etiqueta="Prioridad">
          <input type="number" min={1} max={10} value={prioridad} onChange={(e) => setPrioridad(e.target.value)} />
        </Campo>
        <Campo etiqueta="Clave*" ayuda="Solo se escribe; jamás se muestra de nuevo.">
          <input type="password" value={clave} onChange={(e) => setClave(e.target.value)} autoComplete="off" />
        </Campo>
        <Campo etiqueta="Modelo (opcional)">
          <input value={modelo} onChange={(e) => setModelo(e.target.value)} maxLength={120} />
        </Campo>
      </div>
      <div className="fila-acciones">
        <button className="boton" onClick={guardarClave} disabled={guardando || !clave.trim()}>
          {guardando ? 'Guardando…' : 'Guardar clave'}
        </button>
      </div>
    </div>
  );
}

function PestanaGobierno(props: Acciones) {
  const [conocimiento, setConocimiento] = useState<Conocimiento[] | null>(null);
  const [conversaciones, setConversaciones] = useState<Conversacion[] | null>(null);
  const [proveedores, setProveedores] = useState<ProveedoresPermitidos>({});
  const [nuevo, setNuevo] = useState<{ titulo: string; texto: string; obligatorio: boolean } | null>(null);

  const cargar = useCallback(async () => {
    try {
      const [listaConocimiento, listaConversaciones] = await Promise.all([
        api.get<Conocimiento[]>('/v1/admin/conocimiento'),
        api.get<Conversacion[]>('/v1/conversaciones?limite=50'),
      ]);
      setConocimiento(listaConocimiento);
      setConversaciones(listaConversaciones);
    } catch (e) {
      props.onError(mensajeDeError(e));
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function publicarConocimiento() {
    if (!nuevo) return;
    try {
      await api.post('/v1/admin/conocimiento', nuevo);
      setNuevo(null);
      props.onExito('Conocimiento oficial publicado; las apps lo consumen.');
      cargar();
    } catch (e) {
      props.onError(mensajeDeError(e));
    }
  }

  async function alternarConocimiento(entrada: Conocimiento) {
    try {
      await api.patch(`/v1/admin/conocimiento/${entrada.id}`, { activa: !entrada.activa });
      cargar();
    } catch (e) {
      props.onError(mensajeDeError(e));
    }
  }

  async function guardarProveedores() {
    try {
      await api.put('/v1/admin/ia/proveedores', proveedores);
      props.onExito('Proveedores permitidos y límites guardados; las apps lo consumen (RF-10).');
    } catch (e) {
      props.onError(mensajeDeError(e));
    }
  }

  return (
    <>
      <div className="tarjeta">
        <div className="encabezado-pagina">
          <h2>Conocimiento oficial y reglas obligatorias</h2>
          <button
            className="boton"
            onClick={() => setNuevo({ titulo: '', texto: '', obligatorio: false })}
          >
            Agregar
          </button>
        </div>
        <Aviso tipo="info">Lo que el agente y las apps dan por cierto (RF-10, docs/08).</Aviso>
        {conocimiento === null ? (
          <Cargando />
        ) : conocimiento.length === 0 ? (
          <p className="tenue">Sin conocimiento publicado.</p>
        ) : (
          <div className="tabla-envoltura">
            <table className="tabla">
              <thead>
                <tr>
                  <th>Título</th>
                  <th>Texto</th>
                  <th>Obligatorio</th>
                  <th>Estado</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {conocimiento.map((entrada) => (
                  <tr key={entrada.id}>
                    <td>
                      <strong>{entrada.titulo}</strong>
                    </td>
                    <td>{entrada.texto}</td>
                    <td>{entrada.obligatorio ? <Insignia color="dorada">Sí</Insignia> : 'No'}</td>
                    <td>
                      <Insignia color={entrada.activa ? 'verde' : 'gris'}>
                        {entrada.activa ? 'Activa' : 'Inactiva'}
                      </Insignia>
                    </td>
                    <td>
                      <button
                        className="boton secundario pequeno"
                        onClick={() => alternarConocimiento(entrada)}
                      >
                        {entrada.activa ? 'Desactivar' : 'Activar'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="tarjeta">
        <h2>Límites y proveedores permitidos</h2>
        <div className="rejilla-2">
          <Campo etiqueta="Proveedores permitidos" ayuda="gemini, groq, openrouter separados por coma.">
            <input
              value={(proveedores.permitidos ?? []).join(', ')}
              onChange={(e) =>
                setProveedores((p) => ({
                  ...p,
                  permitidos: e.target.value.split(',').map((s) => s.trim()).filter(Boolean),
                }))
              }
              placeholder="gemini, groq, openrouter"
            />
          </Campo>
          <Campo etiqueta="Tiempo máximo de respuesta (s)">
            <input
              type="number"
              min={5}
              max={120}
              value={proveedores.tiempo_max_respuesta_s ?? ''}
              onChange={(e) =>
                setProveedores((p) => ({ ...p, tiempo_max_respuesta_s: Number(e.target.value) || undefined }))
              }
            />
          </Campo>
          <Campo etiqueta="Tope diario por ejecutivo">
            <input
              type="number"
              min={1}
              max={500}
              value={proveedores.tope_llamadas_diarias_ejecutivo ?? ''}
              onChange={(e) =>
                setProveedores((p) => ({
                  ...p,
                  tope_llamadas_diarias_ejecutivo: Number(e.target.value) || undefined,
                }))
              }
            />
          </Campo>
          <Campo etiqueta="Tope diario del Admin">
            <input
              type="number"
              min={1}
              max={500}
              value={proveedores.tope_llamadas_diarias_admin ?? ''}
              onChange={(e) =>
                setProveedores((p) => ({
                  ...p,
                  tope_llamadas_diarias_admin: Number(e.target.value) || undefined,
                }))
              }
            />
          </Campo>
        </div>
        <div className="fila-acciones">
          <button className="boton" onClick={guardarProveedores}>
            Guardar límites
          </button>
        </div>
      </div>

      <div className="tarjeta">
        <h2>Consulta auditada de conversaciones comerciales</h2>
        <Aviso tipo="info">
          Cada consulta queda registrada en la auditoría (docs/08). Los datos personales se
          sanitizan antes de cualquier envío a la IA (RNF-05).
        </Aviso>
        {conversaciones === null ? (
          <Cargando />
        ) : conversaciones.length === 0 ? (
          <p className="tenue">Sin conversaciones registradas por las apps todavía.</p>
        ) : (
          <div className="tabla-envoltura" style={{ maxHeight: '16rem', overflowY: 'auto' }}>
            <table className="tabla">
              <thead>
                <tr>
                  <th>Fecha</th>
                  <th>Dirección</th>
                  <th>Texto</th>
                  <th>Respondido por</th>
                </tr>
              </thead>
              <tbody>
                {conversaciones.map((c) => (
                  <tr key={c.id}>
                    <td>{fechaHora(c.fecha)}</td>
                    <td>{c.direccion}</td>
                    <td>{c.texto}</td>
                    <td>{c.respondido_por}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {nuevo ? (
        <Modal titulo="Agregar conocimiento oficial" onCerrar={() => setNuevo(null)}>
          <Campo etiqueta="Título*">
            <input
              value={nuevo.titulo}
              onChange={(e) => setNuevo({ ...nuevo, titulo: e.target.value })}
              maxLength={160}
            />
          </Campo>
          <Campo etiqueta="Texto*">
            <textarea
              rows={4}
              value={nuevo.texto}
              onChange={(e) => setNuevo({ ...nuevo, texto: e.target.value })}
              maxLength={4000}
            />
          </Campo>
          <label style={{ display: 'flex', gap: '0.4rem', alignItems: 'center', marginBottom: '1rem' }}>
            <input
              type="checkbox"
              checked={nuevo.obligatorio}
              onChange={(e) => setNuevo({ ...nuevo, obligatorio: e.target.checked })}
            />
            Regla obligatoria
          </label>
          <div className="modal-acciones">
            <button className="boton secundario" onClick={() => setNuevo(null)}>
              Cancelar
            </button>
            <button
              className="boton"
              onClick={publicarConocimiento}
              disabled={!nuevo.titulo.trim() || !nuevo.texto.trim()}
            >
              Publicar
            </button>
          </div>
        </Modal>
      ) : null}
    </>
  );
}
