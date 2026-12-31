// Plantillas (docs/03 §1, RF-06, docs/09): lista con tipo, versión, predeterminada y estado;
// crear, editar por bloques con cláusulas bloqueables, publicar, restaurar, archivar,
// predeterminar, duplicar, y el tema de marca (logo, colores, encabezado y pie).
import { useCallback, useEffect, useState } from 'react';
import { api } from '../../lib/panel/api';
import PanelShell from './PanelShell';
import { Aviso, Campo, Cargando, Insignia, Modal, fechaHora, mensajeDeError } from './ui';

interface Version {
  id: string;
  numero: number;
  asunto: string | null;
  bloques: string;
  estado: 'borrador' | 'publicada' | 'archivada' | string;
  creado_en: string;
}

interface Plantilla {
  id: string;
  tipo: string;
  nombre: string;
  layout: string;
  predeterminada: boolean;
  versiones: Version[];
}

interface Bloque {
  tipo: 'texto' | 'texto_formato' | 'clausula';
  contenido: string;
  bloqueado: boolean;
}

interface Marca {
  nombre: string | null;
  subtitulo: string | null;
  firma_pie: string | null;
  color_primario: string | null;
  color_secundario: string | null;
  color_oscuro: string | null;
}

const TIPOS: Record<string, string> = {
  constancia: 'Constancia',
  invitacion_correo: 'Invitación (correo)',
  invitacion: 'Invitación',
  propuesta: 'Propuesta',
  contrato: 'Contrato',
  nutricion: 'Nutrición',
};

// Variables permitidas de docs/09, con formato {{grupo.campo}}. La API rechaza cualquier
// otra (templates/variables.py): el editor solo ofrece las válidas.
const VARIABLES = [
  'empresa.razon_social', 'empresa.nit', 'empresa.rubro', 'empresa.ciudad', 'empresa.pais',
  'contacto.nombre', 'contacto.cargo', 'contacto.saludo', 'contacto.correo', 'contacto.whatsapp',
  'stand.codigo', 'stand.zona', 'stand.tipo', 'stand.area_m2', 'stand.precio_base',
  'stand.precio_m2', 'stand.precio_m2_fmt', 'stand.beneficios_estandar',
  'paquete.nombre', 'paquete.precio', 'paquete.beneficios',
  'total.precio_stand', 'total.precio_paquete', 'total.precio_aplicado', 'total.descuento',
  'total.final',
  'moneda',
  'ejecutivo.nombre', 'ejecutivo.cargo', 'ejecutivo.whatsapp', 'ejecutivo.correo',
  'evento.nombre', 'evento.fecha', 'evento.fecha_larga', 'evento.anio', 'evento.lugar',
  'documento.codigo', 'documento.fecha_emision', 'documento.fecha_emision_larga',
  'documento.validez_hasta', 'documento.titulo', 'documento.asunto',
  'remitente.razon_social', 'remitente.nit', 'remitente.datos_legales', 'remitente.correo',
  'remitente.direccion', 'remitente.contacto', 'remitente.ciudad', 'remitente.whatsapp',
  'remitente.whatsapp_url', 'remitente.telefono_fijo', 'remitente.mapa_url',
  'marca.nombre', 'marca.subtitulo', 'marca.firma_pie',
  'sitio.url', 'condiciones.vigencia', 'condiciones.pago', 'qr.qr_svg',
];

