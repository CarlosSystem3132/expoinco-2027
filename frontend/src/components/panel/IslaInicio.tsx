// Inicio (docs/03 §1 «Inicio», RF-01): stands por estado, ventas y anticipos, embudo de
// seguimiento, carga por ejecutivo con metas y las cinco alertas con contador. El clic en
// una alerta abre el recurso en el panel.
import { useCallback, useEffect, useState } from 'react';
import { api } from '../../lib/panel/api';
import PanelShell from './PanelShell';
import { Aviso, Cargando, Insignia, dinero, mensajeDeError } from './ui';

interface Indicadores {
  stands: {
    total: number;
    disponibles: number;
    bloqueados: number;
    en_negociacion: number;
    reservados: number;
    vendidos: number;
    ocupacion_pct: number;
    porcentaje_vendidos: number;
  };
  ventas: { numero: number; monto_total: string; anticipos_cobrados: string };
  embudo_seguimiento: {
    sin_seguimiento: number;
    con_seguimiento: number;
    en_negociacion: number;
    reservadas: number;
    vendidas: number;
  };
  carga_por_ejecutivo: {
    ejecutivo_id: string;
    nombre: string;
    empresas_activas: number;
    ventas_cerradas: number;
    monto_vendido: string;
    meta_ventas: number | null;
    meta_monto: string | null;
  }[];
  alertas: { tipo: string; contador: number; recurso: string }[];
}

const NOMBRE_ALERTA: Record<string, string> = {
  venta_nueva: 'Venta nueva (24 h)',
  tarea_automatica_atrasada: 'Tarea automática atrasada',
  cuenta_envio_con_error: 'Cuenta de envío con error',
  cuota_vencida: 'Cuota vencida',
  empresa_sin_asignar: 'Empresa sin asignar',
};

// El recurso que devuelve la API se traduce a la ruta del panel (docs/03: «el clic abre
// el recurso»).
function rutaDeAlerta(recurso: string): string {
  if (recurso.startsWith('empresas')) return `/panel/empresas?${recurso.split('?')[1] ?? ''}`;
  if (recurso === 'operaciones') return '/panel/operaciones';
  if (recurso === 'envios') return '/panel/envios';
  if (recurso === 'cuenta-correo') return '/panel/envios';
  return '/panel/inicio';
}

export default function IslaInicio() {
  const [datos, setDatos] = useState<Indicadores | null>(null);
  const [error, setError] = useState<string | null>(null);

  const cargar = useCallback(async () => {
    try {
      setDatos(await api.get<Indicadores>('/v1/admin/inicio'));
      setError(null);
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  return (
    <PanelShell activo="/panel/inicio">
      <div className="encabezado-pagina">
        <h1>Inicio</h1>
        <button className="boton secundario" onClick={cargar}>
          Actualizar
        </button>
      </div>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      {datos === null ? (
        <Cargando />
      ) : (
        <>
          <div className="tarjeta">
            <h2>Alertas</h2>
            <div className="fila-acciones">
              {datos.alertas.map((alerta) => (
                <a
                  key={alerta.tipo}
                  href={rutaDeAlerta(alerta.recurso)}
                  style={{ textDecoration: 'none' }}
                >
                  <Insignia color={alerta.contador > 0 ? 'roja' : 'gris'}>
                    {NOMBRE_ALERTA[alerta.tipo] ?? alerta.tipo}: {alerta.contador}
                  </Insignia>
                </a>
              ))}
            </div>
          </div>

          <div className="tarjeta">
            <h2>Stands</h2>
            <div className="rejilla">
              <Indicador etiqueta="Total habilitados" valor={String(datos.stands.total)} />
              <Indicador etiqueta="Disponibles" valor={String(datos.stands.disponibles)} />
              <Indicador etiqueta="Bloqueados" valor={String(datos.stands.bloqueados)} />
              <Indicador etiqueta="En negociación" valor={String(datos.stands.en_negociacion)} />
              <Indicador etiqueta="Reservados" valor={String(datos.stands.reservados)} />
              <Indicador etiqueta="Vendidos" valor={String(datos.stands.vendidos)} />
              <Indicador etiqueta="Ocupación" valor={`${datos.stands.ocupacion_pct} %`} />
              <Indicador etiqueta="% vendidos" valor={`${datos.stands.porcentaje_vendidos} %`} />
            </div>
          </div>

          <div className="tarjeta">
            <h2>Ventas y anticipos</h2>
            <div className="rejilla">
              <Indicador etiqueta="Número de ventas" valor={String(datos.ventas.numero)} />
              <Indicador etiqueta="Monto total vendido" valor={dinero(datos.ventas.monto_total)} />
              <Indicador
                etiqueta="Anticipos cobrados"
                valor={dinero(datos.ventas.anticipos_cobrados)}
              />
            </div>
          </div>

          <div className="tarjeta">
            <h2>Embudo de seguimiento</h2>
            <div className="rejilla">
              <Indicador etiqueta="Sin seguimiento" valor={String(datos.embudo_seguimiento.sin_seguimiento)} />
              <Indicador etiqueta="Con seguimiento" valor={String(datos.embudo_seguimiento.con_seguimiento)} />
              <Indicador etiqueta="En negociación" valor={String(datos.embudo_seguimiento.en_negociacion)} />
              <Indicador etiqueta="Reservadas" valor={String(datos.embudo_seguimiento.reservadas)} />
              <Indicador etiqueta="Vendidas" valor={String(datos.embudo_seguimiento.vendidas)} />
            </div>
          </div>

          <div className="tarjeta">
            <h2>Carga por ejecutivo</h2>
            {datos.carga_por_ejecutivo.length === 0 ? (
              <p className="tenue">Sin ejecutivos activos.</p>
            ) : (
              <div className="tabla-envoltura">
                <table className="tabla">
                  <thead>
                    <tr>
                      <th>Ejecutivo</th>
                      <th>Empresas activas</th>
                      <th>Ventas cerradas</th>
                      <th>Monto vendido</th>
                      <th>Meta de ventas</th>
                      <th>Meta de monto</th>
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
                          {fila.meta_ventas ?? '—'}
                          {fila.meta_ventas !== null && fila.ventas_cerradas >= fila.meta_ventas ? (
                            <Insignia color="verde">Cumplida</Insignia>
                          ) : null}
                        </td>
                        <td>{fila.meta_monto ? dinero(fila.meta_monto) : '—'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </PanelShell>
  );
}

function Indicador(props: { etiqueta: string; valor: string }) {
  return (
    <div>
      <div className="tenue">{props.etiqueta}</div>
      <div style={{ fontSize: '1.4rem', fontWeight: 700 }}>{props.valor}</div>
    </div>
  );
}
