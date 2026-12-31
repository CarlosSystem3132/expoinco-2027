// Envíos (docs/03 §1 «Envíos», RF-07): cola con estado, destinatario, fecha y error, con
// reintento; lista de exclusión de correos, dominios y teléfonos; y la cuenta de envío con
// tope diario, calentamiento y prueba. Todo correo sale del buzón de EMC (docs/09).
import { useCallback, useEffect, useState } from 'react';
import { api } from '../../lib/panel/api';
import PanelShell from './PanelShell';
import { Aviso, Campo, Cargando, Insignia, Modal, fechaHora, mensajeDeError } from './ui';

interface Envio {
  id: string;
  empresa_id: string | null;
  tipo: string;
  destinatario: string;
  documento_id: string | null;
  estado: string;
  intentos: number;
  error: string | null;
  creado_en: string;
}

interface Exclusion {
  id: string;
  tipo: 'correo' | 'dominio' | 'telefono';
  valor: string;
  motivo: string | null;
  creado_en: string;
}

interface CuentaCorreo {
  buzon: string;
  password_definida: boolean;
  tope_diario: number | null;
  calentamiento_diario: number | null;
  calentamiento_activo: boolean;
  enviados_hoy: number;
  limite_efectivo_hoy: number | null;
}

// Estados de EstadoEnvio en la API: en_cola, enviado, fallido, cancelado.
const COLOR_ESTADO: Record<string, 'verde' | 'dorada' | 'roja' | 'gris'> = {
  enviado: 'verde',
  en_cola: 'dorada',
  fallido: 'roja',
  cancelado: 'gris',
};

export default function IslaEnvios() {
  const [pestana, setPestana] = useState<'cola' | 'exclusion' | 'cuenta'>('cola');

  return (
    <PanelShell activo="/panel/envios">
      <div className="encabezado-pagina">
        <h1>Envíos</h1>
      </div>
      <Aviso tipo="info">
        Registro central de envíos y documentos (RF-07). Ningún correo sale de direcciones
        personales: todo sale del buzón de EMC (docs/09).
      </Aviso>
      <div className="pestañas">
        <button className={pestana === 'cola' ? 'activa' : ''} onClick={() => setPestana('cola')}>
          Cola
        </button>
        <button
          className={pestana === 'exclusion' ? 'activa' : ''}
          onClick={() => setPestana('exclusion')}
        >
          Exclusión
        </button>
        <button className={pestana === 'cuenta' ? 'activa' : ''} onClick={() => setPestana('cuenta')}>
          Cuenta de envío
        </button>
      </div>
      {pestana === 'cola' ? <PestanaCola /> : null}
      {pestana === 'exclusion' ? <PestanaExclusion /> : null}
      {pestana === 'cuenta' ? <PestanaCuenta /> : null}
    </PanelShell>
  );
}

