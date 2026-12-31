// Ejecutivos (docs/03 §1): crear, editar, bloquear, desactivar, restablecer contraseña
// visible una vez, dar de baja con reasignación total (RF-47) y desempeño con las metas.
// Criterio de aceptación de W1: «El Admin crea ejecutivos».
import { useCallback, useEffect, useState } from 'react';
import { api } from '../../lib/panel/api';
import PanelShell from './PanelShell';
import { Aviso, Campo, Cargando, Insignia, Modal, fechaHora, mensajeDeError } from './ui';

interface Ejecutivo {
  id: string;
  correo: string;
  rol: string;
  whatsapp: string;
  nombre: string | null;
  apellido: string | null;
  ci: string | null;
  direccion: string | null;
  experiencia: string | null;
  meta_monto: string | null;
  meta_ventas: number | null;
  estado: 'activo' | 'bloqueado' | 'desactivado';
  debe_cambiar_password: boolean;
  ultima_conexion: string | null;
  creado_en: string;
}

interface CargaEjecutivo {
  ejecutivo_id: string;
  nombre: string;
  empresas_activas: number;
  ventas_cerradas: number;
  monto_vendido: string;
  meta_ventas: number | null;
  meta_monto: string | null;
}

const ESTADOS: Record<Ejecutivo['estado'], string> = {
  activo: 'Activo',
  bloqueado: 'Bloqueado',
  desactivado: 'Desactivado',
};

