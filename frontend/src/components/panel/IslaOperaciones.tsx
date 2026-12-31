// Reservas y ventas (docs/03 §1 y §4, RF-04 y RF-45 a RF-49): lista con filtros,
// venta directa, detalle con saldo y pagos, registrar pago con cuenta y QR, transiciones,
// extender, cancelar, cambiar stand, cancelación parcial y documentos (propuesta/contrato).
import { useCallback, useEffect, useMemo, useState } from 'react';
import { api, descargarConSesion } from '../../lib/panel/api';
import PanelShell from './PanelShell';
import MapaPlano, { type StandMapa } from './MapaPlano';
import { Aviso, Campo, Cargando, Insignia, Modal, dinero, fechaHora, mensajeDeError } from './ui';

interface LineaStand {
  stand_id: string;
  codigo: string | null;
  paquete_id: string | null;
  precio_aplicado: string;
  activo: boolean;
}

interface Operacion {
  id: string;
  codigo: string;
  empresa_id: string;
  ejecutivo_id: string | null;
  fase: 'bloqueo' | 'negociacion' | 'reserva' | 'venta' | 'expirada' | 'cancelada' | string;
  origen: string;
  vence_en: string | null;
  bloqueado_en: string | null;
  extensiones: number;
  forma_pago: string | null;
  subtotal: string;
  descuento_pct: string;
  total: string;
  motivo_cierre: string | null;
  creado_en: string;
  stands: LineaStand[];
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
  cuenta_pago_id: string | null;
  conciliacion: string;
  anulado: boolean;
  motivo_anulacion: string | null;
  devolucion: string | null;
}

interface Saldo {
  total: string;
  pagado: string;
  saldo: string;
  fecha_limite_saldo: string | null;
  saldo_vencido: boolean;
  pagos_validos: number;
}

interface Stand {
  id: string;
  codigo: string;
  numero: number;
  sector: string;
  area: string;
  precio_m2: string;
  precio_fijo: string | null;
  estado: string;
  habilitado: boolean;
}

interface Paquete {
  id: string;
  nombre: string;
  precio: string;
  stands_incluidos: number;
  activo: boolean;
}

interface Empresa {
  id: string;
  razon_social: string;
  estado: string;
}

interface Ejecutivo {
  id: string;
  correo: string;
  nombre: string | null;
  estado: string;
}

interface CuentaPago {
  id: string;
  banco: string;
  titular: string;
  numero: string;
  moneda: string;
  activa: boolean;
  imagen_qr: string | null;
}

// Fases de la operación según docs/04 (los estados reservado/vendido son del stand).
const FASES: Record<string, string> = {
  bloqueo: 'Bloqueado',
  negociacion: 'En negociación',
  reserva: 'Reservado',
  venta: 'Vendido',
  expirada: 'Expirada',
  cancelada: 'Cancelada',
};

const COLOR_FASE: Record<string, 'verde' | 'dorada' | 'roja' | 'gris'> = {
  bloqueo: 'gris',
  negociacion: 'dorada',
  reserva: 'dorada',
  venta: 'verde',
  expirada: 'gris',
  cancelada: 'roja',
};

