// Plano en vivo y reserva web (docs/03 §2, docs/05 §1, RF-13, RF-14, RF-51). El mapa SVG y
// los estilos son los del sitio existente; los estados y precios llegan de /v1/public.
// Flujo: selección por stand (Básico u Oro, sin máximo) o por paquete (Oro 1, Platino 2,
// Diamante 3) → «Continuar reserva» → retención de 10 minutos → formulario → confirmación
// con código, constancia y wa.me del ejecutivo asignado.
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type { KeyboardEvent, MouseEvent } from 'react';
import {
  apiPublica,
  dinero,
  tokenDeSesion,
  ErrorPublico,
  type PaquetePublico,
  type RespuestaReserva,
  type StandPublico,
} from '../lib/api';
import '../styles/w4.css';
import TurnstileWidget from './TurnstileWidget';

// Coordenadas del plano oficial del Polideportivo (las del sitio existente).
const STAND_COORDS: Record<number, { x: number; y: number; tx: number; ty: number }> = {
  1: { x: 434, y: 292, tx: 451, ty: 304 }, 2: { x: 434, y: 264, tx: 451, ty: 276 },
  3: { x: 434, y: 236, tx: 451, ty: 248 }, 4: { x: 343, y: 168, tx: 360, ty: 180 },
  5: { x: 304, y: 168, tx: 321, ty: 180 }, 6: { x: 212, y: 236, tx: 229, ty: 248 },
  7: { x: 212, y: 264, tx: 229, ty: 276 }, 8: { x: 212, y: 292, tx: 229, ty: 304 },
  9: { x: 212, y: 372, tx: 229, ty: 384 }, 10: { x: 212, y: 400, tx: 229, ty: 412 },
  11: { x: 212, y: 428, tx: 229, ty: 440 }, 12: { x: 304, y: 496, tx: 321, ty: 508 },
  13: { x: 343, y: 496, tx: 360, ty: 508 }, 14: { x: 434, y: 428, tx: 451, ty: 440 },
  15: { x: 434, y: 400, tx: 451, ty: 412 }, 16: { x: 434, y: 372, tx: 451, ty: 384 },
  17: { x: 382, y: 456, tx: 399, ty: 468 }, 18: { x: 382, y: 428, tx: 399, ty: 440 },
  19: { x: 382, y: 400, tx: 399, ty: 412 }, 20: { x: 382, y: 372, tx: 399, ty: 384 },
  21: { x: 382, y: 344, tx: 399, ty: 356 }, 22: { x: 382, y: 292, tx: 399, ty: 304 },
  23: { x: 382, y: 264, tx: 399, ty: 276 }, 24: { x: 382, y: 236, tx: 399, ty: 248 },
  25: { x: 382, y: 208, tx: 399, ty: 220 }, 26: { x: 343, y: 456, tx: 360, ty: 468 },
  27: { x: 343, y: 428, tx: 360, ty: 440 }, 28: { x: 343, y: 400, tx: 360, ty: 412 },
  29: { x: 343, y: 372, tx: 360, ty: 384 }, 30: { x: 343, y: 344, tx: 360, ty: 356 },
  31: { x: 343, y: 292, tx: 360, ty: 304 }, 32: { x: 343, y: 264, tx: 360, ty: 276 },
  33: { x: 343, y: 236, tx: 360, ty: 248 }, 34: { x: 343, y: 208, tx: 360, ty: 220 },
  35: { x: 304, y: 456, tx: 321, ty: 468 }, 36: { x: 304, y: 428, tx: 321, ty: 440 },
  37: { x: 304, y: 400, tx: 321, ty: 412 }, 38: { x: 304, y: 372, tx: 321, ty: 384 },
  39: { x: 304, y: 344, tx: 321, ty: 356 }, 40: { x: 304, y: 292, tx: 321, ty: 304 },
  41: { x: 304, y: 264, tx: 321, ty: 276 }, 42: { x: 304, y: 236, tx: 321, ty: 248 },
  43: { x: 304, y: 208, tx: 321, ty: 220 }, 44: { x: 265, y: 456, tx: 282, ty: 468 },
  45: { x: 265, y: 428, tx: 282, ty: 440 }, 46: { x: 265, y: 400, tx: 282, ty: 412 },
  47: { x: 265, y: 372, tx: 282, ty: 384 }, 48: { x: 265, y: 344, tx: 282, ty: 356 },
  49: { x: 265, y: 292, tx: 282, ty: 304 }, 50: { x: 265, y: 264, tx: 282, ty: 276 },
  51: { x: 265, y: 236, tx: 282, ty: 248 }, 52: { x: 265, y: 208, tx: 282, ty: 220 },
};

