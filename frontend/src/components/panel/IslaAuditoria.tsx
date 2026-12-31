// Auditoría (docs/03 §1 «Auditoría», RF-12): fecha, usuario, acción, entidad y detalle, con
// filtros y exportación CSV. Solo lectura: no existe ninguna ruta que la modifique.
import { useCallback, useEffect, useState } from 'react';
import { api, descargarConSesion } from '../../lib/panel/api';
import PanelShell from './PanelShell';
import { Aviso, Cargando, Insignia, Modal, fechaHora, mensajeDeError } from './ui';

interface Registro {
  id: string;
  fecha: string;
  actor: string | null;
  accion: string;
  entidad: string;
  entidad_id: string | null;
  antes: string | null;
  despues: string | null;
  motivo: string | null;
}

export default function IslaAuditoria() {
  const [registros, setRegistros] = useState<Registro[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);
  const [filtroEntidad, setFiltroEntidad] = useState('');
  const [filtroAccion, setFiltroAccion] = useState('');
  const [desde, setDesde] = useState('');
  const [hasta, setHasta] = useState('');
  const [viendo, setViendo] = useState<Registro | null>(null);
  const [desplazamiento, setDesplazamiento] = useState(0);

  const cargar = useCallback(async () => {
    try {
      const parametros = new URLSearchParams();
      if (filtroEntidad) parametros.set('entidad', filtroEntidad);
      if (filtroAccion) parametros.set('accion', filtroAccion);
      if (desde) parametros.set('desde', `${desde}T00:00:00`);
      if (hasta) parametros.set('hasta', `${hasta}T23:59:59`);
      parametros.set('limite', '100');
      parametros.set('desplazamiento', String(desplazamiento));
      setRegistros(await api.get<Registro[]>(`/v1/admin/auditoria?${parametros.toString()}`));
      setError(null);
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }, [filtroEntidad, filtroAccion, desde, hasta, desplazamiento]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function exportar() {
    try {
      const parametros = new URLSearchParams();
      if (filtroEntidad) parametros.set('entidad', filtroEntidad);
      if (desde) parametros.set('desde', `${desde}T00:00:00`);
      if (hasta) parametros.set('hasta', `${hasta}T23:59:59`);
      const blob = await descargarConSesion(`/v1/admin/auditoria/exportar?${parametros.toString()}`);
      const url = URL.createObjectURL(blob);
      const enlace = document.createElement('a');
      enlace.href = url;
      enlace.download = 'auditoria.csv';
      enlace.click();
      URL.revokeObjectURL(url);
      setExito('Auditoría exportada a CSV.');
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  return (
    <PanelShell activo="/panel/auditoria">
      <div className="encabezado-pagina">
        <h1>Auditoría</h1>
        <button className="boton secundario" onClick={exportar}>
          Exportar CSV
        </button>
      </div>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      {exito ? <Aviso tipo="exito">{exito}</Aviso> : null}
      <Aviso tipo="info">
        Solo lectura: la auditoría no se edita ni se borra desde la API (docs/03, RF-12). Toda
        acción de los agentes y del panel queda registrada aquí.
      </Aviso>

      <div className="tarjeta">
        <div className="fila-acciones" style={{ marginBottom: '1rem' }}>
          <input
            placeholder="Entidad (empresa, pago, stand…)"
            value={filtroEntidad}
            onChange={(e) => {
              setDesplazamiento(0);
              setFiltroEntidad(e.target.value.trim());
            }}
          />
          <input
            placeholder="Acción (crear_empresa, anular_pago…)"
            value={filtroAccion}
            onChange={(e) => {
              setDesplazamiento(0);
              setFiltroAccion(e.target.value.trim());
            }}
          />
          <label className="tenue">Desde</label>
          <input type="date" value={desde} onChange={(e) => { setDesplazamiento(0); setDesde(e.target.value); }} />
          <label className="tenue">Hasta</label>
          <input type="date" value={hasta} onChange={(e) => { setDesplazamiento(0); setHasta(e.target.value); }} />
        </div>

        {registros === null ? (
          <Cargando />
        ) : registros.length === 0 ? (
          <p className="tenue">No hay registros con esos filtros.</p>
        ) : (
          <>
            <div className="tabla-envoltura">
              <table className="tabla">
                <thead>
                  <tr>
                    <th>Fecha</th>
                    <th>Usuario</th>
                    <th>Acción</th>
                    <th>Entidad</th>
                    <th>Motivo</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {registros.map((registro) => (
                    <tr key={registro.id}>
                      <td>{fechaHora(registro.fecha)}</td>
                      <td>{registro.actor ?? 'sistema'}</td>
                      <td className="mono">{registro.accion}</td>
                      <td>
                        {registro.entidad}
                        {registro.entidad_id ? (
                          <span className="tenue"> · {registro.entidad_id.slice(0, 8)}</span>
                        ) : null}
                      </td>
                      <td className="tenue">{registro.motivo ?? '—'}</td>
                      <td>
                        <button
                          className="boton secundario pequeno"
                          onClick={() => setViendo(registro)}
                        >
                          Detalle
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="fila-acciones" style={{ marginTop: '0.8rem' }}>
              <button
                className="boton secundario pequeno"
                disabled={desplazamiento === 0}
                onClick={() => setDesplazamiento(Math.max(0, desplazamiento - 100))}
              >
                Más recientes
              </button>
              <button
                className="boton secundario pequeno"
                disabled={registros.length < 100}
                onClick={() => setDesplazamiento(desplazamiento + 100)}
              >
                Anteriores
              </button>
              <span className="tenue">Desde el registro {desplazamiento + 1}</span>
            </div>
          </>
        )}
      </div>

      {viendo ? (
        <Modal titulo={`Detalle · ${viendo.accion}`} onCerrar={() => setViendo(null)}>
          <div className="rejilla-2">
            <div>
              <div className="tenue">Fecha</div>
              {fechaHora(viendo.fecha)}
            </div>
            <div>
              <div className="tenue">Usuario</div>
              {viendo.actor ?? 'sistema'}
            </div>
            <div>
              <div className="tenue">Entidad</div>
              {viendo.entidad} {viendo.entidad_id ? `· ${viendo.entidad_id}` : ''}
            </div>
            <div>
              <div className="tenue">Motivo</div>
              {viendo.motivo ?? '—'}
            </div>
          </div>
          {viendo.antes ? (
            <>
              <h3>Antes</h3>
              <pre className="mono" style={{ whiteSpace: 'pre-wrap' }}>
                {formatear(viendo.antes)}
              </pre>
            </>
          ) : null}
          {viendo.despues ? (
            <>
              <h3>Después</h3>
              <pre className="mono" style={{ whiteSpace: 'pre-wrap' }}>
                {formatear(viendo.despues)}
              </pre>
            </>
          ) : null}
          <div className="modal-acciones">
            <button className="boton secundario" onClick={() => setViendo(null)}>
              Cerrar
            </button>
          </div>
        </Modal>
      ) : null}
    </PanelShell>
  );
}

function formatear(texto: string): string {
  try {
    return JSON.stringify(JSON.parse(texto), null, 2);
  } catch {
    return texto;
  }
}
