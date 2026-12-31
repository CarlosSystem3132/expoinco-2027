// Paquetes (docs/03 §1, RF-05): lista, creación, edición con beneficios por stand
// incluido ordenables, activar/desactivar y reordenar. Con ventas no se elimina (la API
// lo rechaza y aquí se explica).
import { useCallback, useEffect, useState } from 'react';
import { api, ErrorApi } from '../../lib/panel/api';
import PanelShell from './PanelShell';
import { Aviso, Campo, Cargando, Insignia, Modal, dinero, mensajeDeError } from './ui';

interface Beneficio {
  posicion_stand: number;
  texto: string;
  orden: number;
}

interface Paquete {
  id: string;
  nombre: string;
  descripcion: string | null;
  precio: string;
  stands_incluidos: number;
  aplica_a: string;
  activo: boolean;
  orden: number;
  beneficios: Beneficio[];
}

export default function IslaPaquetes() {
  const [paquetes, setPaquetes] = useState<Paquete[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);
  const [editando, setEditando] = useState<Paquete | 'nuevo' | null>(null);

  const cargar = useCallback(async () => {
    try {
      setPaquetes(await api.get<Paquete[]>('/v1/paquetes'));
      setError(null);
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function activar(paquete: Paquete) {
    try {
      await api.patch(`/v1/admin/paquetes/${paquete.id}`, { activo: !paquete.activo });
      setExito(`Paquete ${paquete.nombre} ${paquete.activo ? 'desactivado' : 'activado'}.`);
      cargar();
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  async function mover(indice: number, direccion: -1 | 1) {
    if (!paquetes) return;
    const destino = indice + direccion;
    if (destino < 0 || destino >= paquetes.length) return;
    const copia = [...paquetes];
    [copia[indice], copia[destino]] = [copia[destino], copia[indice]];
    try {
      await api.post('/v1/admin/paquetes/orden', { orden: copia.map((p) => p.id) });
      setExito('Orden actualizado.');
      cargar();
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  async function eliminar(paquete: Paquete) {
    setError(null);
    try {
      await api.delete(`/v1/admin/paquetes/${paquete.id}`);
      setExito(`Paquete ${paquete.nombre} eliminado.`);
      cargar();
    } catch (e) {
      if (e instanceof ErrorApi && e.codigo === 'paquete_con_ventas') {
        setError(
          `El paquete ${paquete.nombre} tiene ventas: no se elimina, se desactiva (docs/03). Use «Desactivar».`,
        );
      } else {
        setError(mensajeDeError(e));
      }
    }
  }

  return (
    <PanelShell activo="/panel/paquetes">
      <div className="encabezado-pagina">
        <h1>Paquetes</h1>
        <button className="boton" onClick={() => setEditando('nuevo')}>
          Crear paquete
        </button>
      </div>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      {exito ? <Aviso tipo="exito">{exito}</Aviso> : null}
      <Aviso tipo="info">
        Precios iniciales de docs/07 y docs/11 §7.1: Básico 882 (1 stand), Oro 1.800 (1 stand),
        Platino 2.850 (2 stands), Diamante 3.800 (3 stands). El Admin los edita aquí (RF-05). El
        Básico no se anuncia en el sitio porque todo stand lo incluye por defecto (docs/11 §11.3).
      </Aviso>

      <div className="tarjeta">
        {paquetes === null ? (
          <Cargando />
        ) : (
          <div className="tabla-envoltura">
            <table className="tabla">
              <thead>
                <tr>
                  <th>Orden</th>
                  <th>Nombre</th>
                  <th>Precio</th>
                  <th>Stands incluidos</th>
                  <th>Beneficios</th>
                  <th>Estado</th>
                  <th>Acciones</th>
                </tr>
              </thead>
              <tbody>
                {paquetes.map((paquete, indice) => (
                  <tr key={paquete.id}>
                    <td>
                      <div className="fila-acciones">
                        <button className="boton secundario pequeno" onClick={() => mover(indice, -1)} disabled={indice === 0}>
                          ↑
                        </button>
                        <button
                          className="boton secundario pequeno"
                          onClick={() => mover(indice, 1)}
                          disabled={indice === paquetes.length - 1}
                        >
                          ↓
                        </button>
                      </div>
                    </td>
                    <td>
                      <strong>{paquete.nombre}</strong>
                      <div className="tenue">{paquete.descripcion ?? '—'}</div>
                    </td>
                    <td>{dinero(paquete.precio)}</td>
                    <td>{paquete.stands_incluidos}</td>
                    <td>
                      {paquete.beneficios.length === 0 ? (
                        <span className="tenue">Sin beneficios</span>
                      ) : (
                        <ul style={{ margin: 0, paddingLeft: '1.1rem' }}>
                          {paquete.beneficios.map((b, i) => (
                            <li key={i}>
                              {paquete.stands_incluidos > 1 ? <strong>Stand {b.posicion_stand}: </strong> : null}
                              {b.texto}
                            </li>
                          ))}
                        </ul>
                      )}
                    </td>
                    <td>
                      <Insignia color={paquete.activo ? 'verde' : 'gris'}>
                        {paquete.activo ? 'Activo' : 'Inactivo'}
                      </Insignia>
                    </td>
                    <td>
                      <div className="fila-acciones">
                        <button className="boton secundario pequeno" onClick={() => setEditando(paquete)}>
                          Editar
                        </button>
                        <button className="boton secundario pequeno" onClick={() => activar(paquete)}>
                          {paquete.activo ? 'Desactivar' : 'Activar'}
                        </button>
                        <button className="boton peligro pequeno" onClick={() => eliminar(paquete)}>
                          Eliminar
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

      {editando ? (
        <ModalPaquete
          paquete={editando === 'nuevo' ? null : editando}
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

function ModalPaquete(props: {
  paquete: Paquete | null;
  onCerrar: () => void;
  onListado: (mensaje: string) => void;
}) {
  const editando = props.paquete !== null;
  const [nombre, setNombre] = useState(props.paquete?.nombre ?? '');
  const [descripcion, setDescripcion] = useState(props.paquete?.descripcion ?? '');
  const [precio, setPrecio] = useState(props.paquete?.precio ?? '');
  const [standsIncluidos, setStandsIncluidos] = useState(props.paquete?.stands_incluidos ?? 1);
  const [activo, setActivo] = useState(props.paquete?.activo ?? true);
  const [beneficios, setBeneficios] = useState<Beneficio[]>(
    props.paquete?.beneficios.length
      ? props.paquete.beneficios
      : [{ posicion_stand: 1, texto: '', orden: 0 }],
  );
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  function cambiarStands(cantidad: number) {
    setStandsIncluidos(cantidad);
    // Un beneficio editable por cada stand incluido (docs/03).
    setBeneficios((previos) => {
      const nuevos = [...previos];
      for (let posicion = 1; posicion <= cantidad; posicion += 1) {
        if (!nuevos.some((b) => b.posicion_stand === posicion)) {
          nuevos.push({ posicion_stand: posicion, texto: '', orden: posicion });
        }
      }
      return nuevos.filter((b) => b.posicion_stand <= cantidad);
    });
  }

  async function guardar() {
    setEnviando(true);
    setError(null);
    const beneficiosLimpios = beneficios
      .filter((b) => b.texto.trim())
      .map((b, indice) => ({ posicion_stand: b.posicion_stand, texto: b.texto.trim(), orden: indice }));
    try {
      if (editando && props.paquete) {
        await api.patch(`/v1/admin/paquetes/${props.paquete.id}`, {
          nombre,
          descripcion: descripcion || null,
          precio,
          stands_incluidos: standsIncluidos,
          activo,
          beneficios: beneficiosLimpios,
        });
        props.onListado(`Paquete ${nombre} actualizado.`);
      } else {
        await api.post('/v1/admin/paquetes', {
          nombre,
          descripcion: descripcion || null,
          precio,
          stands_incluidos: standsIncluidos,
          activo,
          beneficios: beneficiosLimpios,
        });
        props.onListado(`Paquete ${nombre} creado.`);
      }
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Modal titulo={editando ? `Editar paquete ${props.paquete?.nombre}` : 'Crear paquete'} onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      <div className="rejilla-2">
        <Campo etiqueta="Nombre*">
          <input value={nombre} onChange={(e) => setNombre(e.target.value)} maxLength={60} />
        </Campo>
        <Campo etiqueta="Precio (USD)*">
          <input value={precio} onChange={(e) => setPrecio(e.target.value)} inputMode="decimal" placeholder="1800.00" />
        </Campo>
      </div>
      <Campo etiqueta="Descripción">
        <textarea value={descripcion} onChange={(e) => setDescripcion(e.target.value)} rows={2} maxLength={400} />
      </Campo>
      <div className="rejilla-2">
        <Campo etiqueta="Stands incluidos*" ayuda="1, 2 o 3 (docs/03).">
          <select value={standsIncluidos} onChange={(e) => cambiarStands(Number(e.target.value))}>
            <option value={1}>1 stand</option>
            <option value={2}>2 stands</option>
            <option value={3}>3 stands</option>
          </select>
        </Campo>
        <Campo etiqueta="Estado">
          <select value={activo ? 'si' : 'no'} onChange={(e) => setActivo(e.target.value === 'si')}>
            <option value="si">Activo</option>
            <option value="no">Inactivo</option>
          </select>
        </Campo>
      </div>
      <Campo
        etiqueta="Beneficios por cada stand incluido*"
        ayuda="Se muestran en el sitio y en los documentos; el orden importa."
      >
        {beneficios.map((beneficio, indice) => (
          <div key={`${beneficio.posicion_stand}-${indice}`} className="fila-acciones" style={{ marginBottom: '0.4rem' }}>
            {standsIncluidos > 1 ? <span className="tenue">Stand {beneficio.posicion_stand}</span> : null}
            <input
              value={beneficio.texto}
              onChange={(e) =>
                setBeneficios((previos) =>
                  previos.map((b, i) => (i === indice ? { ...b, texto: e.target.value } : b)),
                )
              }
              maxLength={300}
              style={{ flex: 1 }}
              placeholder="Ej.: Logotipo en la campaña publicitaria"
            />
            <button
              className="boton secundario pequeno"
              onClick={() =>
                setBeneficios((previos) => {
                  if (indice === 0) return previos;
                  const copia = [...previos];
                  [copia[indice - 1], copia[indice]] = [copia[indice], copia[indice - 1]];
                  return copia;
                })
              }
              disabled={indice === 0}
            >
              ↑
            </button>
          </div>
        ))}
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
