// Reportes (docs/03 §1 «Reportes», RF-12): ocupación por sector, ventas y cobros, embudo y
// desempeño, todos exportables a CSV; y respaldos Excel con restauración (docs/03
// «Configuración · Respaldos», RF-11), disponibles también desde aquí por cercanía.
import { useCallback, useEffect, useState } from 'react';
import { api, descargarConSesion } from '../../lib/panel/api';
import PanelShell from './PanelShell';
import { Aviso, Cargando, Insignia, dinero, fechaHora, mensajeDeError } from './ui';

interface Ocupacion {
  total_stands: number;
  ocupados: number;
  disponibles: number;
  ocupacion_pct: number;
  por_sector: { sector: string; total: number; ocupados: number; disponibles: number }[];
}

interface VentasCobros {
  ventas_por_mes: { mes: string; ventas: number; monto: string }[];
  cobrado: { conciliado: string; pendiente_conciliar: string; observado: string };
  saldos_por_cobrar: string;
}

interface Embudo {
  embudo_seguimiento: {
    sin_seguimiento: number;
    con_seguimiento: number;
    en_negociacion: number;
    reservadas: number;
    vendidas: number;
  };
}

interface Desempeno {
  carga_por_ejecutivo: {
    ejecutivo_id: string;
    nombre: string;
    empresas_activas: number;
    ventas_cerradas: number;
    monto_vendido: string;
    meta_ventas: number | null;
    meta_monto: string | null;
  }[];
}

interface Respaldo {
  id: string;
  nombre: string;
  tamano: number | null;
  creado_en: string;
}

export default function IslaReportes() {
  const [pestana, setPestana] = useState<'ocupacion' | 'ventas' | 'embudo' | 'desempeno' | 'respaldos'>(
    'ocupacion',
  );
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);

  return (
    <PanelShell activo="/panel/reportes">
      <div className="encabezado-pagina">
        <h1>Reportes</h1>
      </div>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      {exito ? <Aviso tipo="exito">{exito}</Aviso> : null}
      <div className="pestañas">
        <button className={pestana === 'ocupacion' ? 'activa' : ''} onClick={() => setPestana('ocupacion')}>
          Ocupación
        </button>
        <button className={pestana === 'ventas' ? 'activa' : ''} onClick={() => setPestana('ventas')}>
          Ventas y cobros
        </button>
        <button className={pestana === 'embudo' ? 'activa' : ''} onClick={() => setPestana('embudo')}>
          Embudo
        </button>
        <button
          className={pestana === 'desempeno' ? 'activa' : ''}
          onClick={() => setPestana('desempeno')}
        >
          Desempeño
        </button>
        <button
          className={pestana === 'respaldos' ? 'activa' : ''}
          onClick={() => setPestana('respaldos')}
        >
          Respaldos
        </button>
      </div>
      {pestana === 'ocupacion' ? <ReporteOcupacion onError={setError} onExito={setExito} /> : null}
      {pestana === 'ventas' ? <ReporteVentas onError={setError} onExito={setExito} /> : null}
      {pestana === 'embudo' ? <ReporteEmbudo onError={setError} onExito={setExito} /> : null}
      {pestana === 'desempeno' ? <ReporteDesempeno onError={setError} onExito={setExito} /> : null}
      {pestana === 'respaldos' ? <SeccionRespaldos onError={setError} onExito={setExito} /> : null}
    </PanelShell>
  );
}

async function exportar(tipo: string, onError: (m: string) => void, onExito: (m: string) => void) {
  try {
    const blob = await descargarConSesion(`/v1/admin/reportes/${tipo}/exportar`);
    const url = URL.createObjectURL(blob);
    const enlace = document.createElement('a');
    enlace.href = url;
    enlace.download = `reporte-${tipo}.csv`;
    enlace.click();
    URL.revokeObjectURL(url);
    onExito(`Reporte ${tipo} exportado a CSV.`);
  } catch (e) {
    onError(mensajeDeError(e));
  }
}