export default function IslaOperaciones() {
  const [operaciones, setOperaciones] = useState<Operacion[] | null>(null);
  const [empresas, setEmpresas] = useState<Empresa[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);
  const [filtroFase, setFiltroFase] = useState('');
  const [ventaDirecta, setVentaDirecta] = useState(false);
  const [detalleId, setDetalleId] = useState<string | null>(null);

  const cargar = useCallback(async () => {
    try {
      const [listaOperaciones, listaEmpresas] = await Promise.all([
        api.get<Operacion[]>('/v1/operaciones?incluir_cerradas=true'),
        api.get<Empresa[]>('/v1/empresas?limite=300'),
      ]);
      setOperaciones(listaOperaciones);
      setEmpresas(listaEmpresas);
      setError(null);
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  const nombreEmpresa = useCallback(
    (id: string) => empresas.find((e) => e.id === id)?.razon_social ?? id.slice(0, 8),
    [empresas],
  );

  const visibles = useMemo(
    () => (operaciones ?? []).filter((o) => !filtroFase || o.fase === filtroFase),
    [operaciones, filtroFase],
  );

  return (
    <PanelShell activo="/panel/operaciones">
      <div className="encabezado-pagina">
        <h1>Reservas y ventas</h1>
        <button className="boton" onClick={() => setVentaDirecta(true)}>
          Venta directa
        </button>
      </div>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      {exito ? <Aviso tipo="exito">{exito}</Aviso> : null}

      <div className="tarjeta">
        <div className="fila-acciones" style={{ marginBottom: '1rem' }}>
          <select value={filtroFase} onChange={(e) => setFiltroFase(e.target.value)}>
            <option value="">Todas las fases</option>
            {Object.entries(FASES).map(([clave, nombre]) => (
              <option key={clave} value={clave}>
                {nombre}
              </option>
            ))}
          </select>
          <span className="tenue">{visibles.length} operaciones</span>
        </div>

        {operaciones === null ? (
          <Cargando />
        ) : visibles.length === 0 ? (
          <p className="tenue">No hay operaciones con ese filtro.</p>
        ) : (
          <div className="tabla-envoltura">
            <table className="tabla">
              <thead>
                <tr>
                  <th>Código</th>
                  <th>Empresa</th>
                  <th>Stands</th>
                  <th>Fase</th>
                  <th>Forma de pago</th>
                  <th>Total</th>
                  <th>Vence</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {visibles.map((operacion) => (
                  <tr key={operacion.id}>
                    <td className="mono">{operacion.codigo}</td>
                    <td>{nombreEmpresa(operacion.empresa_id)}</td>
                    <td>
                      {operacion.stands
                        .filter((s) => s.activo)
                        .map((s) => s.codigo ?? '—')
                        .join(', ')}
                    </td>
                    <td>
                      <Insignia color={COLOR_FASE[operacion.fase] ?? 'gris'}>
                        {FASES[operacion.fase] ?? operacion.fase}
                      </Insignia>
                    </td>
                    <td>
                      {operacion.forma_pago === '2_cuotas'
                        ? 'Cuotas'
                        : operacion.forma_pago === 'contado'
                          ? 'Contado'
                          : '—'}
                    </td>
                    <td>{dinero(operacion.total)}</td>
                    <td>{fechaHora(operacion.vence_en)}</td>
                    <td>
                      <button
                        className="boton secundario pequeno"
                        onClick={() => setDetalleId(operacion.id)}
                      >
                        Abrir
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {ventaDirecta ? (
        <ModalVentaDirecta
          empresas={empresas}
          onCerrar={() => setVentaDirecta(false)}
          onListado={(mensaje, operacionId) => {
            setVentaDirecta(false);
            setExito(mensaje);
            cargar();
            if (operacionId) setDetalleId(operacionId);
          }}
        />
      ) : null}

      {detalleId ? (
        <ModalDetalleOperacion
          operacionId={detalleId}
          nombreEmpresa={nombreEmpresa}
          onCerrar={() => setDetalleId(null)}
          onCambio={(mensaje) => {
            setExito(mensaje);
            cargar();
          }}
        />
      ) : null}
    </PanelShell>
  );
}

// --- Venta directa (docs/03 §4) -------------------------------------------------------

function ModalVentaDirecta(props: {
  empresas: Empresa[];
  onCerrar: () => void;
  onListado: (mensaje: string, operacionId?: string) => void;
}) {
  const [stands, setStands] = useState<Stand[] | null>(null);
  const [paquetes, setPaquetes] = useState<Paquete[]>([]);
  const [ejecutivos, setEjecutivos] = useState<Ejecutivo[]>([]);
  const [error, setError] = useState<string | null>(null);

  const [empresaModo, setEmpresaModo] = useState<'existente' | 'nueva'>('existente');
  const [empresaId, setEmpresaId] = useState('');
  const [razonSocial, setRazonSocial] = useState('');
  const [correo, setCorreo] = useState('');
  const [whatsapp, setWhatsapp] = useState('');
  const [telefono, setTelefono] = useState('');
  const [rubroId, setRubroId] = useState('');
  const [pais, setPais] = useState('Bolivia');
  const [rubros, setRubros] = useState<{ id: string; nombre: string; activo: boolean }[]>([]);
  const [contactoNombre, setContactoNombre] = useState('');
  const [contactoCargo, setContactoCargo] = useState('');

  const [seleccion, setSeleccion] = useState<Record<string, string>>({}); // stand_id -> paquete_id('')
  const [paqueteFamiliar, setPaqueteFamiliar] = useState('');
  const [formaPago, setFormaPago] = useState<'contado' | '2_cuotas'>('2_cuotas');
  const [descuentoPct, setDescuentoPct] = useState('');
  const [totalAjuste, setTotalAjuste] = useState('');
  const [motivoAjuste, setMotivoAjuste] = useState('');
  const [ejecutivoId, setEjecutivoId] = useState('');
  const [enviando, setEnviando] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const [listaStands, listaPaquetes, usuarios, listaRubros] = await Promise.all([
          api.get<Stand[]>('/v1/stands'),
          api.get<Paquete[]>('/v1/paquetes'),
          api.get<Ejecutivo[]>('/v1/admin/usuarios?rol=ejecutivo&limite=200'),
          api.get<{ id: string; nombre: string; activo: boolean }[]>('/v1/rubros'),
        ]);
        setStands(listaStands.filter((s) => s.estado === 'disponible' && s.habilitado));
        setPaquetes(listaPaquetes.filter((p) => p.activo));
        setEjecutivos(usuarios.filter((u) => u.estado === 'activo'));
        setRubros(listaRubros.filter((r) => r.activo));
      } catch (e) {
        setError(mensajeDeError(e));
      }
    })();
  }, []);

  const paquetesIndividuales = paquetes.filter((p) => p.stands_incluidos === 1);
  const paquetesFamiliares = paquetes.filter((p) => p.stands_incluidos > 1);

  function alternarStand(standId: string) {
    setSeleccion((previa) => {
      const copia = { ...previa };
      if (standId in copia) delete copia[standId];
      else copia[standId] = paqueteFamiliar ? '' : '';
      return copia;
    });
  }

  async function registrarVenta() {
    setEnviando(true);
    setError(null);
    try {
      let idEmpresa = empresaId;
      if (empresaModo === 'nueva') {
        const creada = await api.post<{ id: string }>('/v1/empresas', {
          razon_social: razonSocial,
          correo: correo || null,
          whatsapp: whatsapp || null,
          telefono: telefono || null,
          rubro_id: rubroId || null,
          pais,
          contacto_nombre: contactoNombre || null,
          contacto_cargo: contactoCargo || null,
          ejecutivo_id: ejecutivoId || null,
        });
        idEmpresa = creada.id;
      }
      const lineas = Object.entries(seleccion).map(([standId, paquetePorStand]) => ({
        stand_id: standId,
        paquete_id: paqueteFamiliar || paquetePorStand || null,
      }));
      const operacion = await api.post<{ id: string; codigo: string; total: string }>('/v1/operaciones', {
        empresa_id: idEmpresa,
        stands: lineas,
        origen: 'local',
        ejecutivo_id: ejecutivoId || null,
        forma_pago: formaPago,
        descuento_pct: descuentoPct || null,
        total_ajuste: totalAjuste || null,
        motivo_ajuste: motivoAjuste || null,
      });
      props.onListado(
        `Operación ${operacion.codigo} iniciada por ${dinero(operacion.total)}. ` +
          'Registre el pago en el detalle: primera cuota deja la venta en reserva, pago completo la deja vendida.',
        operacion.id,
      );
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setEnviando(false);
    }
  }

  const cantidadStands = Object.keys(seleccion).length;

  return (
    <Modal titulo="Venta directa (docs/03 §4)" onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}

      <h3>1 · Empresa</h3>
      <div className="fila-acciones" style={{ marginBottom: '0.6rem' }}>
        <label style={{ display: 'flex', gap: '0.4rem', alignItems: 'center' }}>
          <input
            type="radio"
            checked={empresaModo === 'existente'}
            onChange={() => setEmpresaModo('existente')}
          />
          Existente
        </label>
        <label style={{ display: 'flex', gap: '0.4rem', alignItems: 'center' }}>
          <input type="radio" checked={empresaModo === 'nueva'} onChange={() => setEmpresaModo('nueva')} />
          Nueva
        </label>
      </div>
      {empresaModo === 'existente' ? (
        <Campo etiqueta="Empresa*">
          <select value={empresaId} onChange={(e) => setEmpresaId(e.target.value)}>
            <option value="">Elija la empresa</option>
            {props.empresas
              .filter((e) => e.estado === 'activa')
              .map((e) => (
                <option key={e.id} value={e.id}>
                  {e.razon_social}
                </option>
              ))}
          </select>
        </Campo>
      ) : (
        <>
          <div className="rejilla-2">
            <Campo etiqueta="Razón social*">
              <input value={razonSocial} onChange={(e) => setRazonSocial(e.target.value)} />
            </Campo>
            <Campo etiqueta="Rubro*">
              <select value={rubroId} onChange={(e) => setRubroId(e.target.value)}>
                <option value="">Elija el rubro</option>
                {rubros.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.nombre}
                  </option>
                ))}
              </select>
            </Campo>
          </div>
          <div className="rejilla-2">
            <Campo etiqueta="Correo*">
              <input type="email" value={correo} onChange={(e) => setCorreo(e.target.value)} />
            </Campo>
            <Campo etiqueta="WhatsApp*" ayuda="WhatsApp o teléfono, al menos uno.">
              <input value={whatsapp} onChange={(e) => setWhatsapp(e.target.value)} placeholder="+59170000000" />
            </Campo>
          </div>
          <div className="rejilla-2">
            <Campo etiqueta="País*">
              <input value={pais} onChange={(e) => setPais(e.target.value)} />
            </Campo>
            <Campo etiqueta="Teléfono">
              <input value={telefono} onChange={(e) => setTelefono(e.target.value)} />
            </Campo>
          </div>
          <div className="rejilla-2">
            <Campo etiqueta="Contacto">
              <input value={contactoNombre} onChange={(e) => setContactoNombre(e.target.value)} />
            </Campo>
            <Campo etiqueta="Cargo">
              <input value={contactoCargo} onChange={(e) => setContactoCargo(e.target.value)} />
            </Campo>
          </div>
        </>
      )}

      <h3>2 · Stands y paquete</h3>
      <Campo
        etiqueta="Paquete familiar (opcional)"
        ayuda="Oro es por stand; Platino (2) y Diamante (3) cubren varios stands a la vez."
      >
        <select value={paqueteFamiliar} onChange={(e) => setPaqueteFamiliar(e.target.value)}>
          <option value="">Sin paquete familiar (Básico u Oro por stand)</option>
          {paquetesFamiliares.map((p) => (
            <option key={p.id} value={p.id}>
              {p.nombre} · {dinero(p.precio)} · {p.stands_incluidos} stands
            </option>
          ))}
        </select>
      </Campo>
      {stands === null ? (
        <Cargando texto="Cargando stands disponibles…" />
      ) : (
        /* Mismo plano de arena de la página pública; aquí solo los disponibles responden. */
        <MapaPlano
          stands={stands.map(
            (s): StandMapa => ({
              id: s.id,
              codigo: s.codigo,
              numero: s.numero,
              sector: s.sector,
              precio: Number(s.precio_fijo ?? Number(s.area) * Number(s.precio_m2)),
              estado: 'disponible',
              habilitado: true,
            }),
          )}
          modo="seleccion"
          seleccionados={seleccion}
          onClickStand={(mapa) => alternarStand(mapa.id)}
        />
      )}
      {!paqueteFamiliar && cantidadStands > 0 ? (
        <div style={{ marginTop: '0.6rem' }}>
          {Object.keys(seleccion).map((standId) => (
            <div key={standId} className="fila-acciones" style={{ marginBottom: '0.3rem' }}>
              <span className="tenue">
                Stand {stands?.find((s) => s.id === standId)?.codigo}:
              </span>
              <select
                value={seleccion[standId]}
                onChange={(e) => setSeleccion((p) => ({ ...p, [standId]: e.target.value }))}
              >
                <option value="">Básico (incluido)</option>
                {paquetesIndividuales
                  .filter((p) => p.nombre.toLowerCase() !== 'básico' && p.nombre.toLowerCase() !== 'basico')
                  .map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.nombre} · {dinero(p.precio)}
                    </option>
                  ))}
              </select>
            </div>
          ))}
        </div>
      ) : null}

      <h3>3 · Pago y condiciones</h3>
      <div className="rejilla-2">
        <Campo etiqueta="Forma de pago*">
          <select value={formaPago} onChange={(e) => setFormaPago(e.target.value as typeof formaPago)}>
            <option value="2_cuotas">Cuotas (primera cuota ≥ 50 %)</option>
            <option value="contado">Contado</option>
          </select>
        </Campo>
        <Campo etiqueta="Descuento (%)" ayuda="Solo porcentajes permitidos por el Admin; la API lo valida.">
          <input value={descuentoPct} onChange={(e) => setDescuentoPct(e.target.value)} inputMode="decimal" />
        </Campo>
      </div>
      <div className="rejilla-2">
        <Campo etiqueta="Ajuste del total (solo Admin)" ayuda="Editable solo con motivo (docs/03 §4).">
          <input value={totalAjuste} onChange={(e) => setTotalAjuste(e.target.value)} inputMode="decimal" />
        </Campo>
        <Campo etiqueta="Motivo del ajuste">
          <input value={motivoAjuste} onChange={(e) => setMotivoAjuste(e.target.value)} maxLength={400} />
        </Campo>
      </div>
      <Campo etiqueta="Ejecutivo que cerró" ayuda="Automático en la app; selector en el panel (docs/03 §4).">
        <select value={ejecutivoId} onChange={(e) => setEjecutivoId(e.target.value)}>
          <option value="">Sin ejecutivo ( Admin )</option>
          {ejecutivos.map((e) => (
            <option key={e.id} value={e.id}>
              {e.nombre ?? e.correo}
            </option>
          ))}
        </select>
      </Campo>

      <Aviso tipo="info">
        Al iniciar, el precio y la promoción se congelan (RF-44). Después registre el pago con su
        comprobante y número de transacción: el sistema calcula la cuota mínima del 50 %.
      </Aviso>
      <div className="modal-acciones">
        <button className="boton secundario" onClick={props.onCerrar}>
          Cancelar venta
        </button>
        <button
          className="boton"
          onClick={registrarVenta}
          disabled={
            enviando ||
            cantidadStands === 0 ||
            (empresaModo === 'existente' ? !empresaId : !razonSocial || (!correo && !whatsapp && !telefono))
          }
        >
          {enviando ? 'Iniciando…' : `Iniciar venta (${cantidadStands} stands)`}
        </button>
      </div>
    </Modal>
  );
}