function PestanaCola() {
  const [envios, setEnvios] = useState<Envio[] | null>(null);
  const [filtroEstado, setFiltroEstado] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);

  const cargar = useCallback(async () => {
    try {
      const parametros = filtroEstado ? `?estado=${filtroEstado}` : '';
      setEnvios(await api.get<Envio[]>(`/v1/admin/envios${parametros}`));
      setError(null);
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }, [filtroEstado]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function reintentar(envio: Envio) {
    try {
      await api.post(`/v1/admin/envios/${envio.id}/reintentar`, {});
      setExito('Envío devuelto a la cola.');
      cargar();
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  return (
    <div className="tarjeta">
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      {exito ? <Aviso tipo="exito">{exito}</Aviso> : null}
      <div className="fila-acciones" style={{ marginBottom: '1rem' }}>
        <select value={filtroEstado} onChange={(e) => setFiltroEstado(e.target.value)}>
          <option value="">Todos los estados</option>
          <option value="en_cola">En cola</option>
          <option value="enviado">Enviados</option>
          <option value="fallido">Fallidos</option>
          <option value="cancelado">Cancelados</option>
        </select>
      </div>
      {envios === null ? (
        <Cargando />
      ) : envios.length === 0 ? (
        <p className="tenue">La cola está vacía con ese filtro.</p>
      ) : (
        <div className="tabla-envoltura">
          <table className="tabla">
            <thead>
              <tr>
                <th>Fecha</th>
                <th>Tipo</th>
                <th>Destinatario</th>
                <th>Estado</th>
                <th>Intentos</th>
                <th>Error</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {envios.map((envio) => (
                <tr key={envio.id}>
                  <td>{fechaHora(envio.creado_en)}</td>
                  <td>{envio.tipo}</td>
                  <td>{envio.destinatario}</td>
                  <td>
                    <Insignia color={COLOR_ESTADO[envio.estado] ?? 'gris'}>{envio.estado}</Insignia>
                  </td>
                  <td>{envio.intentos}</td>
                  <td className="tenue">{envio.error ?? '—'}</td>
                  <td>
                    {envio.estado === 'fallido' ? (
                      <button className="boton secundario pequeno" onClick={() => reintentar(envio)}>
                        Reintentar
                      </button>
                    ) : null}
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

function PestanaExclusion() {
  const [exclusiones, setExclusiones] = useState<Exclusion[] | null>(null);
  const [nueva, setNueva] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);

  const cargar = useCallback(async () => {
    try {
      setExclusiones(await api.get<Exclusion[]>('/v1/admin/exclusiones'));
      setError(null);
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function quitar(exclusion: Exclusion) {
    try {
      await api.delete(`/v1/admin/exclusiones/${exclusion.id}`);
      setExito(`${exclusion.valor} salió de la lista de exclusión.`);
      cargar();
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  return (
    <div className="tarjeta">
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      {exito ? <Aviso tipo="exito">{exito}</Aviso> : null}
      <Aviso tipo="info">
        A un correo, dominio o teléfono en esta lista nunca se le envía nada, ni siquiera la
        nutrición (docs/09).
      </Aviso>
      <div className="fila-acciones" style={{ marginBottom: '1rem' }}>
        <button className="boton" onClick={() => setNueva(true)}>
          Agregar exclusión
        </button>
      </div>
      {exclusiones === null ? (
        <Cargando />
      ) : exclusiones.length === 0 ? (
        <p className="tenue">La lista de exclusión está vacía.</p>
      ) : (
        <div className="tabla-envoltura">
          <table className="tabla">
            <thead>
              <tr>
                <th>Tipo</th>
                <th>Valor</th>
                <th>Motivo</th>
                <th>Desde</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {exclusiones.map((exclusion) => (
                <tr key={exclusion.id}>
                  <td>{exclusion.tipo}</td>
                  <td className="mono">{exclusion.valor}</td>
                  <td className="tenue">{exclusion.motivo ?? '—'}</td>
                  <td>{fechaHora(exclusion.creado_en)}</td>
                  <td>
                    <button className="boton peligro pequeno" onClick={() => quitar(exclusion)}>
                      Quitar
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {nueva ? (
        <ModalExclusion
          onCerrar={() => setNueva(false)}
          onListado={(mensaje) => {
            setNueva(false);
            setExito(mensaje);
            cargar();
          }}
        />
      ) : null}
    </div>
  );
}

function ModalExclusion(props: { onCerrar: () => void; onListado: (mensaje: string) => void }) {
  const [tipo, setTipo] = useState<'correo' | 'dominio' | 'telefono'>('correo');
  const [valor, setValor] = useState('');
  const [motivo, setMotivo] = useState('');
  const [error, setError] = useState<string | null>(null);

  async function guardar() {
    setError(null);
    try {
      await api.post('/v1/admin/exclusiones', { tipo, valor, motivo: motivo || null });
      props.onListado(`${valor} entró en la lista de exclusión.`);
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  return (
    <Modal titulo="Agregar exclusión" onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      <Campo etiqueta="Tipo*">
        <select value={tipo} onChange={(e) => setTipo(e.target.value as typeof tipo)}>
          <option value="correo">Correo</option>
          <option value="dominio">Dominio</option>
          <option value="telefono">Teléfono</option>
        </select>
      </Campo>
      <Campo
        etiqueta="Valor*"
        ayuda={
          tipo === 'dominio'
            ? 'Solo el dominio, por ejemplo ejemplo.com'
            : tipo === 'telefono'
              ? 'Con código de país: +59170000000'
              : 'Correo completo'
        }
      >
        <input value={valor} onChange={(e) => setValor(e.target.value)} maxLength={180} />
      </Campo>
      <Campo etiqueta="Motivo">
        <input value={motivo} onChange={(e) => setMotivo(e.target.value)} maxLength={300} />
      </Campo>
      <div className="modal-acciones">
        <button className="boton secundario" onClick={props.onCerrar}>
          Cancelar
        </button>
        <button className="boton" onClick={guardar} disabled={valor.trim().length < 3}>
          Agregar
        </button>
      </div>
    </Modal>
  );
}

function PestanaCuenta() {
  const [cuenta, setCuenta] = useState<CuentaCorreo | null>(null);
  const [passwordBuzon, setPasswordBuzon] = useState('');
  const [topeDiario, setTopeDiario] = useState('');
  const [calentamientoDiario, setCalentamientoDiario] = useState('');
  const [calentamientoActivo, setCalentamientoActivo] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);
  const [ocupado, setOcupado] = useState(false);

  const cargar = useCallback(async () => {
    try {
      const datos = await api.get<CuentaCorreo>('/v1/admin/cuenta-correo');
      setCuenta(datos);
      setTopeDiario(datos.tope_diario?.toString() ?? '');
      setCalentamientoDiario(datos.calentamiento_diario?.toString() ?? '');
      setCalentamientoActivo(datos.calentamiento_activo);
      setError(null);
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function guardar() {
    setOcupado(true);
    setError(null);
    try {
      await api.put('/v1/admin/cuenta-correo', {
        password_buzon: passwordBuzon || null,
        tope_diario: topeDiario ? Number(topeDiario) : null,
        calentamiento_diario: calentamientoDiario ? Number(calentamientoDiario) : null,
        calentamiento_activo: calentamientoActivo,
      });
      setPasswordBuzon('');
      setExito('Cuenta de envío guardada. La contraseña no se vuelve a mostrar (docs/09).');
      cargar();
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setOcupado(false);
    }
  }

  async function prueba() {
    setOcupado(true);
    setError(null);
    try {
      const resultado = await api.post<{ enviado: boolean; detalle?: string }>(
        '/v1/admin/cuenta-correo/prueba',
        {},
      );
      setExito(
        resultado.enviado
          ? 'Correo de prueba enviado correctamente.'
          : `La prueba no salió: ${resultado.detalle ?? 'revise la configuración del buzón'}.`,
      );
      cargar();
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setOcupado(false);
    }
  }

  if (!cuenta) return <Cargando />;

  return (
    <div className="tarjeta">
      <h2>Cuenta de envío</h2>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      {exito ? <Aviso tipo="exito">{exito}</Aviso> : null}
      <div className="rejilla" style={{ marginBottom: '1rem' }}>
        <div>
          <div className="tenue">Buzón</div>
          <span className="mono">{cuenta.buzon}</span>
        </div>
        <div>
          <div className="tenue">Contraseña del buzón</div>
          <Insignia color={cuenta.password_definida ? 'verde' : 'dorada'}>
            {cuenta.password_definida ? 'Definida' : 'Sin definir'}
          </Insignia>
        </div>
        <div>
          <div className="tenue">Enviados hoy</div>
          {cuenta.enviados_hoy}
        </div>
        <div>
          <div className="tenue">Límite efectivo hoy</div>
          {cuenta.limite_efectivo_hoy ?? 'Sin límite'}
        </div>
      </div>
      <div className="rejilla-2">
        <Campo etiqueta="Contraseña del buzón" ayuda="Solo se escribe; nunca se vuelve a mostrar.">
          <input
            type="password"
            value={passwordBuzon}
            onChange={(e) => setPasswordBuzon(e.target.value)}
            autoComplete="new-password"
          />
        </Campo>
        <Campo etiqueta="Tope diario">
          <input
            type="number"
            min={1}
            value={topeDiario}
            onChange={(e) => setTopeDiario(e.target.value)}
          />
        </Campo>
        <Campo etiqueta="Calentamiento diario" ayuda="Sube el volumen gradualmente (docs/09).">
          <input
            type="number"
            min={1}
            value={calentamientoDiario}
            onChange={(e) => setCalentamientoDiario(e.target.value)}
          />
        </Campo>
        <Campo etiqueta="Calentamiento">
          <label style={{ display: 'flex', gap: '0.4rem', alignItems: 'center' }}>
            <input
              type="checkbox"
              checked={calentamientoActivo}
              onChange={(e) => setCalentamientoActivo(e.target.checked)}
            />
            Activo
          </label>
        </Campo>
      </div>
      <div className="fila-acciones">
        <button className="boton" onClick={guardar} disabled={ocupado}>
          Guardar cuenta
        </button>
        <button className="boton secundario" onClick={prueba} disabled={ocupado}>
          Enviar correo de prueba
        </button>
      </div>
    </div>
  );
}