const ESTADO_VISIBLE: Record<string, string> = {
  disponible: 'Disponible',
  reservado: 'Reservado',
  vendido: 'Vendido',
  inhabilitado: 'No disponible',
};

type Modo = 'stands' | 'paquete';

export default function InteractivePlano() {
  const [stands, setStands] = useState<StandPublico[] | null>(null);
  const [paquetes, setPaquetes] = useState<PaquetePublico[]>([]);
  const [errorCarga, setErrorCarga] = useState<string | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);

  const [modo, setModo] = useState<Modo>('stands');
  const [paqueteElegido, setPaqueteElegido] = useState<string>(''); // id del paquete (modo paquete)
  const [seleccion, setSeleccion] = useState<Record<string, string>>({}); // stand_id -> paquete_id ('' = Básico)
  const [filter, setFilter] = useState<'all' | 'disponibles' | 'reservados' | 'vendidos'>('all');
  const [tooltip, setTooltip] = useState({ show: false, x: 0, y: 0, text: '' });
  const containerRef = useRef<HTMLDivElement>(null);

  // Flujo de reserva
  const [retencion, setRetencion] = useState<{ venceEn: number; minutos: number } | null>(null);
  const [formAbierto, setFormAbierto] = useState(false);
  const [resultado, setResultado] = useState<RespuestaReserva | null>(null);
  const [ocupado, setOcupado] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const cargar = useCallback(async () => {
    try {
      const [listaStands, listaPaquetes] = await Promise.all([
        apiPublica.stands(),
        apiPublica.paquetes(),
      ]);
      setStands(listaStands);
      setPaquetes(listaPaquetes);
      setErrorCarga(null);
    } catch {
      // Sin API el plano no afirma disponibilidad (RNF-06 espíritu, docs/07).
      setErrorCarga(
        'No pudimos cargar el plano en vivo en este momento. Intenta de nuevo en unos minutos.',
      );
    }
  }, []);

  useEffect(() => {
    cargar();
    // El sitio refresca el plano cada 60 s: los estados son los del panel (RF-13).
    const timer = window.setInterval(cargar, 60_000);
    return () => window.clearInterval(timer);
  }, [cargar]);

  // Las tarjetas de paquetes del sitio pueden preseleccionar un paquete (evento de PackagesLive).
  useEffect(() => {
    const oyente = (evento: Event) => {
      const detalle = (evento as CustomEvent<{ nombre: string }>).detail;
      const paquete = paquetes.find(
        (p) => p.nombre.toLowerCase() === detalle.nombre.toLowerCase(),
      );
      if (paquete) {
        setModo('paquete');
        setPaqueteElegido(paquete.id);
        setSeleccion({});
      }
    };
    window.addEventListener('expoinco:elegir-paquete', oyente);
    return () => window.removeEventListener('expoinco:elegir-paquete', oyente);
  }, [paquetes]);

  const porNumero = useMemo(() => {
    const mapa = new Map<number, StandPublico>();
    for (const stand of stands ?? []) mapa.set(stand.numero, stand);
    return mapa;
  }, [stands]);

  const disponibles = (stands ?? []).filter((s) => s.estado_web === 'disponible');
  // docs/07 «Estados del stand»: en la web, Reservado son los tres estados intermedios
  // (Bloqueado, En negociación, Reservado) y Vendido se muestra aparte.
  const reservados = (stands ?? []).filter(
    (s) => s.estado_web !== 'disponible' && s.estado_web !== 'vendido',
  );
  const vendidos = (stands ?? []).filter((s) => s.estado_web === 'vendido');

  const paquetePorId = useCallback(
    (id: string) => paquetes.find((p) => p.id === id) ?? null,
    [paquetes],
  );
  const paqueteOro = useMemo(
    () => paquetes.find((p) => p.nombre.toLowerCase() === 'oro') ?? null,
    [paquetes],
  );

  // Precio de una línea: Oro (u otro individual) reemplaza el precio del stand; Básico es
  // la tarifa del stand (docs/07, docs/11 §6).
  const precioDeLinea = useCallback(
    (stand: StandPublico, paqueteId: string): number => {
      const paquete = paqueteId ? paquetePorId(paqueteId) : null;
      if (paquete) return Number(paquete.precio);
      return stand.precio_fijo ? Number(stand.precio_fijo) : Number(stand.area) * Number(stand.precio_m2);
    },
    [paquetePorId],
  );

  const total = useMemo(() => {
    if (modo === 'paquete' && paqueteElegido) {
      const paquete = paquetePorId(paqueteElegido);
      return paquete ? Number(paquete.precio) : 0;
    }
    return Object.entries(seleccion).reduce((suma, [standId, paqueteId]) => {
      const stand = (stands ?? []).find((s) => s.id === standId);
      return stand ? suma + precioDeLinea(stand, paqueteId) : suma;
    }, 0);
  }, [modo, paqueteElegido, seleccion, stands, paquetePorId, precioDeLinea]);

  const standsRequeridos = useMemo(() => {
    if (modo !== 'paquete' || !paqueteElegido) return null;
    return paquetePorId(paqueteElegido)?.stands_incluidos ?? null;
  }, [modo, paqueteElegido, paquetePorId]);

  function puedeElegir(stand: StandPublico): boolean {
    return stand.estado_web === 'disponible' && !retencion && !resultado;
  }

  function alternarStand(stand: StandPublico) {
    if (!puedeElegir(stand)) return;
    setAviso(null);
    setSeleccion((previa) => {
      const copia = { ...previa };
      if (stand.id in copia) {
        delete copia[stand.id];
        return copia;
      }
      if (modo === 'paquete' && standsRequeridos !== null) {
        // Por paquete: exactamente la cantidad de stands del paquete (docs/05 §1).
        if (Object.keys(copia).length >= standsRequeridos) {
          setAviso(`El paquete incluye ${standsRequeridos} stands: quita uno para cambiarlo.`);
          return copia;
        }
        copia[stand.id] = '';
        return copia;
      }
      // Por stand: sin máximo; Básico por defecto (docs/05 §1).
      copia[stand.id] = '';
      return copia;
    });
  }

  const seleccionValida = useMemo(() => {
    const cantidad = Object.keys(seleccion).length;
    if (cantidad === 0) return false;
    if (modo === 'paquete') return standsRequeridos !== null && cantidad === standsRequeridos;
    return true;
  }, [seleccion, modo, standsRequeridos]);

  async function continuarReserva() {
    if (!stands || !seleccionValida) return;
    setOcupado(true);
    setError(null);
    setAviso(null);
    try {
      const ids = Object.keys(seleccion);
      const respuesta = await apiPublica.retener(ids, tokenDeSesion());
      setRetencion({ venceEn: new Date(respuesta.vence_en).getTime(), minutos: respuesta.minutos });
      setFormAbierto(true);
      cargar();
    } catch (e) {
      if (e instanceof ErrorPublico) {
        setError(e.message);
        if (e.codigo === 'stand_reservado') {
          setSeleccion({});
          cargar();
        }
      } else {
        setError('No se pudo iniciar la reserva. Intenta de nuevo.');
      }
    } finally {
      setOcupado(false);
    }
  }

  async function cancelarReserva() {
    // «Cancelar» libera los stands de inmediato (docs/05 §1.4).
    try {
      if (retencion) await apiPublica.liberarRetencion(tokenDeSesion());
    } catch {
      // La retención vence sola; no hay nada más que hacer.
    }
    setRetencion(null);
    setFormAbierto(false);
    setSeleccion({});
    cargar();
  }

  // Cuenta regresiva de la retención; al vencer se libera y se cierra el formulario.
  const [restante, setRestante] = useState<string>('');
  useEffect(() => {
    if (!retencion) return;
    const tick = () => {
      const falta = retencion.venceEn - Date.now();
      if (falta <= 0) {
        setRetencion(null);
        setFormAbierto(false);
        setSeleccion({});
        setAviso('La retención venció y los stands quedaron libres. Puedes volver a intentarlo.');
        cargar();
        return;
      }
      const minutos = Math.floor(falta / 60_000);
      const segundos = Math.floor((falta % 60_000) / 1000);
      setRestante(`${minutos}:${String(segundos).padStart(2, '0')}`);
    };
    tick();
    const timer = window.setInterval(tick, 1000);
    return () => window.clearInterval(timer);
  }, [retencion, cargar]);

  async function confirmar(datos: DatosFormulario) {
    if (!stands) return;
    setOcupado(true);
    setError(null);
    try {
      const lineas = Object.entries(seleccion).map(([standId, paqueteDeStand]) => ({
        stand_id: standId,
        paquete_id:
          modo === 'paquete' && paqueteElegido ? paqueteElegido : paqueteDeStand || null,
      }));
      const respuesta = await apiPublica.confirmarReserva({
        ...datos,
        stands: lineas,
        token_sesion: tokenDeSesion(),
      });
      setResultado(respuesta);
      setFormAbierto(false);
      setRetencion(null);
      setSeleccion({});
      cargar();
    } catch (e) {
      setError(e instanceof ErrorPublico ? e.message : 'No se pudo confirmar la reserva.');
    } finally {
      setOcupado(false);
    }
  }

  const handleMapClick = (e: MouseEvent<HTMLDivElement>) => {
    const target = (e.target as HTMLElement).closest('.stand-node');
    if (target) {
      const numero = parseInt(target.getAttribute('data-id') || '', 10);
      const stand = porNumero.get(numero);
      if (stand) alternarStand(stand);
    }
  };

  const handleStandKeyDown = (e: KeyboardEvent<SVGGElement>, numero: number) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      const stand = porNumero.get(numero);
      if (stand) alternarStand(stand);
    }
  };

  const handleMouseMove = (e: MouseEvent<HTMLDivElement>) => {
    const target = (e.target as HTMLElement).closest('.stand-node');
    if (!target || !containerRef.current) {
      setTooltip((prev) => ({ ...prev, show: false }));
      return;
    }
    const numero = parseInt(target.getAttribute('data-id') || '', 10);
    const stand = porNumero.get(numero);
    if (!stand) return;
    const rect = containerRef.current.getBoundingClientRect();
    const precio = stand.precio_fijo
      ? Number(stand.precio_fijo)
      : Number(stand.area) * Number(stand.precio_m2);
    setTooltip({
      show: true,
      x: e.clientX - rect.left,
      y: e.clientY - rect.top,
      text: `STAND ${stand.codigo} · ${ESTADO_VISIBLE[stand.estado_web]} · ${dinero(precio)}`,
    });
  };

  const seleccionadoActual = useMemo(() => {
    const ids = Object.keys(seleccion);
    if (ids.length !== 1) return null;
    return (stands ?? []).find((s) => s.id === ids[0]) ?? null;
  }, [seleccion, stands]);

  return (
    <section className="plan" id="plano">
      <div className="wrap">
        <div className="section-head">
          <span className="section-tag">Plano del pabellón</span>
          <h2>Elige tu ubicación</h2>
          <p>
            Plano oficial del Polideportivo Héroes de Octubre en vivo. Haz clic sobre los stands
            disponibles para reservarlos: el estado se actualiza con cada reserva confirmada.
          </p>
        </div>

        {errorCarga ? <div className="w4-aviso error">{errorCarga}</div> : null}
        {aviso ? <div className="w4-aviso">{aviso}</div> : null}

        <div className="plan-layout">
          <div className="arena-frame">
            <div className="venue-tag">
              <div className="venue-info-left">
                <strong>Polideportivo Héroes de Octubre</strong>
                <span>El Alto · Capacidad {stands?.length ?? 52} Stands</span>
              </div>
              <div className="stands-filter-btns">
                <button
                  type="button"
                  className={`btn-filter-stand ${filter === 'all' ? 'active' : ''}`}
                  onClick={() => setFilter('all')}
                >
                  Todos ({stands?.length ?? '…'})
                </button>
                <button
                  type="button"
                  className={`btn-filter-stand ${filter === 'disponibles' ? 'active' : ''}`}
                  onClick={() => setFilter('disponibles')}
                >
                  Disponibles ({stands ? disponibles.length : '…'})
                </button>
                <button
                  type="button"
                  className={`btn-filter-stand ${filter === 'reservados' ? 'active' : ''}`}
                  onClick={() => setFilter('reservados')}
                >
                  Reservados ({stands ? reservados.length : '…'})
                </button>
                <button
                  type="button"
                  className={`btn-filter-stand ${filter === 'vendidos' ? 'active' : ''}`}
                  onClick={() => setFilter('vendidos')}
                >
                  Vendidos ({stands ? vendidos.length : '…'})
                </button>
              </div>
            </div>

            <div
              className="arena-svg-container"
              ref={containerRef}
              onClick={handleMapClick}
              onMouseMove={handleMouseMove}
              onMouseLeave={() => setTooltip((prev) => ({ ...prev, show: false }))}
            >
              {tooltip.show && (
                <div
                  className="stand-hover-tooltip"
                  style={{ display: 'block', left: `${tooltip.x}px`, top: `${tooltip.y}px` }}
                >
                  {tooltip.text}
                </div>
              )}

              <svg
                className="arena-map-svg"
                viewBox="90 60 500 520"
                xmlns="http://www.w3.org/2000/svg"
                role="group"
                aria-label="Plano de stands del Polideportivo Héroes de Octubre"
              >
                <rect x="90" y="60" width="500" height="520" fill="#14120f" />
                <ellipse cx="340" cy="330" rx="245" ry="230" fill="#1e1b16" stroke="#484133" strokeWidth="2" />
                <ellipse cx="340" cy="330" rx="230" ry="215" fill="#28241c" stroke="#544c3c" strokeWidth="1.5" />
                <text x="340" y="114" fill="#c9c4b6" fontSize="9" fontFamily="'JetBrains Mono',monospace" fontWeight="700" letterSpacing="1.5" textAnchor="middle">
                  ESCENARIO / ZONA PREFERENCIAL
                </text>
                <ellipse cx="340" cy="330" rx="210" ry="195" fill="#181511" stroke="#fbf8f2" strokeWidth="2.5" />
                <ellipse cx="340" cy="330" rx="202" ry="187" fill="none" stroke="rgba(255,255,255,0.25)" strokeWidth="1" strokeDasharray="4,4" />
                <rect x="256" y="200" width="168" height="288" rx="5" fill="rgba(0,0,0,0.12)" stroke="#fbf8f2" strokeWidth="1.5" strokeDasharray="4,3" />
                <rect x="258" y="320" width="164" height="20" fill="rgba(0,0,0,0.22)" rx="2" />
                <text x="340" y="333" fill="rgba(255,255,255,0.85)" fontSize="8" fontFamily="'JetBrains Mono',monospace" fontWeight="700" letterSpacing="2" textAnchor="middle">
                  PASILLO
                </text>
                <text x="340" y="156" fill="#ffffff" fontSize="8.5" fontFamily="'JetBrains Mono',monospace" fontWeight="700" letterSpacing="1.5" textAnchor="middle">
                  ▲ ACCESO NORTE ▲
                </text>
                <text x="340" y="555" fill="#e8e4d8" fontSize="8.5" fontFamily="'JetBrains Mono',monospace" fontWeight="700" letterSpacing="1.5" textAnchor="middle">
                  ▼ ACCESO PRINCIPAL SUR ▼
                </text>

                {Array.from({ length: 52 }, (_, i) => i + 1).map((numero) => {
                  const coords = STAND_COORDS[numero];
                  const stand = porNumero.get(numero);
                  const estadoWeb = stand?.estado_web ?? 'inhabilitado';
                  const ocupadoStand = estadoWeb !== 'disponible';
                  const esVendido = estadoWeb === 'vendido';
                  const estaSeleccionado = stand ? stand.id in seleccion : false;
                  const atenuado =
                    (filter === 'disponibles' && ocupadoStand) ||
                    (filter === 'reservados' && (!ocupadoStand || esVendido)) ||
                    (filter === 'vendidos' && !esVendido);
                  return (
                    <g
                      key={numero}
                      className={[
                        'stand-node',
                        ocupadoStand ? 'reserved' : '',
                        esVendido ? 'vendido' : '',
                        estaSeleccionado ? 'seleccionado' : '',
                        atenuado ? 'dimmed' : '',
                      ].join(' ')}
                      data-id={numero}
                      role="button"
                      tabIndex={atenuado || ocupadoStand ? -1 : 0}
                      aria-pressed={estaSeleccionado}
                      aria-label={`Stand ${numero}, ${ESTADO_VISIBLE[estadoWeb]}`}
                      onKeyDown={(e) => handleStandKeyDown(e, numero)}
                    >
                      <rect className="stand-box" x={coords.x} y={coords.y} width="34" height="24" rx="3" />
                      <text className="stand-num" x={coords.tx} y={coords.ty}>
                        {numero}
                      </text>
                    </g>
                  );
                })}
              </svg>
            </div>

            <div className="legend">
              <div className="legend-item">
                <span className="legend-swatch" style={{ background: 'var(--brick)' }} /> Disponible
              </div>
              <div className="legend-item">
                <span className="legend-swatch" style={{ background: 'var(--safety)' }} /> Tu selección
              </div>
              <div className="legend-item">
                <span className="legend-swatch" style={{ background: '#333028', border: '1px dashed #544f43' }} /> Reservado
              </div>
              <div className="legend-item">
                <span className="legend-swatch" style={{ background: '#241f18', border: '1px solid #6b5a33' }} /> Vendido
              </div>
            </div>
          </div>

          <div className="stand-info" id="standInfo" aria-live="polite">
            {resultado ? (
              <ResultadoReserva resultado={resultado} onNueva={() => setResultado(null)} />
            ) : (
              <>
                <span className="stand-id">TU RESERVA</span>
                <h3>Elige cómo participar</h3>

                <div className="w4-paquete-modo" role="group" aria-label="Forma de reserva">
                  <button
                    type="button"
                    className={`btn-filter-stand ${modo === 'stands' ? 'active' : ''}`}
                    onClick={() => {
                      setModo('stands');
                      setPaqueteElegido('');
                      setSeleccion({});
                    }}
                  >
                    Por stand (sin máximo)
                  </button>
                  <button
                    type="button"
                    className={`btn-filter-stand ${modo === 'paquete' ? 'active' : ''}`}
                    onClick={() => {
                      setModo('paquete');
                      setSeleccion({});
                    }}
                  >
                    Por paquete
                  </button>
                </div>

                {modo === 'paquete' ? (
                  <div className="w4-campo">
                    <label htmlFor="paquete-familiar">Paquete</label>
                    <select
                      id="paquete-familiar"
                      value={paqueteElegido}
                      onChange={(e) => {
                        setPaqueteElegido(e.target.value);
                        setSeleccion({});
                      }}
                    >
                      <option value="">Elige Oro, Platino o Diamante…</option>
                      {paquetes.map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.nombre} · {dinero(p.precio)} · {p.stands_incluidos}{' '}
                          {p.stands_incluidos === 1 ? 'stand' : 'stands'}
                        </option>
                      ))}
                    </select>
                    {standsRequeridos !== null ? (
                      <small>
                        Elige exactamente {standsRequeridos}{' '}
                        {standsRequeridos === 1 ? 'stand disponible' : 'stands disponibles'} en el
                        plano ({Object.keys(seleccion).length} de {standsRequeridos}).
                      </small>
                    ) : null}
                  </div>
                ) : null}

                {Object.keys(seleccion).length === 0 ? (
                  <p className="stand-reserved-note">
                    {modo === 'paquete'
                      ? paqueteElegido
                        ? 'Haz clic en el plano para elegir los stands de tu paquete.'
                        : 'Primero elige el paquete y luego sus stands en el plano.'
                      : 'Haz clic en el plano para agregar stands. Para cada uno puedes elegir Básico (por defecto) u Oro.'}
                  </p>
                ) : (
                  <div className="w4-seleccion-lista">
                    {Object.entries(seleccion).map(([standId, paqueteId]) => {
                      const stand = (stands ?? []).find((s) => s.id === standId);
                      if (!stand) return null;
                      return (
                        <div className="w4-seleccion-item" key={standId}>
                          <span>
                            <strong>{stand.codigo}</strong> · {stand.area} m²
                          </span>
                          {modo === 'stands' && paqueteOro ? (
                            <select
                              aria-label={`Paquete del stand ${stand.codigo}`}
                              value={paqueteId}
                              onChange={(e) =>
                                setSeleccion((p) => ({ ...p, [standId]: e.target.value }))
                              }
                            >
                              <option value="">Básico (por defecto)</option>
                              <option value={paqueteOro.id}>Oro · {dinero(paqueteOro.precio)}</option>
                            </select>
                          ) : (
                            <span>
                              {modo === 'paquete' && paqueteElegido
                                ? paquetePorId(paqueteElegido)?.nombre
                                : 'Básico'}
                            </span>
                          )}
                          <button
                            type="button"
                            aria-label={`Quitar ${stand.codigo}`}
                            onClick={() =>
                              setSeleccion((p) => {
                                const copia = { ...p };
                                delete copia[standId];
                                return copia;
                              })
                            }
                          >
                            ✕
                          </button>
                        </div>
                      );
                    })}
                  </div>
                )}

                {seleccionadoActual ? (
                  <div className="stand-info-row">
                    <span className="k">Ubicación</span>
                    <span className="v">{seleccionadoActual.sector}</span>
                  </div>
                ) : null}

                {Object.keys(seleccion).length > 0 ? (
                  <div className="w4-total">
                    <span>Total referencial</span>
                    <span>{dinero(total)}</span>
                  </div>
                ) : null}

                {error ? <div className="w4-aviso error">{error}</div> : null}

                <button
                  type="button"
                  className="btn btn-primary"
                  style={{ width: '100%', justifyContent: 'center' }}
                  disabled={!seleccionValida || ocupado}
                  onClick={continuarReserva}
                >
                  {ocupado ? 'Reteniendo stands…' : 'Continuar reserva'}
                </button>
                <p className="stand-package-benefits" style={{ marginTop: '10px' }}>
                  Al continuar, tus stands quedan retenidos 10 minutos mientras completas el
                  formulario. Cancelar o vencer libera los stands de inmediato.
                </p>
              </>
            )}
          </div>
        </div>
      </div>

      {formAbierto && retencion ? (
        <ModalFormulario
          restante={restante}
          cantidadStands={Object.keys(seleccion).length}
          total={total}
          ocupado={ocupado}
          error={error}
          onCancelar={cancelarReserva}
          onConfirmar={confirmar}
        />
      ) : null}
    </section>
  );
}

