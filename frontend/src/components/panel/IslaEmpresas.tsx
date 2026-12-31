// Empresas (docs/03 §1, RF-02): lista con filtros, alta, ficha flotante con resumen,
// seguimiento, reasignar/descartar/limpiar, importación CSV en 4 pasos y exportación.
import { useCallback, useEffect, useMemo, useState } from 'react';
import { api, descargarConSesion } from '../../lib/panel/api';
import PanelShell from './PanelShell';
import { Aviso, Campo, Cargando, Insignia, Modal, fechaHora, mensajeDeError } from './ui';

interface Contacto {
  id: string;
  nombre: string;
  cargo: string | null;
  correo: string | null;
  whatsapp: string | null;
  principal: boolean;
}

interface Empresa {
  id: string;
  razon_social: string;
  nit: string | null;
  rubro_id: string | null;
  correo: string | null;
  whatsapp: string | null;
  telefono: string | null;
  pais: string;
  departamento: string | null;
  ciudad: string | null;
  propietario_id: string | null;
  origen: string;
  estado: 'activa' | 'descartada' | string;
  motivo_descarte: string | null;
  creado_en: string;
  contactos: Contacto[];
  sin_seguimiento: boolean;
}

interface Seguimiento {
  id: string;
  tipo: string;
  resultado: string | null;
  fecha: string;
  oculto: boolean;
}

interface Ficha {
  empresa: Empresa;
  seguimiento: Seguimiento[];
  ventas: { id: string; codigo: string; fase: string; total: string; fecha: string }[];
  sin_seguimiento: boolean;
}

interface Ejecutivo {
  id: string;
  correo: string;
  nombre: string | null;
  estado: string;
}

interface Rubro {
  id: string;
  nombre: string;
  activo: boolean;
}

const TIPOS_SEGUIMIENTO = [
  'invitacion', 'constancia', 'propuesta', 'contrato', 'nutricion', 'llamada', 'reunion', 'whatsapp',
];

