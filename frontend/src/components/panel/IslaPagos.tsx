// Pagos (docs/10 W2, RF-45 y RF-46): bandeja de conciliación. Reúne los pagos de todas
// las operaciones vigentes para conciliar, observar, anular y registrar devoluciones
// desde una sola pantalla, con el número de transacción único como control.
import { useCallback, useEffect, useMemo, useState } from 'react';
import { api } from '../../lib/panel/api';
import PanelShell from './PanelShell';
import { Aviso, Campo, Cargando, Insignia, Modal, dinero, fechaHora, mensajeDeError } from './ui';

interface Operacion {
  id: string;
  codigo: string;
  empresa_id: string;
  fase: string;
  total: string;
}

interface Pago {
  id: string;
  operacion_id: string;
  numero: number;
  monto_usd: string;
  moneda_recibida: string;
  monto_recibido: string;
  tipo_cambio: string;
  fecha: string;
  numero_transaccion: string;
  conciliacion: string;
  anulado: boolean;
  motivo_anulacion: string | null;
  devolucion: string | null;
}

interface FilaPago {
  pago: Pago;
  operacion: Operacion;
}

export default function IslaPagos() {
  const [filas, setFilas] = useState<FilaPago[] | null>(null);
  const [empresas, setEmpresas] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);
  const [filtro, setFiltro] = useState<'pendientes' | 'todos' | 'anulados'>('pendientes');
  const [observando, setObservando] = useState<FilaPago | null>(null);
  const [anulando, setAnulando] = useState<FilaPago | null>(null);
  const [devolviendo, setDevolviendo] = useState<FilaPago | null>(null);

  const cargar = useCallback(async () => {
    try {
      const [operaciones, listaEmpresas] = await Promise.all([
        api.get<Operacion[]>('/v1/operaciones?incluir_cerradas=true'),
        api.get<{ id: string; razon_social: string }[]>('/v1/empresas?limite=300'),
      ]);
      const nombres: Record<string, string> = {};
      for (const e of listaEmpresas) nombres[e.id] = e.razon_social;
      setEmpresas(nombres);
      const todas: FilaPago[] = [];
      for (const operacion of operaciones) {
        const pagos = await api.get<Pago[]>(`/v1/operaciones/${operacion.id}/pagos`);
        for (const pago of pagos) todas.push({ pago, operacion });
      }
      todas.sort((a, b) => (a.pago.fecha < b.pago.fecha ? 1 : -1));
      setFilas(todas);
      setError(null);
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  const visibles = useMemo(() => {
    if (!filas) return [];
    if (filtro === 'anulados') return filas.filter((f) => f.pago.anulado);
    if (filtro === 'pendientes')
      return filas.filter((f) => !f.pago.anulado && f.pago.conciliacion === 'pendiente');
    return filas;
  }, [filas, filtro]);

  async function conciliar(fila: FilaPago) {
    try {
      await api.post(`/v1/admin/pagos/${fila.pago.id}/conciliar`, { accion: 'conciliado' });
      setExito(`Pago ${fila.pago.numero_transaccion} conciliado.`);
      cargar();
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  const pendientes = (filas ?? []).filter(
    (f) => !f.pago.anulado && f.pago.conciliacion === 'pendiente',
  ).length;

  return (
    <PanelShell activo="/panel/pagos">
      <div className="encabezado-pagina">
        <h1>Pagos y conciliación</h1>
        <span className="tenue">
          {pendientes} por conciliar · solo el Admin concilia, anula y devuelve (RF-45, RF-46)
        </span>
      </div>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      {exito ? <Aviso tipo="exito">{exito}</Aviso> : null}

      <div className="tarjeta">
        <div className="fila-acciones" style={{ marginBottom: '1rem' }}>
          <select value={filtro} onChange={(e) => setFiltro(e.target.value as typeof filtro)}>
            <option value="pendientes">Pendientes de conciliación</option>
            <option value="todos">Todos</option>
            <option value="anulados">Anulados</option>
          </select>
        </div>

        {filas === null ? (
          <Cargando />
        ) : visibles.length === 0 ? (
          <p className="tenue">No hay pagos en esta vista.</p>
        ) : (
          <div className="tabla-envoltura">
            <table className="tabla">
              <thead>
                <tr>
                  <th>Fecha</th>
                  <th>Operación</th>
                  <th>Empresa</th>
                  <th>Monto</th>
                  <th>Transacción</th>
                  <th>Conciliación</th>
                  <th>Acciones</th>
                </tr>
              </thead>
              <tbody>
                {visibles.map((fila) => (
                  <tr key={fila.pago.id}>
                    <td>{fechaHora(fila.pago.fecha)}</td>
                    <td className="mono">{fila.operacion.codigo}</td>
                    <td>{empresas[fila.operacion.empresa_id] ?? '—'}</td>
                    <td>
                      {dinero(fila.pago.monto_usd)}
                      {fila.pago.moneda_recibida !== 'USD' ? (
                        <div className="tenue">
                          {fila.pago.monto_recibido} {fila.pago.moneda_recibida} · TC{' '}
                          {fila.pago.tipo_cambio}
                        </div>
                      ) : null}
                      {fila.pago.devolucion ? (
                        <div className="tenue">Devolución {dinero(fila.pago.devolucion)}</div>
                      ) : null}
                    </td>
                    <td className="mono">{fila.pago.numero_transaccion}</td>
                    <td>
                      {fila.pago.anulado ? (
                        <Insignia color="roja">Anulado</Insignia>
                      ) : (
                        <Insignia
                          color={
                            fila.pago.conciliacion === 'conciliado'
                              ? 'verde'
                              : fila.pago.conciliacion === 'observado'
                                ? 'roja'
                                : 'dorada'
                          }
                        >
                          {fila.pago.conciliacion}
                        </Insignia>
                      )}
                    </td>
                    <td>
                      {!fila.pago.anulado ? (
                        <div className="fila-acciones">
                          {fila.pago.conciliacion !== 'conciliado' ? (
                            <>
                              <button className="boton pequeno" onClick={() => conciliar(fila)}>
                                Conciliar
                              </button>
                              <button
                                className="boton secundario pequeno"
                                onClick={() => setObservando(fila)}
                              >
                                Observar
                              </button>
                            </>
                          ) : null}
                          <button className="boton secundario pequeno" onClick={() => setAnulando(fila)}>
                            Anular
                          </button>
                          <button
                            className="boton secundario pequeno"
                            onClick={() => setDevolviendo(fila)}
                          >
                            Devolución
                          </button>
                        </div>
                      ) : (
                        <span className="tenue">{fila.pago.motivo_anulacion ?? '—'}</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {observando ? (
        <ModalObservar
          fila={observando}
          onCerrar={() => setObservando(null)}
          onListado={(mensaje) => {
            setObservando(null);
            setExito(mensaje);
            cargar();
          }}
        />
      ) : null}
      {anulando ? (
        <ModalAnular
          fila={anulando}
          onCerrar={() => setAnulando(null)}
          onListado={(mensaje) => {
            setAnulando(null);
            setExito(mensaje);
            cargar();
          }}
        />
      ) : null}
      {devolviendo ? (
        <ModalDevolver
          fila={devolviendo}
          onCerrar={() => setDevolviendo(null)}
          onListado={(mensaje) => {
            setDevolviendo(null);
            setExito(mensaje);
            cargar();
          }}
        />
      ) : null}
    </PanelShell>
  );
}

function ModalObservar(props: {
  fila: FilaPago;
  onCerrar: () => void;
  onListado: (mensaje: string) => void;
}) {
  const [motivo, setMotivo] = useState('');
  const [error, setError] = useState<string | null>(null);

  async function guardar() {
    setError(null);
    try {
      await api.post(`/v1/admin/pagos/${props.fila.pago.id}/conciliar`, {
        accion: 'observado',
        motivo,
      });
      props.onListado('Pago observado; queda registrado el motivo.');
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  return (
    <Modal titulo={`Observar pago ${props.fila.pago.numero_transaccion}`} onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      <Campo etiqueta="Motivo de la observación*">
        <input value={motivo} onChange={(e) => setMotivo(e.target.value)} maxLength={400} />
      </Campo>
      <div className="modal-acciones">
        <button className="boton secundario" onClick={props.onCerrar}>
          Cancelar
        </button>
        <button className="boton" onClick={guardar} disabled={!motivo.trim()}>
          Observar
        </button>
      </div>
    </Modal>
  );
}

function ModalAnular(props: {
  fila: FilaPago;
  onCerrar: () => void;
  onListado: (mensaje: string) => void;
}) {
  const [motivo, setMotivo] = useState('');
  const [error, setError] = useState<string | null>(null);

  async function guardar() {
    setError(null);
    try {
      await api.post(`/v1/admin/pagos/${props.fila.pago.id}/anular`, { motivo });
      props.onListado('Pago anulado; el estado del stand se recalculó con los pagos válidos.');
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  return (
    <Modal titulo={`Anular pago ${props.fila.pago.numero_transaccion}`} onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      <Aviso tipo="info">
        Anulación solo por el Admin, con motivo y auditoría (RF-45). Si la venta quedó sin pagos
        válidos, el stand retrocede de fase según docs/07.
      </Aviso>
      <Campo etiqueta="Motivo*">
        <input value={motivo} onChange={(e) => setMotivo(e.target.value)} maxLength={400} />
      </Campo>
      <div className="modal-acciones">
        <button className="boton secundario" onClick={props.onCerrar}>
          Cancelar
        </button>
        <button className="boton peligro" onClick={guardar} disabled={!motivo.trim()}>
          Anular pago
        </button>
      </div>
    </Modal>
  );
}

function ModalDevolver(props: {
  fila: FilaPago;
  onCerrar: () => void;
  onListado: (mensaje: string) => void;
}) {
  const [monto, setMonto] = useState('');
  const [motivo, setMotivo] = useState('');
  const [error, setError] = useState<string | null>(null);

  async function guardar() {
    setError(null);
    try {
      await api.post(`/v1/admin/pagos/${props.fila.pago.id}/devolucion`, { monto, motivo });
      props.onListado('Devolución registrada.');
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  return (
    <Modal titulo={`Devolución · pago ${props.fila.pago.numero_transaccion}`} onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      <Aviso tipo="info">Pago de {dinero(props.fila.pago.monto_usd)}.</Aviso>
      <Campo etiqueta="Monto (USD)*">
        <input value={monto} onChange={(e) => setMonto(e.target.value)} inputMode="decimal" />
      </Campo>
      <Campo etiqueta="Motivo*">
        <input value={motivo} onChange={(e) => setMotivo(e.target.value)} maxLength={400} />
      </Campo>
      <div className="modal-acciones">
        <button className="boton secundario" onClick={props.onCerrar}>
          Cancelar
        </button>
        <button className="boton peligro" onClick={guardar} disabled={!monto || !motivo.trim()}>
          Registrar devolución
        </button>
      </div>
    </Modal>
  );
}