// --- Formulario de la reserva (docs/03 §2 «solicitud») ---------------------------------

interface DatosFormulario {
  empresa: string;
  contacto_nombre: string;
  contacto_cargo?: string | null;
  correo?: string | null;
  rubro?: string | null;
  pais: string;
  whatsapp: string;
  telefono?: string | null;
  turnstile_token?: string | null;
}

function ModalFormulario(props: {
  restante: string;
  cantidadStands: number;
  total: number;
  ocupado: boolean;
  error: string | null;
  onCancelar: () => void;
  onConfirmar: (datos: DatosFormulario) => void;
}) {
  const [empresa, setEmpresa] = useState('');
  const [contactoNombre, setContactoNombre] = useState('');
  const [contactoCargo, setContactoCargo] = useState('');

  // Mientras el formulario está abierto, la página de atrás no se desplaza
  // (en celulares daba la sensación de que el formulario «se salía» de la pantalla).
  useEffect(() => {
    const antes = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.body.style.overflow = antes;
    };
  }, []);
  const [correo, setCorreo] = useState('');
  const [rubro, setRubro] = useState('');
  const [pais, setPais] = useState('Bolivia');
  const [whatsapp, setWhatsapp] = useState('');
  const [telefono, setTelefono] = useState('');
  const [turnstileToken, setTurnstileToken] = useState('');

  const valido = empresa.trim() && contactoNombre.trim() && pais.trim() && whatsapp.trim().length >= 6;

  return (
    <div className="w4-modal-fondo" role="dialog" aria-modal="true" aria-label="Formulario de reserva">
      <div className="w4-modal">
        <h3>Completa tu reserva</h3>
        <p className="w4-cronometro">
          Tus {props.cantidadStands} stands están retenidos · {props.restante} restantes
        </p>
        {props.error ? <div className="w4-aviso error">{props.error}</div> : null}
        <div className="w4-rejilla-2">
          <div className="w4-campo">
            <label htmlFor="r-empresa">Empresa (razón social)*</label>
            <input id="r-empresa" value={empresa} onChange={(e) => setEmpresa(e.target.value)} maxLength={200} />
          </div>
          <div className="w4-campo">
            <label htmlFor="r-contacto">Nombre del contacto*</label>
            <input id="r-contacto" value={contactoNombre} onChange={(e) => setContactoNombre(e.target.value)} maxLength={160} />
          </div>
          <div className="w4-campo">
            <label htmlFor="r-cargo">Cargo</label>
            <input id="r-cargo" value={contactoCargo} onChange={(e) => setContactoCargo(e.target.value)} maxLength={120} />
          </div>
          <div className="w4-campo">
            <label htmlFor="r-correo">Correo</label>
            <input id="r-correo" type="email" value={correo} onChange={(e) => setCorreo(e.target.value)} maxLength={180} />
          </div>
          <div className="w4-campo">
            <label htmlFor="r-rubro">Rubro</label>
            <input id="r-rubro" value={rubro} onChange={(e) => setRubro(e.target.value)} maxLength={120} />
          </div>
          <div className="w4-campo">
            <label htmlFor="r-pais">País*</label>
            <input id="r-pais" value={pais} onChange={(e) => setPais(e.target.value)} maxLength={80} />
          </div>
          <div className="w4-campo">
            <label htmlFor="r-whatsapp">WhatsApp* (con código de país)</label>
            <input id="r-whatsapp" value={whatsapp} onChange={(e) => setWhatsapp(e.target.value)} placeholder="+59170000000" maxLength={30} />
          </div>
          <div className="w4-campo">
            <label htmlFor="r-telefono">Teléfono</label>
            <input id="r-telefono" value={telefono} onChange={(e) => setTelefono(e.target.value)} maxLength={30} />
          </div>
        </div>
        <TurnstileWidget onToken={setTurnstileToken} />
        <div className="w4-total">
          <span>Total referencial</span>
          <span>{dinero(props.total)}</span>
        </div>
        <div className="w4-modal-acciones">
          <button type="button" className="btn btn-outline" onClick={props.onCancelar} disabled={props.ocupado}>
            Cancelar (libera los stands)
          </button>
          <button
            type="button"
            className="btn btn-primary"
            disabled={!valido || props.ocupado}
            onClick={() =>
              props.onConfirmar({
                empresa: empresa.trim(),
                contacto_nombre: contactoNombre.trim(),
                contacto_cargo: contactoCargo.trim() || null,
                correo: correo.trim() || null,
                rubro: rubro.trim() || null,
                pais: pais.trim(),
                whatsapp: whatsapp.trim(),
                telefono: telefono.trim() || null,
                turnstile_token: turnstileToken || null,
              })
            }
          >
            {props.ocupado ? 'Confirmando…' : 'Confirmar reserva'}
          </button>
        </div>
      </div>
    </div>
  );
}

