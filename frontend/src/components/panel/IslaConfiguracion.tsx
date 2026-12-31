// Configuración (docs/03 §1 «Configuración», RF-08, RF-11): empresa, horario, evento,
// reservas, pagos, rubros, textos legales y web. Cada sección se guarda en su clave de
// configuración de la API; los valores vigentes que usa el sistema se muestran al lado.
import { useCallback, useEffect, useState } from 'react';
import { api } from '../../lib/panel/api';
import PanelShell from './PanelShell';
import { Aviso, Campo, Cargando, Insignia, fechaHora, mensajeDeError } from './ui';

interface Configuracion {
  clave: string;
  valor: Record<string, unknown> | null;
  version: number;
}

interface Parametros {
  retencion_minutos: number;
  negociacion_dias: number;
  aviso_vencimiento_horas: number;
  zona_horaria: string;
}

interface Rubro {
  id: string;
  nombre: string;
  orden: number;
  activo: boolean;
}

type Pestana = 'empresa' | 'horario' | 'evento' | 'reservas' | 'pagos' | 'rubros' | 'textos' | 'web';

const PESTANAS: { id: Pestana; nombre: string }[] = [
  { id: 'empresa', nombre: 'Empresa' },
  { id: 'horario', nombre: 'Horario' },
  { id: 'evento', nombre: 'Evento' },
  { id: 'reservas', nombre: 'Reservas' },
  { id: 'pagos', nombre: 'Pagos' },
  { id: 'rubros', nombre: 'Rubros' },
  { id: 'textos', nombre: 'Textos legales' },
  { id: 'web', nombre: 'Web' },
];