export default function IslaEjecutivos() {
  const [ejecutivos, setEjecutivos] = useState<Ejecutivo[] | null>(null);
  const [carga, setCarga] = useState<Record<string, CargaEjecutivo>>({});
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);
  const [editando, setEditando] = useState<Ejecutivo | 'nuevo' | null>(null);
  const [restablecer, setRestablecer] = useState<Ejecutivo | null>(null);
  const [baja, setBaja] = useState<Ejecutivo | null>(null);
  const [passwordVisible, setPasswordVisible] = useState<{ correo: string; password: string } | null>(null);

  const cargar = useCallback(async () => {
    try {
      const [usuarios, inicio] = await Promise.all([
        api.get<Ejecutivo[]>('/v1/admin/usuarios?rol=ejecutivo&limite=200'),
        api.get<{ carga_por_ejecutivo: CargaEjecutivo[] }>('/v1/admin/inicio').catch(() => null),
      ]);
      setEjecutivos(usuarios);
      if (inicio) {
        const mapa: Record<string, CargaEjecutivo> = {};
        for (const c of inicio.carga_por_ejecutivo) mapa[c.ejecutivo_id] = c;
        setCarga(mapa);
      }
      setError(null);
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function cambiarEstado(ejecutivo: Ejecutivo, estado: Ejecutivo['estado']) {
    try {
      await api.patch(`/v1/admin/usuarios/${ejecutivo.id}/estado`, { estado });
      setExito(`${ejecutivo.correo} quedó ${ESTADOS[estado].toLowerCase()}.`);
      cargar();
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  return (
    <PanelShell activo="/panel/ejecutivos">
      <div className="encabezado-pagina">
        <h1>Ejecutivos</h1>
        <button className="boton" onClick={() => setEditando('nuevo')}>
          Crear ejecutivo
        </button>
      </div>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      {exito ? <Aviso tipo="exito">{exito}</Aviso> : null}
      {passwordVisible ? (
        <Aviso tipo="info">
          Contraseña de <strong>{passwordVisible.correo}</strong> (visible una sola vez):{' '}
          <span className="mono">{passwordVisible.password}</span>. Anótela y entréguela en persona;
          el ejecutivo deberá cambiarla en su primer inicio.
        </Aviso>
      ) : null}

      <div className="tarjeta">
        {ejecutivos === null ? (
          <Cargando />
        ) : ejecutivos.length === 0 ? (
          <p className="tenue">Todavía no hay ejecutivos. Cree el primero con el botón de arriba.</p>
        ) : (
          <div className="tabla-envoltura">
            <table className="tabla">
              <thead>
                <tr>
                  <th>Nombre</th>
                  <th>Correo</th>
                  <th>WhatsApp</th>
                  <th>Estado</th>
                  <th>Oportunidades</th>
                  <th>Ventas</th>
                  <th>Última conexión</th>
                  <th>Acciones</th>
                </tr>
              </thead>
              <tbody>
                {ejecutivos.map((ejecutivo) => {
                  const propio = carga[ejecutivo.id];
                  return (
                    <tr key={ejecutivo.id}>
                      <td>
                        <strong>{[ejecutivo.nombre, ejecutivo.apellido].filter(Boolean).join(' ') || '—'}</strong>
                        {ejecutivo.debe_cambiar_password ? (
                          <div>
                            <Insignia color="dorada">Contraseña temporal</Insignia>
                          </div>
                        ) : null}
                      </td>
                      <td>{ejecutivo.correo}</td>
                      <td className="mono">{ejecutivo.whatsapp}</td>
                      <td>
                        <Insignia
                          color={
                            ejecutivo.estado === 'activo'
                              ? 'verde'
                              : ejecutivo.estado === 'bloqueado'
                                ? 'dorada'
                                : 'roja'
                          }
                        >
                          {ESTADOS[ejecutivo.estado]}
                        </Insignia>
                      </td>
                      <td>{propio ? propio.empresas_activas : '—'}</td>
                      <td>
                        {propio ? propio.ventas_cerradas : '—'}
                        {propio ? <div className="tenue">{propio.monto_vendido} USD</div> : null}
                      </td>
                      <td>{fechaHora(ejecutivo.ultima_conexion)}</td>
                      <td>
                        <div className="fila-acciones">
                          <button className="boton secundario pequeno" onClick={() => setEditando(ejecutivo)}>
                            Editar
                          </button>
                          {ejecutivo.estado === 'activo' ? (
                            <button className="boton secundario pequeno" onClick={() => cambiarEstado(ejecutivo, 'bloqueado')}>
                              Bloquear
                            </button>
                          ) : (
                            <button className="boton secundario pequeno" onClick={() => cambiarEstado(ejecutivo, 'activo')}>
                              Reactivar
                            </button>
                          )}
                          <button className="boton secundario pequeno" onClick={() => setRestablecer(ejecutivo)}>
                            Restablecer contraseña
                          </button>
                          <button className="boton peligro pequeno" onClick={() => setBaja(ejecutivo)}>
                            Dar de baja
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {editando ? (
        <ModalEjecutivo
          ejecutivo={editando === 'nuevo' ? null : editando}
          onCerrar={() => setEditando(null)}
          onCreado={(correo, password) => {
            setEditando(null);
            setPasswordVisible({ correo, password });
            setExito('Ejecutivo creado. Entregue la contraseña en persona.');
            cargar();
          }}
          onEditado={(mensaje) => {
            setEditando(null);
            setExito(mensaje);
            cargar();
          }}
        />
      ) : null}

      {restablecer ? (
        <ModalRestablecer
          ejecutivo={restablecer}
          onCerrar={() => setRestablecer(null)}
          onListado={(correo, password) => {
            setRestablecer(null);
            setPasswordVisible({ correo, password });
            cargar();
          }}
        />
      ) : null}

      {baja ? (
        <ModalBaja
          ejecutivo={baja}
          activos={(ejecutivos ?? []).filter((e) => e.estado === 'activo' && e.id !== baja.id)}
          onCerrar={() => setBaja(null)}
          onListado={(mensaje) => {
            setBaja(null);
            setExito(mensaje);
            cargar();
          }}
        />
      ) : null}
    </PanelShell>
  );
}

function ModalEjecutivo(props: {
  ejecutivo: Ejecutivo | null;
  onCerrar: () => void;
  onCreado: (correo: string, password: string) => void;
  onEditado: (mensaje: string) => void;
}) {
  const editando = props.ejecutivo !== null;
  const [correo, setCorreo] = useState(props.ejecutivo?.correo ?? '');
  const [password, setPassword] = useState('');
  const [whatsapp, setWhatsapp] = useState(props.ejecutivo?.whatsapp ?? '+591');
  const [nombre, setNombre] = useState(props.ejecutivo?.nombre ?? '');
  const [apellido, setApellido] = useState(props.ejecutivo?.apellido ?? '');
  const [ci, setCi] = useState(props.ejecutivo?.ci ?? '');
  const [direccion, setDireccion] = useState(props.ejecutivo?.direccion ?? '');
  const [metaVentas, setMetaVentas] = useState(props.ejecutivo?.meta_ventas?.toString() ?? '');
  const [metaMonto, setMetaMonto] = useState(props.ejecutivo?.meta_monto ?? '');
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function guardar() {
    setEnviando(true);
    setError(null);
    try {
      if (editando && props.ejecutivo) {
        await api.patch(`/v1/admin/usuarios/${props.ejecutivo.id}`, {
          whatsapp,
          nombre: nombre || null,
          apellido: apellido || null,
          ci: ci || null,
          direccion: direccion || null,
          meta_ventas: metaVentas ? Number(metaVentas) : null,
          meta_monto: metaMonto || null,
        });
        props.onEditado(`Ejecutivo ${correo} actualizado.`);
      } else {
        if (password.length < 10) {
          setError('La contraseña debe tener al menos 10 caracteres.');
          return;
        }
        await api.post('/v1/admin/usuarios', {
          correo,
          password,
          rol: 'ejecutivo',
          whatsapp,
          nombre: nombre || null,
          apellido: apellido || null,
          ci: ci || null,
          direccion: direccion || null,
          meta_ventas: metaVentas ? Number(metaVentas) : null,
          meta_monto: metaMonto || null,
        });
        props.onCreado(correo, password);
      }
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Modal titulo={editando ? `Editar a ${props.ejecutivo?.correo}` : 'Crear ejecutivo'} onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      {!editando ? (
        <div className="rejilla-2">
          <Campo etiqueta="Correo*">
            <input type="email" value={correo} onChange={(e) => setCorreo(e.target.value)} />
          </Campo>
          <Campo etiqueta="Contraseña*" ayuda="Mínimo 10 caracteres; visible una sola vez al crear.">
            <input type="text" value={password} onChange={(e) => setPassword(e.target.value)} minLength={10} />
          </Campo>
        </div>
      ) : null}
      <div className="rejilla-2">
        <Campo etiqueta="WhatsApp*" ayuda="Con código de país: +59170000000">
          <input value={whatsapp} onChange={(e) => setWhatsapp(e.target.value)} />
        </Campo>
        <Campo etiqueta="Nombre">
          <input value={nombre} onChange={(e) => setNombre(e.target.value)} />
        </Campo>
      </div>
      <div className="rejilla-2">
        <Campo etiqueta="Apellido">
          <input value={apellido} onChange={(e) => setApellido(e.target.value)} />
        </Campo>
        <Campo etiqueta="CI">
          <input value={ci} onChange={(e) => setCi(e.target.value)} />
        </Campo>
      </div>
      <Campo etiqueta="Dirección">
        <input value={direccion} onChange={(e) => setDireccion(e.target.value)} />
      </Campo>
      <div className="rejilla-2">
        <Campo etiqueta="Meta de ventas (n.º)">
          <input type="number" min={0} value={metaVentas} onChange={(e) => setMetaVentas(e.target.value)} />
        </Campo>
        <Campo etiqueta="Meta de monto (USD)">
          <input value={metaMonto} onChange={(e) => setMetaMonto(e.target.value)} inputMode="decimal" />
        </Campo>
      </div>
      <div className="modal-acciones">
        <button className="boton secundario" onClick={props.onCerrar}>
          Cancelar
        </button>
        <button className="boton" onClick={guardar} disabled={enviando}>
          {enviando ? 'Guardando…' : editando ? 'Guardar' : 'Crear ejecutivo'}
        </button>
      </div>
    </Modal>
  );
}

function ModalRestablecer(props: {
  ejecutivo: Ejecutivo;
  onCerrar: () => void;
  onListado: (correo: string, password: string) => void;
}) {
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function guardar() {
    setEnviando(true);
    setError(null);
    try {
      const respuesta = await api.post<{ password: string }>(
        `/v1/admin/usuarios/${props.ejecutivo.id}/password`,
        password ? { password_nueva: password } : {},
      );
      props.onListado(props.ejecutivo.correo, respuesta.password);
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Modal titulo={`Restablecer contraseña de ${props.ejecutivo.correo}`} onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      <Aviso tipo="info">
        Se mostrará una sola vez. El ejecutivo deberá cambiarla en su próximo inicio de sesión.
      </Aviso>
      <Campo etiqueta="Contraseña nueva (opcional)" ayuda="Si se deja vacía, la API genera una segura.">
        <input type="text" value={password} onChange={(e) => setPassword(e.target.value)} minLength={10} />
      </Campo>
      <div className="modal-acciones">
        <button className="boton secundario" onClick={props.onCerrar}>
          Cancelar
        </button>
        <button className="boton" onClick={guardar} disabled={enviando}>
          {enviando ? 'Restableciendo…' : 'Restablecer'}
        </button>
      </div>
    </Modal>
  );
}

function ModalBaja(props: {
  ejecutivo: Ejecutivo;
  activos: Ejecutivo[];
  onCerrar: () => void;
  onListado: (mensaje: string) => void;
}) {
  const [destino, setDestino] = useState(props.activos[0]?.id ?? '');
  const [motivo, setMotivo] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function guardar() {
    setEnviando(true);
    setError(null);
    try {
      const resumen = await api.post<{
        empresas_reasignadas: number;
        operaciones_reasignadas: number;
        acciones_descartadas: number;
      }>(`/v1/admin/ejecutivos/${props.ejecutivo.id}/baja`, {
        ejecutivo_destino_id: destino,
        motivo,
      });
      props.onListado(
        `Baja completada en una sola operación: ${resumen.empresas_reasignadas} empresas y ` +
          `${resumen.operaciones_reasignadas} operaciones reasignadas; ` +
          `${resumen.acciones_descartadas} acciones del agente descartadas.`,
      );
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Modal titulo={`Dar de baja a ${props.ejecutivo.correo}`} onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      <Aviso tipo="info">
        La baja reasigna en una sola operación su cartera, bloqueos, negociaciones y tareas al
        ejecutivo destino, y descarta las acciones pendientes de su agente (RF-47, docs/07).
      </Aviso>
      <Campo etiqueta="Ejecutivo destino*">
        <select value={destino} onChange={(e) => setDestino(e.target.value)}>
          {props.activos.map((e) => (
            <option key={e.id} value={e.id}>
              {e.nombre ?? e.correo} · {e.correo}
            </option>
          ))}
        </select>
      </Campo>
      <Campo etiqueta="Motivo*">
        <input value={motivo} onChange={(e) => setMotivo(e.target.value)} maxLength={400} />
      </Campo>
      <div className="modal-acciones">
        <button className="boton secundario" onClick={props.onCerrar}>
          Cancelar
        </button>
        <button className="boton peligro" onClick={guardar} disabled={enviando || !destino || !motivo}>
          {enviando ? 'Dando de baja…' : 'Dar de baja'}
        </button>
      </div>
    </Modal>
  );
}
