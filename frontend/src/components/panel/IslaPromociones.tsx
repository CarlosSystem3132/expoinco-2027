// Promociones y comunicados (docs/03 «Configuración · Promociones y Notificaciones», RF-11,
// RF-27): crear, editar, activar y desactivar promociones; publicar comunicados a todos los
// ejecutivos o a uno concreto, que les llegan como notificación.
import { useCallback, useEffect, useState } from 'react';
import { api } from '../../lib/panel/api';
import PanelShell from './PanelShell';
import { Aviso, Campo, Cargando, Insignia, Modal, dinero, mensajeDeError } from './ui';

interface Promocion {
  id: string;
  nombre: string;
  tipo: 'porcentaje' | 'monto';
  valor: string;
  detalle: string | null;
  stands: string | null;
  desde: string | null;
  hasta: string | null;
  activa: boolean;
  vigente: boolean;
}

interface Ejecutivo {
  id: string;
  correo: string;
  nombre: string | null;
  estado: string;
}

export default function IslaPromociones() {
  const [promociones, setPromociones] = useState<Promocion[] | null>(null);
  const [ejecutivos, setEjecutivos] = useState<Ejecutivo[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);
  const [editando, setEditando] = useState<Promocion | 'nueva' | null>(null);

  // Comunicado
  const [titulo, setTitulo] = useState('');
  const [detalle, setDetalle] = useState('');
  const [destino, setDestino] = useState('todos');
  const [enviando, setEnviando] = useState(false);

  const cargar = useCallback(async () => {
    try {
      const [lista, usuarios] = await Promise.all([
        api.get<Promocion[]>('/v1/promociones'),
        api.get<Ejecutivo[]>('/v1/admin/usuarios?rol=ejecutivo&limite=200'),
      ]);
      setPromociones(lista);
      setEjecutivos(usuarios.filter((u) => u.estado === 'activo'));
      setError(null);
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function activar(promocion: Promocion) {
    try {
      await api.post(`/v1/admin/promociones/${promocion.id}/activacion?activa=${!promocion.activa}`, {});
      setExito(`Promoción ${promocion.nombre} ${promocion.activa ? 'desactivada' : 'activada'}.`);
      cargar();
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  async function publicarComunicado() {
    setEnviando(true);
    setError(null);
    try {
      await api.post('/v1/admin/comunicados', {
        titulo,
        detalle: detalle || null,
        destino,
      });
      setExito(
        destino === 'todos'
          ? 'Comunicado publicado: todos los ejecutivos lo reciben como notificación.'
          : 'Comunicado publicado al ejecutivo elegido.',
      );
      setTitulo('');
      setDetalle('');
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <PanelShell activo="/panel/promociones">
      <div className="encabezado-pagina">
        <h1>Promociones y comunicados</h1>
        <button className="boton" onClick={() => setEditando('nueva')}>
          Nueva promoción
        </button>
      </div>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      {exito ? <Aviso tipo="exito">{exito}</Aviso> : null}

      <div className="tarjeta">
        <h2>Promociones</h2>
        <Aviso tipo="info">
          Las promociones vigentes se aplican al iniciar la negociación y quedan congeladas
          (RF-44). La rebaja puede ser porcentaje o monto, con fechas y stands concretos.
        </Aviso>
        {promociones === null ? (
          <Cargando />
        ) : promociones.length === 0 ? (
          <p className="tenue">No hay promociones creadas.</p>
        ) : (
          <div className="tabla-envoltura">
            <table className="tabla">
              <thead>
                <tr>
                  <th>Nombre</th>
                  <th>Rebaja</th>
                  <th>Stands</th>
                  <th>Vigencia</th>
                  <th>Estado</th>
                  <th>Acciones</th>
                </tr>
              </thead>
              <tbody>
                {promociones.map((promocion) => (
                  <tr key={promocion.id}>
                    <td>
                      <strong>{promocion.nombre}</strong>
                      <div className="tenue">{promocion.detalle ?? '—'}</div>
                    </td>
                    <td>
                      {promocion.tipo === 'porcentaje' ? `${promocion.valor} %` : dinero(promocion.valor)}
                    </td>
                    <td>{promocion.stands || 'Todos'}</td>
                    <td>
                      {promocion.desde ?? '—'} a {promocion.hasta ?? '—'}
                    </td>
                    <td>
                      <Insignia color={promocion.activa ? (promocion.vigente ? 'verde' : 'dorada') : 'gris'}>
                        {promocion.activa ? (promocion.vigente ? 'Vigente' : 'Activa') : 'Inactiva'}
                      </Insignia>
                    </td>
                    <td>
                      <div className="fila-acciones">
                        <button className="boton secundario pequeno" onClick={() => setEditando(promocion)}>
                          Editar
                        </button>
                        <button className="boton secundario pequeno" onClick={() => activar(promocion)}>
                          {promocion.activa ? 'Desactivar' : 'Activar'}
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="tarjeta">
        <h2>Comunicados a ejecutivos</h2>
        <Aviso tipo="info">
          El comunicado llega como notificación en la app del ejecutivo (RF-27). No se envía
          ningún correo masivo: es un aviso interno.
        </Aviso>
        <div className="rejilla-2">
          <Campo etiqueta="Título*">
            <input value={titulo} onChange={(e) => setTitulo(e.target.value)} maxLength={160} />
          </Campo>
          <Campo etiqueta="Destino*">
            <select value={destino} onChange={(e) => setDestino(e.target.value)}>
              <option value="todos">Todos los ejecutivos</option>
              {ejecutivos.map((e) => (
                <option key={e.id} value={e.id}>
                  {e.nombre ?? e.correo}
                </option>
              ))}
            </select>
          </Campo>
        </div>
        <Campo etiqueta="Detalle">
          <textarea rows={2} value={detalle} onChange={(e) => setDetalle(e.target.value)} maxLength={500} />
        </Campo>
        <div className="fila-acciones">
          <button className="boton" onClick={publicarComunicado} disabled={enviando || !titulo.trim()}>
            {enviando ? 'Publicando…' : 'Publicar comunicado'}
          </button>
        </div>
      </div>

      {editando ? (
        <ModalPromocion
          promocion={editando === 'nueva' ? null : editando}
          onCerrar={() => setEditando(null)}
          onListado={(mensaje) => {
            setEditando(null);
            setExito(mensaje);
            cargar();
          }}
        />
      ) : null}
    </PanelShell>
  );
}

function ModalPromocion(props: {
  promocion: Promocion | null;
  onCerrar: () => void;
  onListado: (mensaje: string) => void;
}) {
  const editando = props.promocion !== null;
  const [nombre, setNombre] = useState(props.promocion?.nombre ?? '');
  const [tipo, setTipo] = useState<'porcentaje' | 'monto'>(props.promocion?.tipo ?? 'porcentaje');
  const [valor, setValor] = useState(props.promocion?.valor ?? '');
  const [detalle, setDetalle] = useState(props.promocion?.detalle ?? '');
  const [stands, setStands] = useState(props.promocion?.stands ?? '');
  const [desde, setDesde] = useState(props.promocion?.desde ?? '');
  const [hasta, setHasta] = useState(props.promocion?.hasta ?? '');
  const [activa, setActiva] = useState(props.promocion?.activa ?? false);
  const [error, setError] = useState<string | null>(null);

  async function guardar() {
    setError(null);
    try {
      const cuerpo = {
        nombre,
        tipo,
        valor,
        detalle: detalle || null,
        stands: stands || null,
        desde: desde || null,
        hasta: hasta || null,
        activa,
      };
      if (editando && props.promocion) {
        await api.patch(`/v1/admin/promociones/${props.promocion.id}`, cuerpo);
        props.onListado(`Promoción ${nombre} actualizada.`);
      } else {
        await api.post('/v1/admin/promociones', cuerpo);
        props.onListado(`Promoción ${nombre} creada${activa ? ' y activada' : ' como inactiva'}.`);
      }
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  return (
    <Modal titulo={editando ? `Editar ${props.promocion?.nombre}` : 'Nueva promoción'} onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      <div className="rejilla-2">
        <Campo etiqueta="Nombre*">
          <input value={nombre} onChange={(e) => setNombre(e.target.value)} maxLength={120} />
        </Campo>
        <Campo etiqueta="Tipo de rebaja*">
          <select value={tipo} onChange={(e) => setTipo(e.target.value as typeof tipo)}>
            <option value="porcentaje">Porcentaje (%)</option>
            <option value="monto">Monto fijo (USD)</option>
          </select>
        </Campo>
      </div>
      <div className="rejilla-2">
        <Campo etiqueta={tipo === 'porcentaje' ? 'Porcentaje*' : 'Monto (USD)*'}>
          <input value={valor} onChange={(e) => setValor(e.target.value)} inputMode="decimal" />
        </Campo>
        <Campo etiqueta="Stands (códigos separados por coma)" ayuda="Vacío = todos los stands.">
          <input value={stands} onChange={(e) => setStands(e.target.value)} maxLength={400} placeholder="S01, S02" />
        </Campo>
      </div>
      <div className="rejilla-2">
        <Campo etiqueta="Desde">
          <input type="date" value={desde} onChange={(e) => setDesde(e.target.value)} />
        </Campo>
        <Campo etiqueta="Hasta">
          <input type="date" value={hasta} onChange={(e) => setHasta(e.target.value)} />
        </Campo>
      </div>
      <Campo etiqueta="Detalle">
        <input value={detalle} onChange={(e) => setDetalle(e.target.value)} maxLength={400} />
      </Campo>
      <label style={{ display: 'flex', gap: '0.4rem', alignItems: 'center', marginBottom: '1rem' }}>
        <input type="checkbox" checked={activa} onChange={(e) => setActiva(e.target.checked)} />
        Activa
      </label>
      <div className="modal-acciones">
        <button className="boton secundario" onClick={props.onCerrar}>
          Cancelar
        </button>
        <button className="boton" onClick={guardar} disabled={!nombre.trim() || !valor}>
          Guardar
        </button>
      </div>
    </Modal>
  );
}