export default function IslaEmpresas() {
  const [empresas, setEmpresas] = useState<Empresa[] | null>(null);
  const [ejecutivos, setEjecutivos] = useState<Ejecutivo[]>([]);
  const [rubros, setRubros] = useState<Rubro[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);
  const [busqueda, setBusqueda] = useState('');
  const [filtroEstado, setFiltroEstado] = useState('');
  const [soloSinAsignar, setSoloSinAsignar] = useState(false);
  const [nueva, setNueva] = useState(false);
  const [importar, setImportar] = useState(false);
  const [fichaId, setFichaId] = useState<string | null>(null);

  const cargar = useCallback(async () => {
    try {
      const parametros = new URLSearchParams();
      if (busqueda.trim()) parametros.set('busqueda', busqueda.trim());
      if (filtroEstado) parametros.set('estado', filtroEstado);
      if (soloSinAsignar) parametros.set('sin_asignar', 'true');
      parametros.set('limite', '300');
      const [lista, usuarios, listaRubros] = await Promise.all([
        api.get<Empresa[]>(`/v1/empresas?${parametros.toString()}`),
        api.get<Ejecutivo[]>('/v1/admin/usuarios?rol=ejecutivo&limite=200'),
        api.get<Rubro[]>('/v1/rubros'),
      ]);
      setEmpresas(lista);
      setEjecutivos(usuarios);
      setRubros(listaRubros);
      setError(null);
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }, [busqueda, filtroEstado, soloSinAsignar]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  const nombreEjecutivo = useCallback(
    (id: string | null) => {
      if (!id) return null;
      const ejecutivo = ejecutivos.find((e) => e.id === id);
      return ejecutivo ? ejecutivo.nombre ?? ejecutivo.correo : id.slice(0, 8);
    },
    [ejecutivos],
  );

  const nombreRubro = useCallback(
    (id: string | null) => (id ? rubros.find((r) => r.id === id)?.nombre ?? '—' : '—'),
    [rubros],
  );

  async function exportarCsv() {
    try {
      const blob = await descargarConSesion('/v1/empresas/exportar');
      const url = URL.createObjectURL(blob);
      const enlace = document.createElement('a');
      enlace.href = url;
      enlace.download = 'empresas.csv';
      enlace.click();
      URL.revokeObjectURL(url);
      setExito('Exportación descargada.');
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  async function descargarModelo() {
    try {
      const blob = await descargarConSesion('/v1/empresas/modelo-csv');
      const url = URL.createObjectURL(blob);
      const enlace = document.createElement('a');
      enlace.href = url;
      enlace.download = 'modelo-empresas.csv';
      enlace.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  return (
    <PanelShell activo="/panel/empresas">
      <div className="encabezado-pagina">
        <h1>Empresas</h1>
        <div className="fila-acciones">
          <button className="boton secundario" onClick={descargarModelo}>
            Descargar modelo CSV
          </button>
          <button className="boton secundario" onClick={() => setImportar(true)}>
            Importar
          </button>
          <button className="boton secundario" onClick={exportarCsv}>
            Exportar
          </button>
          <button className="boton" onClick={() => setNueva(true)}>
            Nueva empresa
          </button>
        </div>
      </div>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      {exito ? <Aviso tipo="exito">{exito}</Aviso> : null}

      <div className="tarjeta">
        <div className="fila-acciones" style={{ marginBottom: '1rem' }}>
          <input
            placeholder="Buscar por razón social o correo"
            value={busqueda}
            onChange={(e) => setBusqueda(e.target.value)}
            style={{ minWidth: '16rem' }}
          />
          <select value={filtroEstado} onChange={(e) => setFiltroEstado(e.target.value)}>
            <option value="">Todos los estados</option>
            <option value="activa">Activas</option>
            <option value="descartada">Descartadas</option>
          </select>
          <label style={{ display: 'flex', gap: '0.4rem', alignItems: 'center' }}>
            <input
              type="checkbox"
              checked={soloSinAsignar}
              onChange={(e) => setSoloSinAsignar(e.target.checked)}
            />
            Sin asignar
          </label>
        </div>

        {empresas === null ? (
          <Cargando />
        ) : empresas.length === 0 ? (
          <p className="tenue">No hay empresas con ese filtro.</p>
        ) : (
          <div className="tabla-envoltura">
            <table className="tabla">
              <thead>
                <tr>
                  <th>Empresa</th>
                  <th>Rubro</th>
                  <th>Ejecutivo</th>
                  <th>Seguimiento</th>
                  <th>Estado</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {empresas.map((empresa) => (
                  <tr key={empresa.id}>
                    <td>
                      <strong>{empresa.razon_social}</strong>
                      <div className="tenue">{empresa.correo ?? empresa.whatsapp ?? '—'}</div>
                    </td>
                    <td>{nombreRubro(empresa.rubro_id)}</td>
                    <td>
                      {empresa.propietario_id ? (
                        nombreEjecutivo(empresa.propietario_id)
                      ) : (
                        <Insignia color="dorada">Sin asignar</Insignia>
                      )}
                    </td>
                    <td>
                      {empresa.sin_seguimiento ? (
                        <span className="tenue">Sin seguimiento</span>
                      ) : (
                        'Con seguimiento'
                      )}
                    </td>
                    <td>
                      <Insignia color={empresa.estado === 'activa' ? 'verde' : 'gris'}>
                        {empresa.estado === 'activa' ? 'Activa' : 'Descartada'}
                      </Insignia>
                    </td>
                    <td>
                      <button className="boton secundario pequeno" onClick={() => setFichaId(empresa.id)}>
                        Ficha
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {nueva ? (
        <ModalEmpresa
          ejecutivos={ejecutivos.filter((e) => e.estado === 'activo')}
          rubros={rubros.filter((r) => r.activo)}
          onCerrar={() => setNueva(false)}
          onListado={(mensaje) => {
            setNueva(false);
            setExito(mensaje);
            cargar();
          }}
        />
      ) : null}

      {importar ? (
        <ModalImportar
          ejecutivos={ejecutivos.filter((e) => e.estado === 'activo')}
          onCerrar={() => setImportar(false)}
          onListado={(mensaje) => {
            setImportar(false);
            setExito(mensaje);
            cargar();
          }}
        />
      ) : null}

      {fichaId ? (
        <PanelFicha
          empresaId={fichaId}
          ejecutivos={ejecutivos.filter((e) => e.estado === 'activo')}
          rubros={rubros}
          nombreEjecutivo={nombreEjecutivo}
          onCerrar={() => setFichaId(null)}
          onCambio={(mensaje) => {
            setExito(mensaje);
            cargar();
          }}
        />
      ) : null}
    </PanelShell>
  );
}

function ModalEmpresa(props: {
  ejecutivos: Ejecutivo[];
  rubros: Rubro[];
  onCerrar: () => void;
  onListado: (mensaje: string) => void;
}) {
  const [razonSocial, setRazonSocial] = useState('');
  const [correo, setCorreo] = useState('');
  const [whatsapp, setWhatsapp] = useState('');
  const [telefono, setTelefono] = useState('');
  const [nit, setNit] = useState('');
  const [rubroId, setRubroId] = useState('');
  const [pais, setPais] = useState('Bolivia');
  const [departamento, setDepartamento] = useState('');
  const [ciudad, setCiudad] = useState('');
  const [contactoNombre, setContactoNombre] = useState('');
  const [contactoCargo, setContactoCargo] = useState('');
  const [asignacion, setAsignacion] = useState<'automatica' | 'sin_asignar' | string>('automatica');
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function guardar() {
    setEnviando(true);
    setError(null);
    try {
      await api.post('/v1/empresas', {
        razon_social: razonSocial,
        correo: correo || null,
        whatsapp: whatsapp || null,
        telefono: telefono || null,
        nit: nit || null,
        rubro_id: rubroId || null,
        pais,
        departamento: departamento || null,
        ciudad: ciudad || null,
        contacto_nombre: contactoNombre || null,
        contacto_cargo: contactoCargo || null,
        ejecutivo_id: asignacion !== 'automatica' && asignacion !== 'sin_asignar' ? asignacion : null,
        sin_asignar: asignacion === 'sin_asignar',
      });
      props.onListado(`Empresa ${razonSocial} creada.`);
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Modal titulo="Nueva empresa" onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      <div className="rejilla-2">
        <Campo etiqueta="Razón social*">
          <input value={razonSocial} onChange={(e) => setRazonSocial(e.target.value)} maxLength={200} />
        </Campo>
        <Campo etiqueta="NIT">
          <input value={nit} onChange={(e) => setNit(e.target.value)} maxLength={30} />
        </Campo>
      </div>
      <div className="rejilla-2">
        <Campo etiqueta="Correo*" ayuda="Correo o WhatsApp, al menos uno (RF-50).">
          <input type="email" value={correo} onChange={(e) => setCorreo(e.target.value)} />
        </Campo>
        <Campo etiqueta="WhatsApp">
          <input value={whatsapp} onChange={(e) => setWhatsapp(e.target.value)} placeholder="+59170000000" />
        </Campo>
      </div>
      <div className="rejilla-2">
        <Campo etiqueta="Teléfono">
          <input value={telefono} onChange={(e) => setTelefono(e.target.value)} />
        </Campo>
        <Campo etiqueta="Rubro">
          <select value={rubroId} onChange={(e) => setRubroId(e.target.value)}>
            <option value="">Sin rubro</option>
            {props.rubros.map((r) => (
              <option key={r.id} value={r.id}>
                {r.nombre}
              </option>
            ))}
          </select>
        </Campo>
      </div>
      <div className="rejilla-2">
        <Campo etiqueta="País*">
          <input value={pais} onChange={(e) => setPais(e.target.value)} maxLength={80} />
        </Campo>
        <Campo etiqueta="Departamento">
          <input value={departamento} onChange={(e) => setDepartamento(e.target.value)} />
        </Campo>
      </div>
      <div className="rejilla-2">
        <Campo etiqueta="Ciudad">
          <input value={ciudad} onChange={(e) => setCiudad(e.target.value)} />
        </Campo>
        <Campo etiqueta="Asignación" ayuda="Automática: al ejecutivo activo con menor cartera (docs/07).">
          <select value={asignacion} onChange={(e) => setAsignacion(e.target.value)}>
            <option value="automatica">Automática (menor cartera)</option>
            <option value="sin_asignar">Dejar sin asignar</option>
            {props.ejecutivos.map((e) => (
              <option key={e.id} value={e.id}>
                {e.nombre ?? e.correo}
              </option>
            ))}
          </select>
        </Campo>
      </div>
      <div className="rejilla-2">
        <Campo etiqueta="Nombre del contacto">
          <input value={contactoNombre} onChange={(e) => setContactoNombre(e.target.value)} />
        </Campo>
        <Campo etiqueta="Cargo del contacto">
          <input value={contactoCargo} onChange={(e) => setContactoCargo(e.target.value)} />
        </Campo>
      </div>
      <div className="modal-acciones">
        <button className="boton secundario" onClick={props.onCerrar}>
          Cancelar
        </button>
        <button className="boton" onClick={guardar} disabled={enviando || !razonSocial}>
          {enviando ? 'Guardando…' : 'Crear empresa'}
        </button>
      </div>
    </Modal>
  );
}

function ModalImportar(props: {
  ejecutivos: Ejecutivo[];
  onCerrar: () => void;
  onListado: (mensaje: string) => void;
}) {
  // Importación en 4 pasos de docs/03: carga, asignación, vista previa y confirmación.
  const [paso, setPaso] = useState<1 | 2 | 3 | 4>(1);
  const [contenido, setContenido] = useState('');
  const [nombreArchivo, setNombreArchivo] = useState('');
  const [modo, setModo] = useState<'equitativa' | 'fija' | 'sin_asignar'>('equitativa');
  const [ejecutivoId, setEjecutivoId] = useState('');
  const [previa, setPrevia] = useState<RespuestaImportacion | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  interface RespuestaImportacion {
    validas: number;
    duplicadas: number;
    errores: { linea: number; motivo: string }[];
    creadas: number;
    modo_asignacion: string;
    confirmada: boolean;
  }

  async function leerArchivo(archivo: File | null) {
    if (!archivo) return;
    if (archivo.size > 5 * 1024 * 1024) {
      setError('El archivo supera 5 MB (docs/03).');
      return;
    }
    setNombreArchivo(archivo.name);
    setContenido(await archivo.text());
    setError(null);
  }

  async function previsualizar() {
    setEnviando(true);
    setError(null);
    try {
      const respuesta = await api.post<RespuestaImportacion>('/v1/empresas/importar', {
        contenido,
        modo_asignacion: modo,
        ejecutivo_id: modo === 'fija' ? ejecutivoId : null,
        confirmar: false,
      });
      setPrevia(respuesta);
      setPaso(3);
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setEnviando(false);
    }
  }

  async function confirmar() {
    setEnviando(true);
    setError(null);
    try {
      const respuesta = await api.post<RespuestaImportacion>('/v1/empresas/importar', {
        contenido,
        modo_asignacion: modo,
        ejecutivo_id: modo === 'fija' ? ejecutivoId : null,
        confirmar: true,
      });
      props.onListado(
        `Importación completada: ${respuesta.creadas} empresas creadas, ` +
          `${respuesta.duplicadas} duplicadas omitidas, ${respuesta.errores.length} con error.`,
      );
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Modal titulo={`Importar empresas · paso ${paso} de 4`} onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}

      {paso === 1 ? (
        <>
          <Aviso tipo="info">
            Descargue el modelo CSV desde la lista de empresas. Columnas: empresa, rubro, nombre
            del contacto, cargo, correo, WhatsApp, teléfono, ciudad, país. Máximo 5 MB.
          </Aviso>
          <Campo etiqueta="Archivo CSV*">
            <input type="file" accept=".csv,text/csv" onChange={(e) => leerArchivo(e.target.files?.[0] ?? null)} />
          </Campo>
          {nombreArchivo ? <p className="tenue">Cargado: {nombreArchivo}</p> : null}
          <div className="modal-acciones">
            <button className="boton secundario" onClick={props.onCerrar}>
              Cancelar
            </button>
            <button className="boton" onClick={() => setPaso(2)} disabled={!contenido}>
              Siguiente
            </button>
          </div>
        </>
      ) : null}

      {paso === 2 ? (
        <>
          <Campo etiqueta="Repartir las empresas">
            <select value={modo} onChange={(e) => setModo(e.target.value as typeof modo)}>
              <option value="equitativa">Por menor cartera (equitativa)</option>
              <option value="fija">Asigne a un ejecutivo</option>
              <option value="sin_asignar">Dejar sin asignar</option>
            </select>
          </Campo>
          {modo === 'fija' ? (
            <Campo etiqueta="Ejecutivo*">
              <select value={ejecutivoId} onChange={(e) => setEjecutivoId(e.target.value)}>
                <option value="">Elija un ejecutivo</option>
                {props.ejecutivos.map((e) => (
                  <option key={e.id} value={e.id}>
                    {e.nombre ?? e.correo}
                  </option>
                ))}
              </select>
            </Campo>
          ) : null}
          <div className="modal-acciones">
            <button className="boton secundario" onClick={() => setPaso(1)}>
              Atrás
            </button>
            <button className="boton" onClick={previsualizar} disabled={enviando || (modo === 'fija' && !ejecutivoId)}>
              {enviando ? 'Analizando…' : 'Ver vista previa'}
            </button>
          </div>
        </>
      ) : null}

      {paso === 3 && previa ? (
        <>
          <div className="rejilla">
            <div>
              <div className="tenue">Válidas</div>
              <div style={{ fontSize: '1.4rem', fontWeight: 700 }}>{previa.validas}</div>
            </div>
            <div>
              <div className="tenue">Duplicadas</div>
              <div style={{ fontSize: '1.4rem', fontWeight: 700 }}>{previa.duplicadas}</div>
            </div>
            <div>
              <div className="tenue">Errores</div>
              <div style={{ fontSize: '1.4rem', fontWeight: 700 }}>{previa.errores.length}</div>
            </div>
          </div>
          {previa.errores.length > 0 ? (
            <div className="tabla-envoltura" style={{ maxHeight: '12rem', overflowY: 'auto' }}>
              <table className="tabla">
                <thead>
                  <tr>
                    <th>Línea</th>
                    <th>Motivo</th>
                  </tr>
                </thead>
                <tbody>
                  {previa.errores.map((e) => (
                    <tr key={e.linea}>
                      <td>{e.linea}</td>
                      <td>{e.motivo}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : null}
          <Aviso tipo="info">La vista previa no guardó nada. Confirme para importar las válidas.</Aviso>
          <div className="modal-acciones">
            <button className="boton secundario" onClick={() => setPaso(2)}>
              Atrás
            </button>
            <button className="boton" onClick={() => setPaso(4)}>
              Siguiente
            </button>
          </div>
        </>
      ) : null}

      {paso === 4 && previa ? (
        <>
          <Aviso tipo="info">
            Se crearán {previa.validas} empresas con asignación{' '}
            {modo === 'equitativa' ? 'equitativa por menor cartera' : modo === 'fija' ? 'fija' : 'sin asignar'};{' '}
            {previa.duplicadas} duplicadas se omitirán.
          </Aviso>
          <div className="modal-acciones">
            <button className="boton secundario" onClick={() => setPaso(3)}>
              Atrás
            </button>
            <button className="boton" onClick={confirmar} disabled={enviando || previa.validas === 0}>
              {enviando ? 'Importando…' : 'Confirmar importación'}
            </button>
          </div>
        </>
      ) : null}
    </Modal>
  );
}

function PanelFicha(props: {
  empresaId: string;
  ejecutivos: Ejecutivo[];
  rubros: Rubro[];
  nombreEjecutivo: (id: string | null) => string | null;
  onCerrar: () => void;
  onCambio: (mensaje: string) => void;
}) {
  const [ficha, setFicha] = useState<Ficha | null>(null);
  const [pestana, setPestana] = useState<'resumen' | 'seguimiento' | 'reasignar'>('resumen');
  const [error, setError] = useState<string | null>(null);
  const [destinoReasignar, setDestinoReasignar] = useState('');
  const [motivoDescarte, setMotivoDescarte] = useState('');
  const [tipoSeguimiento, setTipoSeguimiento] = useState('llamada');
  const [resultadoSeguimiento, setResultadoSeguimiento] = useState('');
  const [ocupado, setOcupado] = useState(false);

  const cargar = useCallback(async () => {
    try {
      setFicha(await api.get<Ficha>(`/v1/empresas/${props.empresaId}`));
      setError(null);
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }, [props.empresaId]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  const nombreRubro = useMemo(
    () => (id: string | null) => (id ? props.rubros.find((r) => r.id === id)?.nombre ?? '—' : '—'),
    [props.rubros],
  );

  async function ejecutar(accion: () => Promise<unknown>, mensaje: string) {
    setOcupado(true);
    setError(null);
    try {
      await accion();
      await cargar();
      props.onCambio(mensaje);
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setOcupado(false);
    }
  }

  const empresa = ficha?.empresa;

  return (
    <Modal titulo={empresa ? empresa.razon_social : 'Ficha de empresa'} onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      {!ficha || !empresa ? (
        <Cargando />
      ) : (
        <>
          <div className="pestañas">
            <button className={pestana === 'resumen' ? 'activa' : ''} onClick={() => setPestana('resumen')}>
              Resumen
            </button>
            <button
              className={pestana === 'seguimiento' ? 'activa' : ''}
              onClick={() => setPestana('seguimiento')}
            >
              Seguimiento
            </button>
            <button
              className={pestana === 'reasignar' ? 'activa' : ''}
              onClick={() => setPestana('reasignar')}
            >
              Reasignar
            </button>
          </div>

          {pestana === 'resumen' ? (
            <div className="rejilla-2">
              <div>
                <div className="tenue">Razón social</div>
                {empresa.razon_social}
              </div>
              <div>
                <div className="tenue">NIT</div>
                {empresa.nit ?? '—'}
              </div>
              <div>
                <div className="tenue">Contacto</div>
                {empresa.contactos[0]
                  ? `${empresa.contactos[0].nombre}${empresa.contactos[0].cargo ? ` · ${empresa.contactos[0].cargo}` : ''}`
                  : '—'}
              </div>
              <div>
                <div className="tenue">Rubro</div>
                {nombreRubro(empresa.rubro_id)}
              </div>
              <div>
                <div className="tenue">Correo</div>
                {empresa.correo ?? '—'}
              </div>
              <div>
                <div className="tenue">WhatsApp</div>
                {empresa.whatsapp ?? '—'}
              </div>
              <div>
                <div className="tenue">País · Departamento · Ciudad</div>
                {[empresa.pais, empresa.departamento, empresa.ciudad].filter(Boolean).join(' · ')}
              </div>
              <div>
                <div className="tenue">Ejecutivo</div>
                {empresa.propietario_id ? props.nombreEjecutivo(empresa.propietario_id) : 'Sin asignar'}
              </div>
              <div>
                <div className="tenue">Origen</div>
                {empresa.origen}
              </div>
              <div>
                <div className="tenue">Estado</div>
                <Insignia color={empresa.estado === 'activa' ? 'verde' : 'gris'}>
                  {empresa.estado === 'activa' ? 'Activa' : 'Descartada'}
                </Insignia>
                {empresa.motivo_descarte ? <div className="tenue">{empresa.motivo_descarte}</div> : null}
              </div>
            </div>
          ) : null}

          {pestana === 'seguimiento' ? (
            <>
              <div className="fila-acciones" style={{ marginBottom: '0.8rem' }}>
                <select value={tipoSeguimiento} onChange={(e) => setTipoSeguimiento(e.target.value)}>
                  {TIPOS_SEGUIMIENTO.map((t) => (
                    <option key={t} value={t}>
                      {t}
                    </option>
                  ))}
                </select>
                <input
                  placeholder="Resultado (opcional)"
                  value={resultadoSeguimiento}
                  onChange={(e) => setResultadoSeguimiento(e.target.value)}
                  style={{ flex: 1 }}
                />
                <button
                  className="boton pequeno"
                  disabled={ocupado}
                  onClick={() =>
                    ejecutar(
                      () =>
                        api.post(`/v1/empresas/${empresa.id}/seguimiento`, {
                          tipo: tipoSeguimiento,
                          resultado: resultadoSeguimiento || null,
                        }),
                      'Seguimiento registrado.',
                    )
                  }
                >
                  Registrar
                </button>
              </div>
              {ficha.seguimiento.length === 0 ? (
                <p className="tenue">Sin seguimientos todavía.</p>
              ) : (
                <div className="tabla-envoltura" style={{ maxHeight: '12rem', overflowY: 'auto' }}>
                  <table className="tabla">
                    <thead>
                      <tr>
                        <th>Tipo</th>
                        <th>Resultado</th>
                        <th>Fecha</th>
                      </tr>
                    </thead>
                    <tbody>
                      {ficha.seguimiento.map((s) => (
                        <tr key={s.id}>
                          <td>{s.tipo}</td>
                          <td>{s.resultado ?? '—'}</td>
                          <td>{fechaHora(s.fecha)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
              {ficha.ventas.length > 0 ? (
                <>
                  <h3 style={{ marginTop: '1rem' }}>Ventas</h3>
                  <ul>
                    {ficha.ventas.map((v) => (
                      <li key={v.id}>
                        <span className="mono">{v.codigo}</span> · {v.fase} · {v.total} ·{' '}
                        {fechaHora(v.fecha)}
                      </li>
                    ))}
                  </ul>
                </>
              ) : null}
            </>
          ) : null}

          {pestana === 'reasignar' ? (
            <>
              <Campo etiqueta="Reasignar a">
                <div className="fila-acciones">
                  <select value={destinoReasignar} onChange={(e) => setDestinoReasignar(e.target.value)}>
                    <option value="">Sin asignar</option>
                    {props.ejecutivos.map((e) => (
                      <option key={e.id} value={e.id}>
                        {e.nombre ?? e.correo}
                      </option>
                    ))}
                  </select>
                  <button
                    className="boton pequeno"
                    disabled={ocupado}
                    onClick={() =>
                      ejecutar(
                        () =>
                          api.post(`/v1/empresas/${empresa.id}/reasignar`, {
                            ejecutivo_id: destinoReasignar || null,
                          }),
                        'Empresa reasignada.',
                      )
                    }
                  >
                    Reasignar
                  </button>
                </div>
              </Campo>
              <Campo etiqueta="Descartar con motivo">
                <div className="fila-acciones">
                  <input
                    value={motivoDescarte}
                    onChange={(e) => setMotivoDescarte(e.target.value)}
                    maxLength={400}
                    style={{ flex: 1 }}
                  />
                  <button
                    className="boton peligro pequeno"
                    disabled={ocupado || !motivoDescarte.trim() || empresa.estado === 'descartada'}
                    onClick={() =>
                      ejecutar(
                        () =>
                          api.post(`/v1/empresas/${empresa.id}/descartar`, { motivo: motivoDescarte }),
                        'Empresa descartada.',
                      )
                    }
                  >
                    Descartar
                  </button>
                </div>
              </Campo>
              <Campo etiqueta="Limpiar seguimiento" ayuda="Deja la empresa como «Sin seguimiento» (docs/03).">
                <button
                  className="boton secundario pequeno"
                  disabled={ocupado}
                  onClick={() =>
                    ejecutar(
                      () => api.post(`/v1/empresas/${empresa.id}/limpiar-seguimiento`, {}),
                      'Seguimiento limpiado.',
                    )
                  }
                >
                  Limpiar seguimiento
                </button>
              </Campo>
            </>
          ) : null}
        </>
      )}
      <div className="modal-acciones">
        <button className="boton secundario" onClick={props.onCerrar}>
          Cerrar
        </button>
      </div>
    </Modal>
  );
}
