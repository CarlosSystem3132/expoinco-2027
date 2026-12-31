// Plano e inventario (docs/03 §1): plano con los cinco estados, filtros, detalle con
// historial, alta de stands, carga de los 52 de una vez e inhabilitar/habilitar.
// Criterio de aceptación de W1: «El Admin carga los 52 stands y crea ejecutivos».
import { useCallback, useEffect, useMemo, useState } from 'react';
import { api } from '../../lib/panel/api';
import PanelShell from './PanelShell';
import MapaPlano, { type StandMapa } from './MapaPlano';
import { Aviso, Campo, Cargando, Insignia, Modal, dinero, fechaHora, mensajeDeError } from './ui';

interface Stand {
  id: string;
  codigo: string;
  numero: number;
  sector: string;
  ubicacion: string | null;
  area: string;
  precio_m2: string;
  precio_fijo: string | null;
  estado: 'disponible' | 'bloqueado' | 'negociacion' | 'reservado' | 'vendido';
  habilitado: boolean;
  version: number;
  notas: string | null;
}

const ESTADOS: Record<Stand['estado'], string> = {
  disponible: 'Disponible',
  bloqueado: 'Bloqueado',
  negociacion: 'En negociación',
  reservado: 'Reservado',
  vendido: 'Vendido',
};

interface Historial {
  stand: Stand;
  operaciones: {
    codigo: string;
    fase: string;
    empresa: string;
    ejecutivo: string;
    precio: string;
    paquete: string | null;
    fecha: string;
  }[];
}