export default function IslaConfiguracion() {
  const [pestana, setPestana] = useState<Pestana>('empresa');
  const [config, setConfig] = useState<Record<string, Record<string, unknown>>>({});
  const [parametros, setParametros] = useState<Parametros | null>(null);
  const [rubros, setRubros] = useState<Rubro[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);
  const [guardando, setGuardando] = useState(false);

  const cargar = useCallback(async () => {
    try {
      const [lista, vigentes, listaRubros] = await Promise.all([
        api.get<Configuracion[]>('/v1/admin/configuracion'),
        api.get<Parametros>('/v1/parametros'),
        api.get<Rubro[]>('/v1/rubros'),
      ]);
      const mapa: Record<string, Record<string, unknown>> = {};
      for (const fila of lista) mapa[fila.clave] = (fila.valor ?? {}) as Record<string, unknown>;
      setConfig(mapa);
      setParametros(vigentes);
      setRubros(listaRubros);
      setError(null);
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  function valor(clave: string, campo: string): string {
    const v = config[clave]?.[campo];
    return v === null || v === undefined ? '' : String(v);
  }

  async function guardarClave(clave: string, campos: Record<string, unknown>) {
    setGuardando(true);
    setError(null);
    setExito(null);
    try {
      // Se conservan los demás campos de la clave y solo se actualizan los editados.
      const actual = { ...(config[clave] ?? {}) };
      for (const [campo, v] of Object.entries(campos)) {
        if (v === '' || v === undefined) delete actual[campo];
        else actual[campo] = v;
      }
      await api.put('/v1/admin/configuracion', { clave, valor: actual });
      setExito('Configuración guardada. El sistema la usa de inmediato.');
      cargar();
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setGuardando(false);
    }
  }

  return (
    <PanelShell activo="/panel/configuracion">
      <div className="encabezado-pagina">
        <h1>Configuración</h1>
        <a className="boton secundario" href="/panel/cuentas-qr">
          Cuentas y QR de pago
        </a>
      </div>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      {exito ? <Aviso tipo="exito">{exito}</Aviso> : null}
      <Aviso tipo="info">
        Los datos legales, el NIT, las cuentas, el logo y las cláusulas los registra y publica el
        Admin desde aquí: el sistema no los trae precargados (docs/11 §11.4, RF-08).
      </Aviso>

      <div className="pestañas">
        {PESTANAS.map((p) => (
          <button key={p.id} className={pestana === p.id ? 'activa' : ''} onClick={() => setPestana(p.id)}>
            {p.nombre}
          </button>
        ))}
      </div>

      {Object.keys(config).length === 0 && !error ? <Cargando /> : null}

      {pestana === 'empresa' ? (
        <SeccionEmpresa valor={valor} guardar={guardarClave} guardando={guardando} />
      ) : null}
      {pestana === 'horario' ? (
        <SeccionHorario valor={valor} guardar={guardarClave} guardando={guardando} />
      ) : null}
      {pestana === 'evento' ? (
        <SeccionEvento valor={valor} guardar={guardarClave} guardando={guardando} />
      ) : null}
      {pestana === 'reservas' ? (
        <SeccionReservas valor={valor} guardar={guardarClave} guardando={guardando} parametros={parametros} />
      ) : null}
      {pestana === 'pagos' ? (
        <SeccionPagos valor={valor} guardar={guardarClave} guardando={guardando} />
      ) : null}
      {pestana === 'rubros' ? <SeccionRubros rubros={rubros} onCambio={cargar} /> : null}
      {pestana === 'textos' ? (
        <SeccionTextos valor={valor} guardar={guardarClave} guardando={guardando} />
      ) : null}
      {pestana === 'web' ? <SeccionWeb valor={valor} guardar={guardarClave} guardando={guardando} /> : null}
    </PanelShell>
  );
}

type AccesoValor = (clave: string, campo: string) => string;
type Guardar = (clave: string, campos: Record<string, unknown>) => Promise<void>;

function SeccionEmpresa(props: { valor: AccesoValor; guardar: Guardar; guardando: boolean }) {
  const [campos, setCampos] = useState<Record<string, string>>({});
  const v = (campo: string) => campos[campo] ?? props.valor('empresa', campo);
  const cambiar = (campo: string) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setCampos((previos) => ({ ...previos, [campo]: e.target.value }));
  return (
    <div className="tarjeta">
      <h2>Datos de la empresa</h2>
      <div className="rejilla-2">
        <Campo etiqueta="Razón social*">
          <input value={v('razon_social')} onChange={cambiar('razon_social')} />
        </Campo>
        <Campo etiqueta="NIT*">
          <input value={v('nit')} onChange={cambiar('nit')} />
        </Campo>
        <Campo etiqueta="Correo de envío*" ayuda="Todo correo sale del buzón de EMC (docs/09).">
          <input type="email" value={v('correo_envio')} onChange={cambiar('correo_envio')} />
        </Campo>
        <Campo etiqueta="Contacto*">
          <input value={v('contacto')} onChange={cambiar('contacto')} />
        </Campo>
        <Campo etiqueta="Dirección*">
          <input value={v('direccion')} onChange={cambiar('direccion')} />
        </Campo>
        <Campo etiqueta="Teléfono">
          <input value={v('telefono')} onChange={cambiar('telefono')} />
        </Campo>
        <Campo etiqueta="Web">
          <input value={v('web')} onChange={cambiar('web')} />
        </Campo>
        <Campo etiqueta="Ciudad">
          <input value={v('ciudad')} onChange={cambiar('ciudad')} />
        </Campo>
      </div>
      <div className="fila-acciones">
        <button className="boton" disabled={props.guardando} onClick={() => props.guardar('empresa', campos)}>
          Guardar datos de la empresa
        </button>
      </div>
    </div>
  );
}

function SeccionHorario(props: { valor: AccesoValor; guardar: Guardar; guardando: boolean }) {
  const [campos, setCampos] = useState<Record<string, string>>({});
  const v = (campo: string) => campos[campo] ?? props.valor('horario', campo);
  const cambiar = (campo: string) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setCampos((previos) => ({ ...previos, [campo]: e.target.value }));
  return (
    <div className="tarjeta">
      <h2>Horario y zona</h2>
      <div className="rejilla-2">
        <Campo etiqueta="Zona horaria" ayuda="El sistema opera en America/La_Paz (T6).">
          <input value={v('zona') || 'America/La_Paz'} onChange={cambiar('zona')} />
        </Campo>
        <Campo etiqueta="Días de atención">
          <input value={v('dias')} onChange={cambiar('dias')} placeholder="lunes a sábado" />
        </Campo>
        <Campo etiqueta="Hora de apertura">
          <input type="time" value={v('hora_apertura')} onChange={cambiar('hora_apertura')} />
        </Campo>
        <Campo etiqueta="Hora de cierre">
          <input type="time" value={v('hora_cierre')} onChange={cambiar('hora_cierre')} />
        </Campo>
        <Campo etiqueta="Ventana operativa para avisos">
          <input value={v('ventana_operativa')} onChange={cambiar('ventana_operativa')} placeholder="08:00 a 20:00" />
        </Campo>
      </div>
      <div className="fila-acciones">
        <button className="boton" disabled={props.guardando} onClick={() => props.guardar('horario', campos)}>
          Guardar horario
        </button>
      </div>
    </div>
  );
}

function SeccionEvento(props: { valor: AccesoValor; guardar: Guardar; guardando: boolean }) {
  const [campos, setCampos] = useState<Record<string, string>>({});
  const v = (campo: string) => campos[campo] ?? props.valor('evento', campo);
  const cambiar = (campo: string) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setCampos((previos) => ({ ...previos, [campo]: e.target.value }));
  return (
    <div className="tarjeta">
      <h2>Evento</h2>
      <Aviso tipo="info">
        Datos publicados: Expo Inmobiliaria y Construcción EMC El Alto 2027, 21 al 23 de abril de
        2027. La cuenta regresiva del sitio los lee de aquí (RF-17).
      </Aviso>
      <div className="rejilla-2">
        <Campo etiqueta="Nombre">
          <input value={v('nombre')} onChange={cambiar('nombre')} />
        </Campo>
        <Campo etiqueta="Lugar">
          <input value={v('lugar')} onChange={cambiar('lugar')} />
        </Campo>
        <Campo etiqueta="Fecha de inicio">
          <input type="date" value={v('fecha_inicio')} onChange={cambiar('fecha_inicio')} />
        </Campo>
        <Campo etiqueta="Fecha de fin">
          <input type="date" value={v('fecha_fin')} onChange={cambiar('fecha_fin')} />
        </Campo>
        <Campo etiqueta="Meta de ocupación (%)">
          <input type="number" min={1} max={100} value={v('meta_ocupacion')} onChange={cambiar('meta_ocupacion')} />
        </Campo>
      </div>
      <div className="fila-acciones">
        <button className="boton" disabled={props.guardando} onClick={() => props.guardar('evento', campos)}>
          Guardar evento
        </button>
      </div>
    </div>
  );
}

function SeccionReservas(props: {
  valor: AccesoValor;
  guardar: Guardar;
  guardando: boolean;
  parametros: Parametros | null;
}) {
  const [campos, setCampos] = useState<Record<string, string>>({});
  const v = (campo: string) => campos[campo] ?? props.valor('reservas', campo);
  const cambiar = (campo: string) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setCampos((previos) => ({ ...previos, [campo]: e.target.value }));
  return (
    <div className="tarjeta">
      <h2>Reservas y plazos</h2>
      {props.parametros ? (
        <Aviso tipo="info">
          Valores vigentes en el sistema ahora mismo: retención {props.parametros.retencion_minutos}{' '}
          min · negociación {props.parametros.negociacion_dias} días · aviso{' '}
          {props.parametros.aviso_vencimiento_horas} h antes · zona {props.parametros.zona_horaria}.
        </Aviso>
      ) : null}
      <div className="rejilla-2">
        <Campo etiqueta="Retención del formulario (minutos)" ayuda="10 minutos por defecto (docs/07).">
          <input type="number" min={1} value={v('retencion_minutos')} onChange={cambiar('retencion_minutos')} />
        </Campo>
        <Campo etiqueta="Días de negociación" ayuda="3 días por defecto; la extensión dura 3 días.">
          <input type="number" min={1} value={v('negociacion_dias')} onChange={cambiar('negociacion_dias')} />
        </Campo>
        <Campo etiqueta="Aviso de vencimiento (horas)">
          <input type="number" min={1} value={v('aviso_vencimiento_horas')} onChange={cambiar('aviso_vencimiento_horas')} />
        </Campo>
      </div>
      <div className="fila-acciones">
        <button className="boton" disabled={props.guardando} onClick={() => props.guardar('reservas', campos)}>
          Guardar plazos
        </button>
      </div>
    </div>
  );
}

function SeccionPagos(props: { valor: AccesoValor; guardar: Guardar; guardando: boolean }) {
  const [campos, setCampos] = useState<Record<string, string>>({});
  const v = (campo: string) => campos[campo] ?? props.valor('pagos', campo);
  const cambiar = (campo: string) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setCampos((previos) => ({ ...previos, [campo]: e.target.value }));
  return (
    <div className="tarjeta">
      <h2>Pagos</h2>
      <div className="rejilla-2">
        <Campo etiqueta="Moneda base" ayuda="USD. Se admiten bolivianos con tipo de cambio (RF-49).">
          <input value={v('moneda_base') || 'USD'} onChange={cambiar('moneda_base')} />
        </Campo>
        <Campo etiqueta="Tipo de cambio (Bs por USD)" ayuda="Sin él no se aceptan pagos en bolivianos.">
          <input value={v('tipo_cambio')} onChange={cambiar('tipo_cambio')} inputMode="decimal" placeholder="6.96" />
        </Campo>
        <Campo etiqueta="Descuento máximo del ejecutivo (%)" ayuda="Sin definición, el permitido es 0 (docs/07).">
          <input value={v('descuento_max_pct')} onChange={cambiar('descuento_max_pct')} inputMode="decimal" />
        </Campo>
        <Campo etiqueta="Vigencia de documentos (horas)">
          <input value={v('vigencia_documentos_horas')} onChange={cambiar('vigencia_documentos_horas')} inputMode="numeric" />
        </Campo>
        <Campo etiqueta="Fecha límite de saldo" ayuda="Por defecto, 15 días antes de la feria (docs/07).">
          <input type="date" value={v('fecha_limite_saldo')} onChange={cambiar('fecha_limite_saldo')} />
        </Campo>
        <Campo etiqueta="Cuenta mínima (%)" ayuda="La primera cuota es de al menos el 50 % (docs/07).">
          <input value={v('cuota_minima_pct') || '50'} onChange={cambiar('cuota_minima_pct')} inputMode="decimal" />
        </Campo>
      </div>
      <div className="fila-acciones">
        <button className="boton" disabled={props.guardando} onClick={() => props.guardar('pagos', campos)}>
          Guardar parámetros de pago
        </button>
        <a className="boton secundario" href="/panel/cuentas-qr">
          Administrar cuentas y QR
        </a>
      </div>
    </div>
  );
}

function SeccionRubros(props: { rubros: Rubro[] | null; onCambio: () => void }) {
  const [nombre, setNombre] = useState('');
  const [error, setError] = useState<string | null>(null);

  async function crear() {
    setError(null);
    try {
      await api.post('/v1/admin/rubros', { nombre });
      setNombre('');
      props.onCambio();
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  async function alternar(rubro: Rubro) {
    setError(null);
    try {
      // La ruta DELETE alterna el estado del rubro en la API (lo desactiva si está activo).
      await api.delete(`/v1/admin/rubros/${rubro.id}`);
      props.onCambio();
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  return (
    <div className="tarjeta">
      <h2>Catálogo de rubros</h2>
      <Aviso tipo="info">
        Catálogo inicial tomado del sitio publicado (docs/11 §11.5, pregunta P3). El Admin lo edita
        aquí; las empresas y el formulario web lo usan.
      </Aviso>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      <div className="fila-acciones" style={{ marginBottom: '1rem' }}>
        <input
          value={nombre}
          onChange={(e) => setNombre(e.target.value)}
          placeholder="Nuevo rubro"
          maxLength={120}
        />
        <button className="boton" onClick={crear} disabled={!nombre.trim()}>
          Agregar rubro
        </button>
      </div>
      {props.rubros === null ? (
        <Cargando />
      ) : (
        <div className="fila-acciones">
          {props.rubros.map((rubro) => (
            <span
              key={rubro.id}
              className={`insignia ${rubro.activo ? 'verde' : 'gris'}`}
              style={{ cursor: 'pointer' }}
              title={rubro.activo ? 'Clic para desactivar' : 'Clic para reactivar'}
              onClick={() => alternar(rubro)}
            >
              {rubro.nombre}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

function SeccionTextos(props: { valor: AccesoValor; guardar: Guardar; guardando: boolean }) {
  const [campos, setCampos] = useState<Record<string, string>>({});
  const v = (campo: string) => campos[campo] ?? props.valor('textos_legales', campo);
  return (
    <div className="tarjeta">
      <h2>Textos legales y cláusulas</h2>
      <Aviso tipo="info">
        Textos revisados legalmente y aprobados por el propietario (docs/11 §11.3): se registran y
        publican desde aquí y las plantillas de contrato los usan.
      </Aviso>
      <Campo etiqueta="Cláusulas del contrato">
        <textarea
          rows={8}
          value={v('clausulas')}
          onChange={(e) => setCampos((previos) => ({ ...previos, clausulas: e.target.value }))}
        />
      </Campo>
      <Campo etiqueta="Textos legales del sitio">
        <textarea
          rows={5}
          value={v('textos')}
          onChange={(e) => setCampos((previos) => ({ ...previos, textos: e.target.value }))}
        />
      </Campo>
      <div className="fila-acciones">
        <button className="boton" disabled={props.guardando} onClick={() => props.guardar('textos_legales', campos)}>
          Publicar textos legales
        </button>
      </div>
    </div>
  );
}

function SeccionWeb(props: { valor: AccesoValor; guardar: Guardar; guardando: boolean }) {
  const [campos, setCampos] = useState<Record<string, string>>({});
  const v = (campo: string) => campos[campo] ?? props.valor('web', campo);
  const cambiar = (campo: string) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setCampos((previos) => ({ ...previos, [campo]: e.target.value }));
  return (
    <div className="tarjeta">
      <h2>Sitio web</h2>
      <Aviso tipo="info">
        El sitio existente lee estos datos de la API (RF-17). Las cifras de impacto, empresas,
        auspiciadores y sedes publicadas no forman parte de esta plataforma y no se tocan
        (docs/11 §11.8).
      </Aviso>
      <div className="rejilla-2">
        <Campo etiqueta="URL del sitio">
          <input value={v('url')} onChange={cambiar('url')} placeholder="https://www.expoinmobiliariayconstruccion.com" />
        </Campo>
        <Campo etiqueta="Correo de contacto publicado">
          <input value={v('contacto_correo')} onChange={cambiar('contacto_correo')} placeholder="ventas@expoinmobiliariayconstruccion.com" />
        </Campo>
        <Campo etiqueta="Teléfono de contacto publicado">
          <input value={v('contacto_telefono')} onChange={cambiar('contacto_telefono')} />
        </Campo>
        <Campo etiqueta="Texto de bienvenida">
          <input value={v('texto_bienvenida')} onChange={cambiar('texto_bienvenida')} />
        </Campo>
      </div>
      <div className="fila-acciones">
        <button className="boton" disabled={props.guardando} onClick={() => props.guardar('web', campos)}>
          Guardar datos de la web
        </button>
      </div>
    </div>
  );
}