export default function IslaPlantillas() {
  const [plantillas, setPlantillas] = useState<Plantilla[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);
  const [nueva, setNueva] = useState(false);
  const [editando, setEditando] = useState<{ plantilla: Plantilla; version: Version } | null>(null);
  const [marca, setMarca] = useState<Marca | null>(null);

  const cargar = useCallback(async () => {
    try {
      const [lista, tema] = await Promise.all([
        api.get<Plantilla[]>('/v1/plantillas?solo_publicadas=false'),
        api.get<Marca>('/v1/marca'),
      ]);
      setPlantillas(lista);
      setMarca(tema);
      setError(null);
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function accion(accionApi: () => Promise<unknown>, mensaje: string) {
    setError(null);
    try {
      await accionApi();
      setExito(mensaje);
      cargar();
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  return (
    <PanelShell activo="/panel/plantillas">
      <div className="encabezado-pagina">
        <h1>Plantillas</h1>
        <button className="boton" onClick={() => setNueva(true)}>
          Nueva plantilla
        </button>
      </div>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      {exito ? <Aviso tipo="exito">{exito}</Aviso> : null}
      <Aviso tipo="info">
        Los documentos solo se generan desde versiones publicadas (docs/09). Las variables usan
        el formato {'{{grupo.campo}}'}, por ejemplo {'{{empresa.razon_social}}'}: el editor solo
        inserta las de la lista permitida y la API rechaza cualquier otra.
      </Aviso>

      <div className="tarjeta">
        {plantillas === null ? (
          <Cargando />
        ) : plantillas.length === 0 ? (
          <p className="tenue">
            No hay plantillas todavía. Cree las de constancia, invitación, propuesta, contrato y
            nutrición, y publíquelas para que el sistema pueda generar documentos.
          </p>
        ) : (
          <div className="tabla-envoltura">
            <table className="tabla">
              <thead>
                <tr>
                  <th>Nombre</th>
                  <th>Tipo</th>
                  <th>Versiones</th>
                  <th>Predeterminada</th>
                  <th>Acciones</th>
                </tr>
              </thead>
              <tbody>
                {plantillas.map((plantilla) => (
                  <tr key={plantilla.id}>
                    <td>
                      <strong>{plantilla.nombre}</strong>
                      <div className="tenue">{plantilla.layout}</div>
                    </td>
                    <td>{TIPOS[plantilla.tipo] ?? plantilla.tipo}</td>
                    <td>
                      {plantilla.versiones
                        .slice()
                        .sort((a, b) => b.numero - a.numero)
                        .map((v) => (
                          <div key={v.id} className="fila-acciones" style={{ marginBottom: '0.25rem' }}>
                            <span>
                              v{v.numero}{' '}
                              <Insignia
                                color={
                                  v.estado === 'publicada' ? 'verde' : v.estado === 'borrador' ? 'dorada' : 'gris'
                                }
                              >
                                {v.estado}
                              </Insignia>
                            </span>
                            {v.estado === 'borrador' ? (
                              <>
                                <button
                                  className="boton secundario pequeno"
                                  onClick={() => setEditando({ plantilla, version: v })}
                                >
                                  Editar
                                </button>
                                <button
                                  className="boton pequeno"
                                  onClick={() =>
                                    accion(
                                      () => api.post(`/v1/admin/plantillas/versiones/${v.id}/publicar`, {}),
                                      `Versión v${v.numero} publicada.`,
                                    )
                                  }
                                >
                                  Publicar
                                </button>
                              </>
                            ) : null}
                            {v.estado === 'archivada' ? (
                              <button
                                className="boton secundario pequeno"
                                onClick={() =>
                                  accion(
                                    () => api.post(`/v1/admin/plantillas/versiones/${v.id}/restaurar`, {}),
                                    `Versión v${v.numero} restaurada como borrador.`,
                                  )
                                }
                              >
                                Restaurar
                              </button>
                            ) : null}
                          </div>
                        ))}
                    </td>
                    <td>
                      {plantilla.predeterminada ? (
                        <Insignia color="verde">Predeterminada</Insignia>
                      ) : (
                        <button
                          className="boton secundario pequeno"
                          onClick={() =>
                            accion(
                              () => api.post(`/v1/admin/plantillas/${plantilla.id}/predeterminar`, {}),
                              `${plantilla.nombre} quedó como predeterminada de su tipo.`,
                            )
                          }
                        >
                          Predeterminar
                        </button>
                      )}
                    </td>
                    <td>
                      <div className="fila-acciones">
                        <button
                          className="boton secundario pequeno"
                          onClick={() =>
                            accion(
                              () =>
                                api.post(`/v1/admin/plantillas/${plantilla.id}/versiones`, {
                                  bloques: [{ tipo: 'texto', contenido: 'Nuevo contenido', bloqueado: false }],
                                }),
                              'Nueva versión borrador creada; edítela y publíquela.',
                            )
                          }
                        >
                          Nueva versión
                        </button>
                        <button
                          className="boton secundario pequeno"
                          onClick={() =>
                            accion(
                              () => api.post(`/v1/admin/plantillas/${plantilla.id}/archivar`, {}),
                              `${plantilla.nombre} archivada.`,
                            )
                          }
                        >
                          Archivar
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

      {marca ? <SeccionMarca marca={marca} onGuardado={(mensaje) => { setExito(mensaje); cargar(); }} /> : null}

      {nueva ? (
        <ModalNuevaPlantilla
          onCerrar={() => setNueva(false)}
          onListado={(mensaje) => {
            setNueva(false);
            setExito(mensaje);
            cargar();
          }}
        />
      ) : null}

      {editando ? (
        <ModalEditarVersion
          plantilla={editando.plantilla}
          version={editando.version}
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

function ModalNuevaPlantilla(props: {
  onCerrar: () => void;
  onListado: (mensaje: string) => void;
}) {
  const [nombre, setNombre] = useState('');
  const [tipo, setTipo] = useState('constancia');
  const [layout, setLayout] = useState('membrete');
  const [asunto, setAsunto] = useState('');
  const [bloques, setBloques] = useState<Bloque[]>([{ tipo: 'texto', contenido: '', bloqueado: false }]);
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function guardar() {
    setEnviando(true);
    setError(null);
    try {
      await api.post('/v1/admin/plantillas', {
        nombre,
        tipo,
        layout,
        asunto: asunto || null,
        bloques: bloques.filter((b) => b.contenido.trim()),
      });
      props.onListado(`Plantilla ${nombre} creada como borrador; publíquela para usarla.`);
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Modal titulo="Nueva plantilla" onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      <div className="rejilla-2">
        <Campo etiqueta="Nombre*">
          <input value={nombre} onChange={(e) => setNombre(e.target.value)} maxLength={160} />
        </Campo>
        <Campo etiqueta="Tipo*">
          <select value={tipo} onChange={(e) => setTipo(e.target.value)}>
            {Object.entries(TIPOS).map(([clave, texto]) => (
              <option key={clave} value={clave}>
                {texto}
              </option>
            ))}
          </select>
        </Campo>
      </div>
      <div className="rejilla-2">
        <Campo etiqueta="Diseño">
          <select value={layout} onChange={(e) => setLayout(e.target.value)}>
            <option value="membrete">Membrete</option>
            <option value="invitacion">Invitación</option>
            <option value="texto_plano">Texto plano (correo)</option>
          </select>
        </Campo>
        <Campo etiqueta="Asunto (solo correos)">
          <input value={asunto} onChange={(e) => setAsunto(e.target.value)} maxLength={250} />
        </Campo>
      </div>
      <EditorBloques bloques={bloques} onCambio={setBloques} />
      <div className="modal-acciones">
        <button className="boton secundario" onClick={props.onCerrar}>
          Cancelar
        </button>
        <button
          className="boton"
          onClick={guardar}
          disabled={enviando || !nombre.trim() || !bloques.some((b) => b.contenido.trim())}
        >
          {enviando ? 'Creando…' : 'Crear plantilla'}
        </button>
      </div>
    </Modal>
  );
}

function ModalEditarVersion(props: {
  plantilla: Plantilla;
  version: Version;
  onCerrar: () => void;
  onListado: (mensaje: string) => void;
}) {
  const [bloques, setBloques] = useState<Bloque[]>(() => parsearBloques(props.version.bloques));
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function guardar() {
    setEnviando(true);
    setError(null);
    try {
      await api.patch(`/v1/plantillas/versiones/${props.version.id}/cuerpo`, {
        bloques: bloques.filter((b) => b.contenido.trim()),
      });
      props.onListado('Cuerpo guardado. Publique la versión para que el sistema la use.');
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Modal titulo={`Editar ${props.plantilla.nombre} · v${props.version.numero}`} onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      <EditorBloques bloques={bloques} onCambio={setBloques} />
      <div className="modal-acciones">
        <button className="boton secundario" onClick={props.onCerrar}>
          Cancelar
        </button>
        <button className="boton" onClick={guardar} disabled={enviando}>
          {enviando ? 'Guardando…' : 'Guardar cuerpo'}
        </button>
      </div>
    </Modal>
  );
}

function parsearBloques(bruto: string): Bloque[] {
  try {
    const datos = JSON.parse(bruto);
    if (Array.isArray(datos)) {
      return datos.map((b) => ({
        tipo: b.tipo ?? 'texto',
        contenido: b.contenido ?? '',
        bloqueado: Boolean(b.bloqueado),
      }));
    }
  } catch {
    // Cuerpo antiguo en texto plano: se vuelve un solo bloque.
  }
  return [{ tipo: 'texto', contenido: bruto, bloqueado: false }];
}

function EditorBloques(props: { bloques: Bloque[]; onCambio: (b: Bloque[]) => void }) {
  function cambiar(indice: number, cambio: Partial<Bloque>) {
    props.onCambio(props.bloques.map((b, i) => (i === indice ? { ...b, ...cambio } : b)));
  }

  function insertarVariable(indice: number, variable: string) {
    cambiar(indice, {
      contenido: `${props.bloques[indice].contenido}{{${variable}}}`,
    });
  }

  return (
    <Campo etiqueta="Cuerpo por bloques*" ayuda="Las cláusulas bloqueadas no se editan al cambiar el cuerpo (docs/09).">
      {props.bloques.map((bloque, indice) => (
        <div key={indice} className="tarjeta" style={{ padding: '0.6rem', marginBottom: '0.6rem' }}>
          <div className="fila-acciones" style={{ marginBottom: '0.4rem' }}>
            <select
              value={bloque.tipo}
              onChange={(e) => cambiar(indice, { tipo: e.target.value as Bloque['tipo'] })}
              disabled={bloque.bloqueado}
            >
              <option value="texto">Texto</option>
              <option value="texto_formato">Texto con formato</option>
              <option value="clausula">Cláusula</option>
            </select>
            <label style={{ display: 'flex', gap: '0.3rem', alignItems: 'center' }}>
              <input
                type="checkbox"
                checked={bloque.bloqueado}
                onChange={(e) => cambiar(indice, { bloqueado: e.target.checked })}
              />
              Bloqueado
            </label>
            <select
              value=""
              onChange={(e) => {
                if (e.target.value) insertarVariable(indice, e.target.value);
                e.target.value = '';
              }}
              disabled={bloque.bloqueado}
            >
              <option value="">Insertar variable…</option>
              {VARIABLES.map((v) => (
                <option key={v} value={v}>
                  {`{{${v}}}`}
                </option>
              ))}
            </select>
            <button
              className="boton peligro pequeno"
              disabled={props.bloques.length === 1 || bloque.bloqueado}
              onClick={() => props.onCambio(props.bloques.filter((_, i) => i !== indice))}
            >
              Quitar
            </button>
          </div>
          <textarea
            rows={3}
            value={bloque.contenido}
            onChange={(e) => cambiar(indice, { contenido: e.target.value })}
            disabled={bloque.bloqueado}
          />
        </div>
      ))}
      <button
        className="boton secundario pequeno"
        onClick={() =>
          props.onCambio([...props.bloques, { tipo: 'texto', contenido: '', bloqueado: false }])
        }
      >
        Agregar bloque
      </button>
    </Campo>
  );
}

function SeccionMarca(props: { marca: Marca; onGuardado: (mensaje: string) => void }) {
  const [campos, setCampos] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);

  async function guardar() {
    setError(null);
    try {
      const cuerpo: Record<string, string> = {};
      for (const [k, v] of Object.entries(campos)) if (v.trim()) cuerpo[k] = v.trim();
      await api.put('/v1/admin/marca', cuerpo);
      props.onGuardado('Tema de marca publicado: los documentos nuevos lo usan.');
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  const v = (campo: keyof Marca) => campos[campo] ?? props.marca[campo] ?? '';

  return (
    <div className="tarjeta">
      <h2>Tema de marca</h2>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      <div className="rejilla-2">
        <Campo etiqueta="Nombre en documentos">
          <input value={v('nombre')} onChange={(e) => setCampos((p) => ({ ...p, nombre: e.target.value }))} />
        </Campo>
        <Campo etiqueta="Subtítulo">
          <input
            value={v('subtitulo')}
            onChange={(e) => setCampos((p) => ({ ...p, subtitulo: e.target.value }))}
          />
        </Campo>
        <Campo etiqueta="Firma al pie">
          <input
            value={v('firma_pie')}
            onChange={(e) => setCampos((p) => ({ ...p, firma_pie: e.target.value }))}
          />
        </Campo>
        <Campo etiqueta="Color primario">
          <input
            value={v('color_primario')}
            onChange={(e) => setCampos((p) => ({ ...p, color_primario: e.target.value }))}
            placeholder="#F5B301"
          />
        </Campo>
        <Campo etiqueta="Color secundario">
          <input
            value={v('color_secundario')}
            onChange={(e) => setCampos((p) => ({ ...p, color_secundario: e.target.value }))}
            placeholder="#3A3A3A"
          />
        </Campo>
        <Campo etiqueta="Color oscuro">
          <input
            value={v('color_oscuro')}
            onChange={(e) => setCampos((p) => ({ ...p, color_oscuro: e.target.value }))}
            placeholder="#0D0D0D"
          />
        </Campo>
      </div>
      <div className="fila-acciones">
        <button className="boton" onClick={guardar}>
          Publicar tema
        </button>
      </div>
    </div>
  );
}