export default function IslaInventario() {
  const [stands, setStands] = useState<Stand[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);
  const [filtroSector, setFiltroSector] = useState('');
  const [filtroEstado, setFiltroEstado] = useState('');
  const [seleccionado, setSeleccionado] = useState<Stand | null>(null);
  const [historial, setHistorial] = useState<Historial | null>(null);
  const [modal, setModal] = useState<'crear' | 'editar' | 'habilitar' | 'lote' | null>(null);

  const cargar = useCallback(async () => {
    try {
      setStands(await api.get<Stand[]>('/v1/stands'));
      setError(null);
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  const sectores = useMemo(
    () => [...new Set((stands ?? []).map((s) => s.sector))].sort(),
    [stands],
  );

  const visibles = useMemo(
    () =>
      (stands ?? []).filter(
        (s) =>
          (!filtroSector || s.sector === filtroSector) &&
          (!filtroEstado || (filtroEstado === 'inhabilitado' ? !s.habilitado : s.estado === filtroEstado)),
      ),
    [stands, filtroSector, filtroEstado],
  );

  const resumen = useMemo(() => {
    const cuenta: Record<string, number> = { disponible: 0, bloqueado: 0, negociacion: 0, reservado: 0, vendido: 0 };
    for (const s of stands ?? []) cuenta[s.estado] += 1;
    return cuenta;
  }, [stands]);

  async function verHistorial(stand: Stand) {
    try {
      setHistorial(await api.get<Historial>(`/v1/admin/stands/${stand.id}/historial`));
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  return (
    <PanelShell activo="/panel/inventario">
      <div className="encabezado-pagina">
        <h1>Plano e inventario</h1>
        <div className="fila-acciones">
          <button className="boton secundario" onClick={() => setModal('lote')}>
            Cargar 52 stands
          </button>
          <button className="boton" onClick={() => setModal('crear')}>
            Crear stand
          </button>
        </div>
      </div>

      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      {exito ? <Aviso tipo="exito">{exito}</Aviso> : null}

      <div className="tarjeta">
        <div className="rejilla" style={{ marginBottom: '1rem' }}>
          {(['disponible', 'bloqueado', 'negociacion', 'reservado', 'vendido'] as const).map((e) => (
            <div key={e}>
              <div className="tenue">{ESTADOS[e]}</div>
              <div style={{ fontSize: '1.4rem', fontWeight: 700 }}>{resumen[e]}</div>
            </div>
          ))}
        </div>
        <div className="leyenda">
          <span className="l-disponible">Disponible</span>
          <span className="l-bloqueado">Bloqueado</span>
          <span className="l-negociacion">En negociación</span>
          <span className="l-reservado">Reservado</span>
          <span className="l-vendido">Vendido</span>
          <span className="l-inhabilitado">Inhabilitado</span>
        </div>
        <div className="fila-acciones" style={{ marginBottom: '1rem' }}>
          <select value={filtroSector} onChange={(e) => setFiltroSector(e.target.value)}>
            <option value="">Todos los sectores</option>
            {sectores.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
          <select value={filtroEstado} onChange={(e) => setFiltroEstado(e.target.value)}>
            <option value="">Todos los estados</option>
            {Object.entries(ESTADOS).map(([clave, nombre]) => (
              <option key={clave} value={clave}>
                {nombre}
              </option>
            ))}
            <option value="inhabilitado">Inhabilitados</option>
          </select>
          <span className="tenue">{visibles.length} stands a la vista</span>
        </div>

        {stands === null ? (
          <Cargando />
        ) : (
          <MapaPlano
            stands={(stands ?? []).map(
              (s): StandMapa => ({
                id: s.id,
                codigo: s.codigo,
                numero: s.numero,
                sector: s.sector,
                precio: Number(s.precio_fijo ?? Number(s.area) * Number(s.precio_m2)),
                estado: s.estado,
                habilitado: s.habilitado,
              }),
            )}
            modo="detalle"
            resaltado={seleccionado?.id ?? null}
            filtroEstado={filtroEstado}
            filtroSector={filtroSector}
            onClickStand={(mapa) => {
              const completo = (stands ?? []).find((s) => s.id === mapa.id) ?? null;
              setSeleccionado(completo);
              setHistorial(null);
            }}
          />
        )}
      </div>

      {seleccionado ? (
        <div className="tarjeta">
          <div className="encabezado-pagina">
            <h2>
              Stand {seleccionado.codigo} · {seleccionado.sector}
            </h2>
            <div className="fila-acciones">
              <button className="boton secundario pequeno" onClick={() => verHistorial(seleccionado)}>
                Historial
              </button>
              <button className="boton secundario pequeno" onClick={() => setModal('editar')}>
                Editar
              </button>
              <button className="boton secundario pequeno" onClick={() => setModal('habilitar')}>
                {seleccionado.habilitado ? 'Inhabilitar' : 'Habilitar'}
              </button>
            </div>
          </div>
          <div className="rejilla">
            <div>
              <div className="tenue">Estado</div>
              <Insignia
                color={
                  seleccionado.estado === 'vendido'
                    ? 'roja'
                    : seleccionado.estado === 'disponible'
                      ? 'verde'
                      : 'dorada'
                }
              >
                {ESTADOS[seleccionado.estado]}
              </Insignia>{' '}
              {!seleccionado.habilitado ? <Insignia color="gris">Inhabilitado</Insignia> : null}
            </div>
            <div>
              <div className="tenue">Ubicación</div>
              {seleccionado.ubicacion ?? '—'}
            </div>
            <div>
              <div className="tenue">Área</div>
              {seleccionado.area} m²
            </div>
            <div>
              <div className="tenue">Precio por m²</div>
              {dinero(seleccionado.precio_m2)}
            </div>
            <div>
              <div className="tenue">Precio fijo</div>
              {seleccionado.precio_fijo ? dinero(seleccionado.precio_fijo) : 'No aplica'}
            </div>
            <div>
              <div className="tenue">Notas</div>
              {seleccionado.notas ?? '—'}
            </div>
          </div>
          {historial ? (
            <div style={{ marginTop: '1rem' }}>
              <h3>Historial del stand</h3>
              {historial.operaciones.length === 0 ? (
                <p className="tenue">Sin operaciones registradas.</p>
              ) : (
                <div className="tabla-envoltura">
                  <table className="tabla">
                    <thead>
                      <tr>
                        <th>Operación</th>
                        <th>Fase</th>
                        <th>Empresa</th>
                        <th>Ejecutivo</th>
                        <th>Precio</th>
                        <th>Paquete</th>
                        <th>Fecha</th>
                      </tr>
                    </thead>
                    <tbody>
                      {historial.operaciones.map((o) => (
                        <tr key={o.codigo}>
                          <td className="mono">{o.codigo}</td>
                          <td>{o.fase}</td>
                          <td>{o.empresa}</td>
                          <td>{o.ejecutivo}</td>
                          <td>{dinero(o.precio)}</td>
                          <td>{o.paquete ?? '—'}</td>
                          <td>{fechaHora(o.fecha)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          ) : null}
        </div>
      ) : null}

      {modal === 'crear' || modal === 'editar' ? (
        <ModalStand
          stand={modal === 'editar' ? seleccionado : null}
          onCerrar={() => setModal(null)}
          onListado={(mensaje) => {
            setModal(null);
            setExito(mensaje);
            cargar();
          }}
        />
      ) : null}

      {modal === 'habilitar' && seleccionado ? (
        <ModalHabilitacion
          stand={seleccionado}
          onCerrar={() => setModal(null)}
          onListado={(mensaje) => {
            setModal(null);
            setExito(mensaje);
            setSeleccionado(null);
            cargar();
          }}
        />
      ) : null}

      {modal === 'lote' ? (
        <ModalLote
          existentes={stands?.length ?? 0}
          onCerrar={() => setModal(null)}
          onListado={(mensaje) => {
            setModal(null);
            setExito(mensaje);
            cargar();
          }}
        />
      ) : null}
    </PanelShell>
  );
}

function ModalStand(props: {
  stand: Stand | null;
  onCerrar: () => void;
  onListado: (mensaje: string) => void;
}) {
  const editando = props.stand !== null;
  const [codigo, setCodigo] = useState(props.stand?.codigo ?? '');
  const [numero, setNumero] = useState(String(props.stand?.numero ?? ''));
  const [sector, setSector] = useState(props.stand?.sector ?? '');
  const [ubicacion, setUbicacion] = useState(props.stand?.ubicacion ?? '');
  const [area, setArea] = useState(props.stand?.area ?? '9.00');
  const [precioM2, setPrecioM2] = useState(props.stand?.precio_m2 ?? '98.00');
  const [precioFijo, setPrecioFijo] = useState(props.stand?.precio_fijo ?? '');
  const [notas, setNotas] = useState(props.stand?.notas ?? '');
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function guardar() {
    setEnviando(true);
    setError(null);
    try {
      if (editando && props.stand) {
        await api.patch(`/v1/admin/stands/${props.stand.id}`, {
          sector,
          ubicacion: ubicacion || null,
          area,
          precio_m2: precioM2,
          precio_fijo: precioFijo || null,
          notas: notas || null,
          version: props.stand.version,
        });
        props.onListado(`Stand ${props.stand.codigo} actualizado.`);
      } else {
        await api.post('/v1/admin/stands', {
          codigo,
          numero: Number(numero),
          sector,
          ubicacion: ubicacion || null,
          area,
          precio_m2: precioM2,
          precio_fijo: precioFijo || null,
          notas: notas || null,
        });
        props.onListado(`Stand ${codigo} creado.`);
      }
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Modal titulo={editando ? `Editar stand ${props.stand?.codigo}` : 'Crear stand'} onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      {!editando ? (
        <div className="rejilla-2">
          <Campo etiqueta="Código*">
            <input value={codigo} onChange={(e) => setCodigo(e.target.value)} placeholder="S53" maxLength={20} />
          </Campo>
          <Campo etiqueta="Número*">
            <input type="number" min={1} value={numero} onChange={(e) => setNumero(e.target.value)} />
          </Campo>
        </div>
      ) : null}
      <Campo etiqueta="Sector*">
        <input value={sector} onChange={(e) => setSector(e.target.value)} />
      </Campo>
      <Campo etiqueta="Ubicación">
        <input value={ubicacion} onChange={(e) => setUbicacion(e.target.value)} />
      </Campo>
      <div className="rejilla-2">
        <Campo etiqueta="Área (m²)*">
          <input value={area} onChange={(e) => setArea(e.target.value)} inputMode="decimal" />
        </Campo>
        <Campo etiqueta="Precio por m² (USD)*">
          <input value={precioM2} onChange={(e) => setPrecioM2(e.target.value)} inputMode="decimal" />
        </Campo>
      </div>
      <Campo etiqueta="Precio fijo (opcional)" ayuda="Si existe, reemplaza área × precio por m².">
        <input value={precioFijo} onChange={(e) => setPrecioFijo(e.target.value)} inputMode="decimal" />
      </Campo>
      <Campo etiqueta="Notas">
        <textarea value={notas} onChange={(e) => setNotas(e.target.value)} rows={2} />
      </Campo>
      <div className="modal-acciones">
        <button className="boton secundario" onClick={props.onCerrar}>
          Cancelar
        </button>
        <button className="boton" onClick={guardar} disabled={enviando}>
          {enviando ? 'Guardando…' : 'Guardar'}
        </button>
      </div>
    </Modal>
  );
}

function ModalHabilitacion(props: {
  stand: Stand;
  onCerrar: () => void;
  onListado: (mensaje: string) => void;
}) {
  const [motivo, setMotivo] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);
  const inhabilitando = props.stand.habilitado;

  async function guardar() {
    setEnviando(true);
    setError(null);
    try {
      await api.patch(`/v1/admin/stands/${props.stand.id}/habilitacion`, {
        habilitado: !inhabilitando,
        motivo: motivo || null,
      });
      props.onListado(
        `Stand ${props.stand.codigo} ${inhabilitando ? 'inhabilitado' : 'habilitado'}.`,
      );
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Modal
      titulo={`${inhabilitando ? 'Inhabilitar' : 'Habilitar'} stand ${props.stand.codigo}`}
      onCerrar={props.onCerrar}
    >
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      {inhabilitando ? (
        <Aviso tipo="info">
          Solo se puede inhabilitar un stand Disponible (docs/07). El motivo queda en la auditoría.
        </Aviso>
      ) : null}
      <Campo etiqueta="Motivo">
        <input value={motivo} onChange={(e) => setMotivo(e.target.value)} maxLength={400} />
      </Campo>
      <div className="modal-acciones">
        <button className="boton secundario" onClick={props.onCerrar}>
          Cancelar
        </button>
        <button className="boton" onClick={guardar} disabled={enviando}>
          {enviando ? 'Guardando…' : inhabilitando ? 'Inhabilitar' : 'Habilitar'}
        </button>
      </div>
    </Modal>
  );
}

function ModalLote(props: {
  existentes: number;
  onCerrar: () => void;
  onListado: (mensaje: string) => void;
}) {
  const [precioM2, setPrecioM2] = useState('98.00');
  const [area, setArea] = useState('9.00');
  const [sectoresTexto, setSectoresTexto] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function cargarLote() {
    setEnviando(true);
    setError(null);
    try {
      const sectores = sectoresTexto
        .split('\n')
        .map((linea) => linea.trim())
        .filter(Boolean);
      const lista =
        sectores.length > 0
          ? sectores
          : Array.from({ length: 13 }, (_, i) => `Sector ${i + 1}`);
      const porSector = Math.ceil(52 / lista.length);
      const nuevos: { codigo: string; numero: number; sector: string; area: string; precio_m2: string }[] = [];
      let numero = 1;
      for (const sector of lista) {
        for (let i = 0; i < porSector && numero <= 52; i += 1) {
          nuevos.push({
            codigo: `S${String(numero).padStart(2, '0')}`,
            numero,
            sector,
            area,
            precio_m2: precioM2,
          });
          numero += 1;
        }
      }
      const resultado = await api.post<{ creados: number; omitidos: number }>(
        '/v1/admin/stands/lote',
        { precio_m2: precioM2, area, stands: nuevos },
      );
      props.onListado(
        `Carga completada: ${resultado.creados} stands creados, ${resultado.omitidos} omitidos por existir.`,
      );
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Modal titulo="Cargar los 52 stands" onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      <Aviso tipo="info">
        Alta de los 52 stands de 9 m² de una sola vez (criterio de W1). Los códigos que ya
        existen se omiten: repetir la carga no duplica nada. Actualmente hay {props.existentes}{' '}
        stands.
      </Aviso>
      <div className="rejilla-2">
        <Campo etiqueta="Área (m²)">
          <input value={area} onChange={(e) => setArea(e.target.value)} inputMode="decimal" />
        </Campo>
        <Campo etiqueta="Precio por m² (USD)">
          <input value={precioM2} onChange={(e) => setPrecioM2(e.target.value)} inputMode="decimal" />
        </Campo>
      </div>
      <Campo
        etiqueta="Sectores (uno por línea, opcional)"
        ayuda="Si se deja vacío se crean 13 sectores de 4 stands, numerados S01 a S52."
      >
        <textarea value={sectoresTexto} onChange={(e) => setSectoresTexto(e.target.value)} rows={4} />
      </Campo>
      <div className="modal-acciones">
        <button className="boton secundario" onClick={props.onCerrar}>
          Cancelar
        </button>
        <button className="boton" onClick={cargarLote} disabled={enviando}>
          {enviando ? 'Cargando…' : 'Cargar 52 stands'}
        </button>
      </div>
    </Modal>
  );
}