// --- Detalle de la operación: pagos, saldo, transiciones y excepciones -------------------

function ModalDetalleOperacion(props: {
  operacionId: string;
  nombreEmpresa: (id: string) => string;
  onCerrar: () => void;
  onCambio: (mensaje: string) => void;
}) {
  const [operacion, setOperacion] = useState<Operacion | null>(null);
  const [pagos, setPagos] = useState<Pago[]>([]);
  const [saldo, setSaldo] = useState<Saldo | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);
  const [ocupado, setOcupado] = useState(false);
  const [modal, setModal] = useState<
    null | 'pago' | 'extender' | 'cancelar' | 'cambiar' | 'parcial' | 'anular' | 'devolucion' | 'documento'
  >(null);
  const [pagoObjetivo, setPagoObjetivo] = useState<Pago | null>(null);
  const [motivo, setMotivo] = useState('');

  const cargar = useCallback(async () => {
    try {
      const [o, listaPagos, s] = await Promise.all([
        api.get<Operacion>(`/v1/operaciones/${props.operacionId}`),
        api.get<Pago[]>(`/v1/operaciones/${props.operacionId}/pagos`),
        api.get<Saldo>(`/v1/operaciones/${props.operacionId}/saldo`),
      ]);
      setOperacion(o);
      setPagos(listaPagos);
      setSaldo(s);
      setError(null);
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }, [props.operacionId]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function ejecutar(accion: () => Promise<unknown>, mensaje: string) {
    setOcupado(true);
    setError(null);
    try {
      await accion();
      await cargar();
      setAviso(mensaje);
      props.onCambio(mensaje);
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setOcupado(false);
      setModal(null);
      setMotivo('');
    }
  }

  const activa = operacion && ['bloqueo', 'negociacion', 'reserva'].includes(operacion.fase);

  return (
    <Modal titulo={operacion ? `Operación ${operacion.codigo}` : 'Operación'} onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      {aviso ? <Aviso tipo="exito">{aviso}</Aviso> : null}
      {!operacion ? (
        <Cargando />
      ) : (
        <>
          <div className="rejilla">
            <div>
              <div className="tenue">Empresa</div>
              {props.nombreEmpresa(operacion.empresa_id)}
            </div>
            <div>
              <div className="tenue">Fase</div>
              <Insignia color={COLOR_FASE[operacion.fase] ?? 'gris'}>
                {FASES[operacion.fase] ?? operacion.fase}
              </Insignia>
            </div>
            <div>
              <div className="tenue">Forma de pago</div>
              {operacion.forma_pago === '2_cuotas' ? 'Cuotas' : operacion.forma_pago === 'contado' ? 'Contado' : '—'}
            </div>
            <div>
              <div className="tenue">Subtotal · Descuento · Total</div>
              {dinero(operacion.subtotal)} · {operacion.descuento_pct} % · <strong>{dinero(operacion.total)}</strong>
            </div>
            <div>
              <div className="tenue">Vence</div>
              {fechaHora(operacion.vence_en)}
            </div>
            <div>
              <div className="tenue">Extensiones</div>
              {operacion.extensiones} de 1
            </div>
          </div>

          <h3>Stands</h3>
          <ul>
            {operacion.stands.map((linea) => (
              <li key={linea.stand_id}>
                {linea.codigo ?? linea.stand_id.slice(0, 8)} · {dinero(linea.precio_aplicado)}
                {linea.activo ? '' : ' (retirado)'}
              </li>
            ))}
          </ul>

          {saldo ? (
            <>
              <h3>Saldo</h3>
              <div className="rejilla">
                <div>
                  <div className="tenue">Pagado</div>
                  {dinero(saldo.pagado)} ({saldo.pagos_validos} pagos)
                </div>
                <div>
                  <div className="tenue">Saldo</div>
                  <strong>{dinero(saldo.saldo)}</strong>
                  {saldo.saldo_vencido ? <Insignia color="roja">Vencido</Insignia> : null}
                </div>
                <div>
                  <div className="tenue">Fecha límite de saldo</div>
                  {saldo.fecha_limite_saldo ?? '—'}
                </div>
              </div>
            </>
          ) : null}

          <h3>Pagos</h3>
          {pagos.length === 0 ? (
            <p className="tenue">Sin pagos registrados.</p>
          ) : (
            <div className="tabla-envoltura">
              <table className="tabla">
                <thead>
                  <tr>
                    <th>N.º</th>
                    <th>Monto</th>
                    <th>Transacción</th>
                    <th>Fecha</th>
                    <th>Conciliación</th>
                    <th>Acciones</th>
                  </tr>
                </thead>
                <tbody>
                  {pagos.map((pago) => (
                    <tr key={pago.id}>
                      <td>{pago.numero}</td>
                      <td>
                        {dinero(pago.monto_usd)}
                        {pago.moneda_recibida !== 'USD' ? (
                          <div className="tenue">
                            {pago.monto_recibido} {pago.moneda_recibida} · TC {pago.tipo_cambio}
                          </div>
                        ) : null}
                        {pago.devolucion ? (
                          <div className="tenue">Devolución: {dinero(pago.devolucion)}</div>
                        ) : null}
                      </td>
                      <td className="mono">{pago.numero_transaccion}</td>
                      <td>{fechaHora(pago.fecha)}</td>
                      <td>
                        {pago.anulado ? (
                          <Insignia color="roja">Anulado</Insignia>
                        ) : (
                          <Insignia
                            color={
                              pago.conciliacion === 'conciliado'
                                ? 'verde'
                                : pago.conciliacion === 'observado'
                                  ? 'roja'
                                  : 'dorada'
                            }
                          >
                            {pago.conciliacion}
                          </Insignia>
                        )}
                      </td>
                      <td>
                        {!pago.anulado ? (
                          <div className="fila-acciones">
                            {pago.conciliacion !== 'conciliado' ? (
                              <button
                                className="boton secundario pequeno"
                                disabled={ocupado}
                                onClick={() =>
                                  ejecutar(
                                    () =>
                                      api.post(`/v1/admin/pagos/${pago.id}/conciliar`, {
                                        accion: 'conciliado',
                                      }),
                                    'Pago conciliado.',
                                  )
                                }
                              >
                                Conciliar
                              </button>
                            ) : null}
                            <button
                              className="boton secundario pequeno"
                              onClick={() => {
                                setPagoObjetivo(pago);
                                setModal('anular');
                              }}
                            >
                              Anular
                            </button>
                            <button
                              className="boton secundario pequeno"
                              onClick={() => {
                                setPagoObjetivo(pago);
                                setModal('devolucion');
                              }}
                            >
                              Devolución
                            </button>
                          </div>
                        ) : (
                          <span className="tenue">{pago.motivo_anulacion ?? ''}</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <h3>Acciones</h3>
          <div className="fila-acciones">
            {activa ? (
              <button className="boton pequeno" onClick={() => setModal('pago')}>
                Registrar pago
              </button>
            ) : null}
            {operacion.fase === 'bloqueo' ? (
              <button
                className="boton secundario pequeno"
                disabled={ocupado}
                onClick={() =>
                  ejecutar(
                    () =>
                      api.post(`/v1/operaciones/${operacion.id}/transicion`, {
                        disparador: 'inicio_manual',
                      }),
                    'Negociación iniciada.',
                  )
                }
              >
                Iniciar negociación
              </button>
            ) : null}
            {operacion.fase === 'negociacion' ? (
              <>
                <button
                  className="boton secundario pequeno"
                  onClick={() => setModal('extender')}
                  disabled={operacion.extensiones >= 1}
                >
                  Extender 3 días
                </button>
                <button className="boton secundario pequeno" onClick={() => setModal('cambiar')}>
                  Cambiar stand
                </button>
                {operacion.stands.filter((s) => s.activo).length > 1 &&
                operacion.stands.some((s) => s.activo && s.paquete_id) ? (
                  <button className="boton secundario pequeno" onClick={() => setModal('parcial')}>
                    Cancelación parcial de paquete
                  </button>
                ) : null}
              </>
            ) : null}
            {activa ? (
              <button className="boton peligro pequeno" onClick={() => setModal('cancelar')}>
                Cancelar operación
              </button>
            ) : null}
            <button className="boton secundario pequeno" onClick={() => setModal('documento')}>
              Documentos
            </button>
          </div>
        </>
      )}

      {modal === 'pago' && operacion ? (
        <ModalRegistrarPago
          operacion={operacion}
          saldo={saldo}
          onCerrar={() => setModal(null)}
          onListado={(mensaje) => {
            setModal(null);
            setAviso(mensaje);
            cargar();
            props.onCambio(mensaje);
          }}
        />
      ) : null}

      {modal === 'extender' && operacion ? (
        <Modal titulo="Extender negociación (3 días, una sola vez)" onCerrar={() => setModal(null)}>
          <Campo etiqueta="Motivo">
            <input value={motivo} onChange={(e) => setMotivo(e.target.value)} maxLength={400} />
          </Campo>
          <div className="modal-acciones">
            <button className="boton secundario" onClick={() => setModal(null)}>
              Volver
            </button>
            <button
              className="boton"
              disabled={ocupado}
              onClick={() =>
                ejecutar(
                  () =>
                    api.post(
                      `/v1/operaciones/${operacion.id}/extender${motivo ? `?motivo=${encodeURIComponent(motivo)}` : ''}`,
                    ),
                  'Negociación extendida 3 días.',
                )
              }
            >
              Extender
            </button>
          </div>
        </Modal>
      ) : null}

      {modal === 'cancelar' && operacion ? (
        <Modal titulo={`Cancelar ${operacion.codigo}`} onCerrar={() => setModal(null)}>
          <Aviso tipo="info">
            Los stands vuelven a Disponible. Con pagos registrados, la cancelación es solo del
            Admin con devolución (docs/07, RF-45).
          </Aviso>
          <Campo etiqueta="Motivo*">
            <input value={motivo} onChange={(e) => setMotivo(e.target.value)} maxLength={400} />
          </Campo>
          <div className="modal-acciones">
            <button className="boton secundario" onClick={() => setModal(null)}>
              Volver
            </button>
            <button
              className="boton peligro"
              disabled={ocupado || !motivo.trim()}
              onClick={() =>
                ejecutar(
                  () => api.post(`/v1/operaciones/${operacion.id}/cancelar`, { motivo }),
                  'Operación cancelada; stands liberados.',
                )
              }
            >
              Cancelar operación
            </button>
          </div>
        </Modal>
      ) : null}

      {modal === 'cambiar' && operacion ? (
        <ModalCambiarStand
          operacion={operacion}
          onCerrar={() => setModal(null)}
          onListado={(mensaje) => {
            setModal(null);
            setAviso(mensaje);
            cargar();
            props.onCambio(mensaje);
          }}
        />
      ) : null}

      {modal === 'parcial' && operacion ? (
        <ModalCancelacionParcial
          operacion={operacion}
          onCerrar={() => setModal(null)}
          onListado={(mensaje) => {
            setModal(null);
            setAviso(mensaje);
            cargar();
            props.onCambio(mensaje);
          }}
        />
      ) : null}

      {modal === 'anular' && pagoObjetivo ? (
        <Modal titulo={`Anular pago n.º ${pagoObjetivo.numero}`} onCerrar={() => setModal(null)}>
          <Aviso tipo="info">
            Solo el Admin anula pagos, con motivo y auditoría (RF-45). El estado del stand se
            recalcula con los pagos válidos.
          </Aviso>
          <Campo etiqueta="Motivo*">
            <input value={motivo} onChange={(e) => setMotivo(e.target.value)} maxLength={400} />
          </Campo>
          <div className="modal-acciones">
            <button className="boton secundario" onClick={() => setModal(null)}>
              Volver
            </button>
            <button
              className="boton peligro"
              disabled={ocupado || !motivo.trim()}
              onClick={() =>
                ejecutar(
                  () => api.post(`/v1/admin/pagos/${pagoObjetivo.id}/anular`, { motivo }),
                  'Pago anulado; saldo recalculado.',
                )
              }
            >
              Anular pago
            </button>
          </div>
        </Modal>
      ) : null}

      {modal === 'devolucion' && pagoObjetivo ? (
        <ModalDevolucion
          pago={pagoObjetivo}
          onCerrar={() => setModal(null)}
          onListado={(mensaje) => {
            setModal(null);
            setAviso(mensaje);
            cargar();
            props.onCambio(mensaje);
          }}
        />
      ) : null}

      {modal === 'documento' && operacion ? (
        <ModalDocumentos
          operacion={operacion}
          onCerrar={() => setModal(null)}
          onListado={(mensaje) => {
            setAviso(mensaje);
          }}
        />
      ) : null}
    </Modal>
  );
}

function ModalRegistrarPago(props: {
  operacion: Operacion;
  saldo: Saldo | null;
  onCerrar: () => void;
  onListado: (mensaje: string) => void;
}) {
  const [cuentas, setCuentas] = useState<CuentaPago[]>([]);
  const [monto, setMonto] = useState('');
  const [moneda, setMoneda] = useState('USD');
  const [numeroTransaccion, setNumeroTransaccion] = useState('');
  const [cuentaPagoId, setCuentaPagoId] = useState('');
  const [formaPago, setFormaPago] = useState('');
  const [comprobante, setComprobante] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);
  const [qrVisible, setQrVisible] = useState<{ url: string; banco: string } | null>(null);

  useEffect(() => {
    api
      .get<CuentaPago[]>('/v1/cuentas')
      .then((lista) => setCuentas(lista.filter((c) => c.activa)))
      .catch(() => setCuentas([]));
  }, []);

  async function verQr(cuenta: CuentaPago) {
    if (!cuenta.imagen_qr) return;
    try {
      const blob = await descargarConSesion(`/v1/archivos/${cuenta.imagen_qr}`);
      setQrVisible({ url: URL.createObjectURL(blob), banco: cuenta.banco });
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  async function registrar() {
    setEnviando(true);
    setError(null);
    try {
      let comprobanteId: string | null = null;
      if (comprobante) {
        const formulario = new FormData();
        formulario.append('archivo', comprobante);
        const subido = await api.subir<{ id: string }>('/v1/archivos', formulario);
        comprobanteId = subido.id;
      }
      const pago = await api.post<Pago>(`/v1/operaciones/${props.operacion.id}/pagos`, {
        monto,
        moneda,
        numero_transaccion: numeroTransaccion,
        comprobante_id: comprobanteId,
        cuenta_pago_id: cuentaPagoId || null,
        forma_pago: formaPago || null,
      });
      props.onListado(
        `Pago n.º ${pago.numero} registrado por ${dinero(pago.monto_usd)}. ` +
          'La fase del stand se actualizó según lo pagado.',
      );
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setEnviando(false);
    }
  }

  const cuenta = cuentas.find((c) => c.id === cuentaPagoId);

  return (
    <Modal titulo={`Registrar pago · ${props.operacion.codigo}`} onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      {props.saldo ? (
        <Aviso tipo="info">
          Total {dinero(props.saldo.total)} · pagado {dinero(props.saldo.pagado)} · saldo{' '}
          <strong>{dinero(props.saldo.saldo)}</strong>. La primera cuota debe cubrir al menos el
          50 % (docs/07); con bolivianos se aplica el tipo de cambio del Admin y queda guardado en
          el pago (RF-49).
        </Aviso>
      ) : null}
      <div className="rejilla-2">
        <Campo etiqueta="Monto*">
          <input value={monto} onChange={(e) => setMonto(e.target.value)} inputMode="decimal" />
        </Campo>
        <Campo etiqueta="Moneda*">
          <select value={moneda} onChange={(e) => setMoneda(e.target.value)}>
            <option value="USD">USD</option>
            <option value="BOB">Bolivianos</option>
          </select>
        </Campo>
      </div>
      <Campo etiqueta="N.º de transacción o recibo*" ayuda="Obligatorio y sin repetidos (RF-46).">
        <input value={numeroTransaccion} onChange={(e) => setNumeroTransaccion(e.target.value)} maxLength={80} />
      </Campo>
      {props.operacion.forma_pago === null ? (
        <Campo etiqueta="Forma de pago de la venta*">
          <select value={formaPago} onChange={(e) => setFormaPago(e.target.value)}>
            <option value="">Elija…</option>
            <option value="2_cuotas">Cuotas</option>
            <option value="contado">Contado</option>
          </select>
        </Campo>
      ) : null}
      <Campo etiqueta="Cuenta de destino">
        <select value={cuentaPagoId} onChange={(e) => setCuentaPagoId(e.target.value)}>
          <option value="">Sin especificar</option>
          {cuentas.map((c) => (
            <option key={c.id} value={c.id}>
              {c.banco} · {c.numero} · {c.moneda}
            </option>
          ))}
        </select>
      </Campo>
      {cuenta ? (
        <Aviso tipo="info">
          Deposite a {cuenta.banco}, {cuenta.titular}, cuenta {cuenta.numero}.{' '}
          {cuenta.imagen_qr ? (
            <button className="boton secundario pequeno" onClick={() => verQr(cuenta)}>
              Ver QR
            </button>
          ) : null}
        </Aviso>
      ) : null}
      {qrVisible ? (
        <div style={{ textAlign: 'center' }}>
          <img className="qr-vista" src={qrVisible.url} alt={`QR ${qrVisible.banco}`} />
        </div>
      ) : null}
      <Campo etiqueta="Comprobante (PDF, JPG o PNG)*" ayuda="Obligatorio al registrar cada pago (docs/03 §4).">
        <input
          type="file"
          accept="application/pdf,image/jpeg,image/png"
          onChange={(e) => setComprobante(e.target.files?.[0] ?? null)}
        />
      </Campo>
      <div className="modal-acciones">
        <button className="boton secundario" onClick={props.onCerrar}>
          Cancelar
        </button>
        <button
          className="boton"
          onClick={registrar}
          disabled={enviando || !monto || !numeroTransaccion || !comprobante}
        >
          {enviando ? 'Registrando…' : 'Registrar pago'}
        </button>
      </div>
    </Modal>
  );
}

function ModalCambiarStand(props: {
  operacion: Operacion;
  onCerrar: () => void;
  onListado: (mensaje: string) => void;
}) {
  const [stands, setStands] = useState<Stand[]>([]);
  const [standActual, setStandActual] = useState('');
  const [standNuevo, setStandNuevo] = useState('');
  const [motivo, setMotivo] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  useEffect(() => {
    api
      .get<Stand[]>('/v1/stands')
      .then((lista) => setStands(lista.filter((s) => s.estado === 'disponible' && s.habilitado)))
      .catch(() => setStands([]));
  }, []);

  async function guardar() {
    setEnviando(true);
    setError(null);
    try {
      await api.post(`/v1/operaciones/${props.operacion.id}/cambiar-stand`, {
        stand_actual_id: standActual,
        stand_nuevo_id: standNuevo,
        motivo: motivo || null,
      });
      props.onListado('Stand cambiado con recálculo (RF-48).');
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Modal titulo="Cambiar stand" onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      <Campo etiqueta="Stand actual*">
        <select value={standActual} onChange={(e) => setStandActual(e.target.value)}>
          <option value="">Elija…</option>
          {props.operacion.stands
            .filter((s) => s.activo)
            .map((s) => (
              <option key={s.stand_id} value={s.stand_id}>
                {s.codigo}
              </option>
            ))}
        </select>
      </Campo>
      <Campo etiqueta="Stand nuevo (disponible)*">
        <select value={standNuevo} onChange={(e) => setStandNuevo(e.target.value)}>
          <option value="">Elija…</option>
          {stands.map((s) => (
            <option key={s.id} value={s.id}>
              {s.codigo} · {s.sector}
            </option>
          ))}
        </select>
      </Campo>
      <Campo etiqueta="Motivo">
        <input value={motivo} onChange={(e) => setMotivo(e.target.value)} maxLength={400} />
      </Campo>
      <div className="modal-acciones">
        <button className="boton secundario" onClick={props.onCerrar}>
          Cancelar
        </button>
        <button className="boton" onClick={guardar} disabled={enviando || !standActual || !standNuevo}>
          {enviando ? 'Cambiando…' : 'Cambiar stand'}
        </button>
      </div>
    </Modal>
  );
}

function ModalCancelacionParcial(props: {
  operacion: Operacion;
  onCerrar: () => void;
  onListado: (mensaje: string) => void;
}) {
  const activos = props.operacion.stands.filter((s) => s.activo);
  const [retirar, setRetirar] = useState<Record<string, boolean>>({});
  const [motivo, setMotivo] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);
  const [paquetesIndividuales, setPaquetesIndividuales] = useState<Paquete[]>([]);
  const [paqueteDestino, setPaqueteDestino] = useState('');

  useEffect(() => {
    api
      .get<Paquete[]>('/v1/paquetes')
      .then((lista) =>
        setPaquetesIndividuales(lista.filter((p) => p.activo && p.stands_incluidos === 1)),
      )
      .catch(() => setPaquetesIndividuales([]));
  }, []);

  // Si tras retirar queda un solo stand, la API exige el paquete destino (docs/07).
  const quedan = activos.length - Object.values(retirar).filter(Boolean).length;
  const exigePaqueteDestino = quedan === 1;

  async function guardar() {
    setEnviando(true);
    setError(null);
    try {
      await api.post(`/v1/operaciones/${props.operacion.id}/cancelar-parcial`, {
        stands_retirar: Object.entries(retirar)
          .filter(([, v]) => v)
          .map(([id]) => id),
        paquete_destino_id: exigePaqueteDestino ? paqueteDestino || null : null,
        motivo,
      });
      props.onListado('Cancelación parcial hecha; total recalculado (RF-48).');
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Modal titulo="Cancelación parcial" onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      <Aviso tipo="info">
        Cancelación parcial de un paquete (docs/07, RF-48): los stands restantes pasan al paquete
        de su cantidad (2: Platino; 1: Básico u Oro) y el total se recalcula. Los retirados
        vuelven a Disponible; con pagos registrados, solo el Admin.
      </Aviso>
      {activos.map((s) => (
        <label key={s.stand_id} style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
          <input
            type="checkbox"
            checked={retirar[s.stand_id] ?? false}
            onChange={(e) => setRetirar((p) => ({ ...p, [s.stand_id]: e.target.checked }))}
          />
          Retirar {s.codigo} ({dinero(s.precio_aplicado)})
        </label>
      ))}
      {exigePaqueteDestino ? (
        <Campo
          etiqueta="Paquete del stand restante*"
          ayuda="Con un solo stand restante se elige Básico u Oro (docs/07)."
        >
          <select value={paqueteDestino} onChange={(e) => setPaqueteDestino(e.target.value)}>
            <option value="">Elija el paquete…</option>
            {paquetesIndividuales.map((p) => (
              <option key={p.id} value={p.id}>
                {p.nombre} · {dinero(p.precio)}
              </option>
            ))}
          </select>
        </Campo>
      ) : null}
      <Campo etiqueta="Motivo*">
        <input value={motivo} onChange={(e) => setMotivo(e.target.value)} maxLength={400} />
      </Campo>
      <div className="modal-acciones">
        <button className="boton secundario" onClick={props.onCerrar}>
          Cancelar
        </button>
        <button
          className="boton peligro"
          onClick={guardar}
          disabled={
            enviando ||
            !motivo.trim() ||
            !Object.values(retirar).some(Boolean) ||
            (exigePaqueteDestino && !paqueteDestino)
          }
        >
          {enviando ? 'Aplicando…' : 'Aplicar cancelación parcial'}
        </button>
      </div>
    </Modal>
  );
}

function ModalDevolucion(props: {
  pago: Pago;
  onCerrar: () => void;
  onListado: (mensaje: string) => void;
}) {
  const [monto, setMonto] = useState('');
  const [motivo, setMotivo] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function guardar() {
    setEnviando(true);
    setError(null);
    try {
      await api.post(`/v1/admin/pagos/${props.pago.id}/devolucion`, { monto, motivo });
      props.onListado('Devolución registrada con motivo y auditoría (RF-45).');
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Modal titulo={`Registrar devolución · pago n.º ${props.pago.numero}`} onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      <Aviso tipo="info">Pago de {dinero(props.pago.monto_usd)}. La devolución no puede superar lo pagado.</Aviso>
      <Campo etiqueta="Monto a devolver (USD)*">
        <input value={monto} onChange={(e) => setMonto(e.target.value)} inputMode="decimal" />
      </Campo>
      <Campo etiqueta="Motivo*">
        <input value={motivo} onChange={(e) => setMotivo(e.target.value)} maxLength={400} />
      </Campo>
      <div className="modal-acciones">
        <button className="boton secundario" onClick={props.onCerrar}>
          Cancelar
        </button>
        <button className="boton peligro" onClick={guardar} disabled={enviando || !monto || !motivo.trim()}>
          {enviando ? 'Registrando…' : 'Registrar devolución'}
        </button>
      </div>
    </Modal>
  );
}

function ModalDocumentos(props: {
  operacion: Operacion;
  onCerrar: () => void;
  onListado: (mensaje: string) => void;
}) {
  // Generar propuesta o contrato desde una plantilla publicada; descargar y enviar.
  interface PlantillaPublicada {
    id: string;
    nombre: string;
    tipo: string;
    versiones: { id: string; numero: number; estado: string }[];
  }
  const [plantillas, setPlantillas] = useState<PlantillaPublicada[]>([]);
  const [documentos, setDocumentos] = useState<{ id: string; creado_en: string }[]>([]);
  const [plantillaVersionId, setPlantillaVersionId] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);
  const [documentoId, setDocumentoId] = useState<string | null>(null);

  const cargar = useCallback(async () => {
    try {
      const [lista, docs] = await Promise.all([
        api.get<PlantillaPublicada[]>('/v1/plantillas?solo_publicadas=true'),
        api.get<{ id: string; creado_en: string }[]>(
          `/v1/empresas/${props.operacion.empresa_id}/documentos`,
        ),
      ]);
      setPlantillas(lista.filter((p) => ['propuesta', 'contrato'].includes(p.tipo)));
      setDocumentos(docs);
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }, [props.operacion.empresa_id]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function generar() {
    setEnviando(true);
    setError(null);
    try {
      const documento = await api.post<{ id: string }>('/v1/documentos', {
        plantilla_version_id: plantillaVersionId,
        empresa_id: props.operacion.empresa_id,
        operacion_id: props.operacion.id,
      });
      setDocumentoId(documento.id);
      props.onListado('Documento generado desde la plantilla publicada.');
      cargar();
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setEnviando(false);
    }
  }

  async function descargar(id: string) {
    try {
      // La ruta devuelve el PDF directamente (Content-Disposition: attachment).
      const blob = await descargarConSesion(`/v1/documentos/${id}/archivo`);
      const url = URL.createObjectURL(blob);
      window.open(url, '_blank');
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  async function enviar(id: string) {
    try {
      const resultado = await api.post<{ estado: string }>(`/v1/documentos/${id}/enviar`, {});
      props.onListado(`Documento puesto en la cola de envíos (${resultado.estado}).`);
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  return (
    <Modal titulo="Documentos de la operación" onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      <Aviso tipo="info">
        Solo se generan documentos desde plantillas publicadas (docs/09). El envío usa el buzón de
        EMC y queda en el registro central de envíos.
      </Aviso>
      <Campo etiqueta="Generar desde plantilla publicada">
        <div className="fila-acciones">
          <select value={plantillaVersionId} onChange={(e) => setPlantillaVersionId(e.target.value)}>
            <option value="">Elija plantilla…</option>
            {plantillas.map((p) => {
              const publicada = p.versiones.find((v) => v.estado === 'publicada');
              return publicada ? (
                <option key={p.id} value={publicada.id}>
                  {p.nombre} ({p.tipo}) · v{publicada.numero}
                </option>
              ) : null;
            })}
          </select>
          <button className="boton pequeno" onClick={generar} disabled={enviando || !plantillaVersionId}>
            {enviando ? 'Generando…' : 'Generar PDF'}
          </button>
        </div>
      </Campo>
      {documentos.length === 0 ? (
        <p className="tenue">Esta empresa aún no tiene documentos.</p>
      ) : (
        <div className="tabla-envoltura" style={{ maxHeight: '10rem', overflowY: 'auto' }}>
          <table className="tabla">
            <thead>
              <tr>
                <th>Documento</th>
                <th>Fecha</th>
                <th>Acciones</th>
              </tr>
            </thead>
            <tbody>
              {documentos.map((d) => (
                <tr key={d.id}>
                  <td className="mono">{d.id.slice(0, 8)}</td>
                  <td>{fechaHora(d.creado_en)}</td>
                  <td>
                    <div className="fila-acciones">
                      <button className="boton secundario pequeno" onClick={() => descargar(d.id)}>
                        Ver PDF
                      </button>
                      <button className="boton secundario pequeno" onClick={() => enviar(d.id)}>
                        Enviar por correo
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {documentoId ? <Aviso tipo="exito">Último documento generado: {documentoId.slice(0, 8)}.</Aviso> : null}
      <div className="modal-acciones">
        <button className="boton secundario" onClick={props.onCerrar}>
          Cerrar
        </button>
      </div>
    </Modal>
  );
}