function ReporteOcupacion(props: Acciones) {
  const [datos, setDatos] = useState<Ocupacion | null>(null);
  useEffect(() => {
    api.get<Ocupacion>('/v1/admin/reportes/ocupacion').then(setDatos).catch((e) => props.onError(mensajeDeError(e)));
  }, []);
  if (!datos) return <Cargando />;
  return (
    <div className="tarjeta">
      <div className="encabezado-pagina">
        <h2>Ocupación</h2>
        <button className="boton secundario" onClick={() => exportar('ocupacion', props.onError, props.onExito)}>
          Exportar CSV
        </button>
      </div>
      <div className="rejilla" style={{ marginBottom: '1rem' }}>
        <div>
          <div className="tenue">Stands</div>
          <strong>{datos.total_stands}</strong>
        </div>
        <div>
          <div className="tenue">Ocupados</div>
          <strong>{datos.ocupados}</strong>
        </div>
        <div>
          <div className="tenue">Disponibles</div>
          <strong>{datos.disponibles}</strong>
        </div>
        <div>
          <div className="tenue">Ocupación</div>
          <strong>{datos.ocupacion_pct} %</strong>
        </div>
      </div>
      <div className="tabla-envoltura">
        <table className="tabla">
          <thead>
            <tr>
              <th>Sector</th>
              <th>Total</th>
              <th>Ocupados</th>
              <th>Disponibles</th>
            </tr>
          </thead>
          <tbody>
            {datos.por_sector.map((s) => (
              <tr key={s.sector}>
                <td>{s.sector}</td>
                <td>{s.total}</td>
                <td>{s.ocupados}</td>
                <td>{s.disponibles}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

interface Acciones {
  onError: (mensaje: string) => void;
  onExito: (mensaje: string) => void;
}

function ReporteVentas(props: Acciones) {
  const [datos, setDatos] = useState<VentasCobros | null>(null);
  useEffect(() => {
    api.get<VentasCobros>('/v1/admin/reportes/ventas').then(setDatos).catch((e) => props.onError(mensajeDeError(e)));
  }, []);
  if (!datos) return <Cargando />;
  return (
    <div className="tarjeta">
      <div className="encabezado-pagina">
        <h2>Ventas y cobros</h2>
        <button className="boton secundario" onClick={() => exportar('ventas', props.onError, props.onExito)}>
          Exportar CSV
        </button>
      </div>
      <div className="rejilla" style={{ marginBottom: '1rem' }}>
        <div>
          <div className="tenue">Cobrado y conciliado</div>
          <strong>{dinero(datos.cobrado.conciliado)}</strong>
        </div>
        <div>
          <div className="tenue">Pendiente de conciliar</div>
          <strong>{dinero(datos.cobrado.pendiente_conciliar)}</strong>
        </div>
        <div>
          <div className="tenue">Observado</div>
          <strong>{dinero(datos.cobrado.observado)}</strong>
        </div>
        <div>
          <div className="tenue">Saldos por cobrar</div>
          <strong>{dinero(datos.saldos_por_cobrar)}</strong>
        </div>
      </div>
      {datos.ventas_por_mes.length === 0 ? (
        <p className="tenue">Todavía no hay ventas cerradas.</p>
      ) : (
        <div className="tabla-envoltura">
          <table className="tabla">
            <thead>
              <tr>
                <th>Mes</th>
                <th>Ventas</th>
                <th>Monto</th>
              </tr>
            </thead>
            <tbody>
              {datos.ventas_por_mes.map((m) => (
                <tr key={m.mes}>
                  <td>{m.mes}</td>
                  <td>{m.ventas}</td>
                  <td>{dinero(m.monto)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function ReporteEmbudo(props: Acciones) {
  const [datos, setDatos] = useState<Embudo | null>(null);
  useEffect(() => {
    api.get<Embudo>('/v1/admin/reportes/embudo').then(setDatos).catch((e) => props.onError(mensajeDeError(e)));
  }, []);
  if (!datos) return <Cargando />;
  const e = datos.embudo_seguimiento;
  return (
    <div className="tarjeta">
      <div className="encabezado-pagina">
        <h2>Embudo de seguimiento</h2>
        <button className="boton secundario" onClick={() => exportar('embudo', props.onError, props.onExito)}>
          Exportar CSV
        </button>
      </div>
      <div className="rejilla">
        <div>
          <div className="tenue">Sin seguimiento</div>
          <strong>{e.sin_seguimiento}</strong>
        </div>
        <div>
          <div className="tenue">Con seguimiento</div>
          <strong>{e.con_seguimiento}</strong>
        </div>
        <div>
          <div className="tenue">En negociación</div>
          <strong>{e.en_negociacion}</strong>
        </div>
        <div>
          <div className="tenue">Reservadas</div>
          <strong>{e.reservadas}</strong>
        </div>
        <div>
          <div className="tenue">Vendidas</div>
          <strong>{e.vendidas}</strong>
        </div>
      </div>
    </div>
  );
}

function ReporteDesempeno(props: Acciones) {
  const [datos, setDatos] = useState<Desempeno | null>(null);
  useEffect(() => {
    api.get<Desempeno>('/v1/admin/reportes/desempeno').then(setDatos).catch((e) => props.onError(mensajeDeError(e)));
  }, []);
  if (!datos) return <Cargando />;
  return (
    <div className="tarjeta">
      <div className="encabezado-pagina">
        <h2>Desempeño por ejecutivo</h2>
        <button className="boton secundario" onClick={() => exportar('desempeno', props.onError, props.onExito)}>
          Exportar CSV
        </button>
      </div>
      {datos.carga_por_ejecutivo.length === 0 ? (
        <p className="tenue">Sin ejecutivos activos.</p>
      ) : (
        <div className="tabla-envoltura">
          <table className="tabla">
            <thead>
              <tr>
                <th>Ejecutivo</th>
                <th>Empresas activas</th>
                <th>Ventas</th>
                <th>Monto</th>
                <th>Metas</th>
              </tr>
            </thead>
            <tbody>
              {datos.carga_por_ejecutivo.map((fila) => (
                <tr key={fila.ejecutivo_id}>
                  <td>{fila.nombre}</td>
                  <td>{fila.empresas_activas}</td>
                  <td>{fila.ventas_cerradas}</td>
                  <td>{dinero(fila.monto_vendido)}</td>
                  <td>
                    {fila.meta_ventas ?? '—'} ventas · {fila.meta_monto ? dinero(fila.meta_monto) : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function SeccionRespaldos(props: Acciones) {
  const [respaldos, setRespaldos] = useState<Respaldo[] | null>(null);
  const [ocupado, setOcupado] = useState(false);

  const cargar = useCallback(async () => {
    try {
      setRespaldos(await api.get<Respaldo[]>('/v1/admin/respaldos'));
    } catch (e) {
      props.onError(mensajeDeError(e));
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function generar() {
    setOcupado(true);
    try {
      await api.post('/v1/admin/respaldos', {});
      props.onExito('Respaldo Excel generado con las cuatro hojas.');
      cargar();
    } catch (e) {
      props.onError(mensajeDeError(e));
    } finally {
      setOcupado(false);
    }
  }

  async function descargar(respaldo: Respaldo) {
    try {
      const blob = await descargarConSesion(`/v1/archivos/${respaldo.id}`);
      const url = URL.createObjectURL(blob);
      const enlace = document.createElement('a');
      enlace.href = url;
      enlace.download = respaldo.nombre || 'respaldo.xlsx';
      enlace.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      props.onError(mensajeDeError(e));
    }
  }

  async function restaurar(respaldo: Respaldo) {
    setOcupado(true);
    try {
      const resultado = await api.post<{ reincorporadas?: number; empresas_reincorporadas?: number }>(
        `/v1/admin/respaldos/${respaldo.id}/restaurar`,
        {},
      );
      const cuantas = resultado.reincorporadas ?? resultado.empresas_reincorporadas ?? 0;
      props.onExito(
        `Restauración conservadora completada: ${cuantas} empresas reincorporadas; nada se pisó.`,
      );
    } catch (e) {
      props.onError(mensajeDeError(e));
    } finally {
      setOcupado(false);
    }
  }

  return (
    <div className="tarjeta">
      <div className="encabezado-pagina">
        <h2>Respaldos</h2>
        <button className="boton" onClick={generar} disabled={ocupado}>
          Generar respaldo ahora
        </button>
      </div>
      <Aviso tipo="info">
        Respaldo Excel con empresas, seguimiento, ventas y ejecutivos (RF-07). Uno automático cada
        día con retención de 14 días. La restauración es conservadora: reincorpora empresas que
        falten y nunca pisa datos ni toca ventas.
      </Aviso>
      {respaldos === null ? (
        <Cargando />
      ) : respaldos.length === 0 ? (
        <p className="tenue">Todavía no hay respaldos.</p>
      ) : (
        <div className="tabla-envoltura">
          <table className="tabla">
            <thead>
              <tr>
                <th>Archivo</th>
                <th>Fecha</th>
                <th>Acciones</th>
              </tr>
            </thead>
            <tbody>
              {respaldos.map((respaldo) => (
                <tr key={respaldo.id}>
                  <td className="mono">{respaldo.nombre || respaldo.id.slice(0, 8)}</td>
                  <td>
                    {fechaHora(respaldo.creado_en)} <Insignia color="verde">Disponible</Insignia>
                  </td>
                  <td>
                    <div className="fila-acciones">
                      <button className="boton secundario pequeno" onClick={() => descargar(respaldo)}>
                        Descargar
                      </button>
                      <button
                        className="boton secundario pequeno"
                        onClick={() => restaurar(respaldo)}
                        disabled={ocupado}
                      >
                        Restaurar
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
  );
}