// --- Resultado de la reserva (docs/05 §1.7 y §1.8) ---------------------------------------

function ResultadoReserva(props: { resultado: RespuestaReserva; onNueva: () => void }) {
  const r = props.resultado;
  return (
    <div>
      <span className="stand-id">RESERVA CONFIRMADA</span>
      <h3>Tu código de reserva</h3>
      <p className="w4-resultado-codigo">{r.codigo}</p>
      <div className="stand-info-row">
        <span className="k">Stands</span>
        <span className="v">{r.stands.join(', ')}</span>
      </div>
      <div className="stand-info-row">
        <span className="k">Total referencial</span>
        <span className="v">{dinero(r.total_referencial)}</span>
      </div>
      <div className="stand-info-row">
        <span className="k">Ejecutivo asignado</span>
        <span className="v">{r.ejecutivo.nombre || 'Equipo comercial EMC'}</span>
      </div>
      {r.confirmacion_enviada ? (
        <p className="stand-package-benefits">Te enviamos la confirmación por correo.</p>
      ) : null}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginTop: '12px' }}>
        {r.constancia ? (
          <a
            className="btn btn-outline"
            style={{ width: '100%', justifyContent: 'center' }}
            href={`${apiPublica.base}${r.constancia.url}`}
            target="_blank"
            rel="noopener noreferrer"
          >
            Descargar constancia
          </a>
        ) : null}
        {/* wa.me del ejecutivo asignado, con el texto exacto del paso 8 (RF-15). Si el
            navegador bloquea la apertura, este mismo botón queda visible como alternativa. */}
        <a
          className="btn btn-primary"
          style={{ width: '100%', justifyContent: 'center' }}
          href={r.whatsapp_url}
          target="_blank"
          rel="noopener noreferrer"
        >
          {r.texto_boton_abrir_whatsapp || 'Abrir WhatsApp'}
        </a>
        <button type="button" className="btn-filter-stand" onClick={props.onNueva}>
          Hacer otra reserva
        </button>
      </div>
    </div>
  );
}
