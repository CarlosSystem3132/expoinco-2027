// Cuentas bancarias y QR (docs/03 «Cuentas y QR», RF-34): registro, edición, activación,
// imagen QR (PNG/JPG con acceso privado, RNF-10) y alerta de QR por vencer.
import { useCallback, useEffect, useState } from 'react';
import { api, descargarConSesion } from '../../lib/panel/api';
import PanelShell from './PanelShell';
import { Aviso, Campo, Cargando, Insignia, Modal, fechaHora, mensajeDeError } from './ui';

interface Cuenta {
  id: string;
  banco: string;
  titular: string;
  numero: string;
  tipo_cuenta: string;
  moneda: string;
  imagen_qr: string | null;
  qr_vence: string | null;
  instrucciones: string | null;
  activa: boolean;
  orden: number;
  qr_por_vencer: boolean;
}

export default function IslaCuentasQR() {
  const [cuentas, setCuentas] = useState<Cuenta[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);
  const [editando, setEditando] = useState<Cuenta | 'nueva' | null>(null);
  const [vistaQr, setVistaQr] = useState<{ cuenta: Cuenta; url: string } | null>(null);

  const cargar = useCallback(async () => {
    try {
      setCuentas(await api.get<Cuenta[]>('/v1/admin/cuentas'));
      setError(null);
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function verQr(cuenta: Cuenta) {
    if (!cuenta.imagen_qr) return;
    try {
      const blob = await descargarConSesion(`/v1/archivos/${cuenta.imagen_qr}`);
      setVistaQr({ cuenta, url: URL.createObjectURL(blob) });
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  async function activar(cuenta: Cuenta) {
    try {
      await api.post(`/v1/admin/cuentas/${cuenta.id}/activacion?activa=${!cuenta.activa}`);
      setExito(`Cuenta ${cuenta.banco} ${cuenta.activa ? 'desactivada' : 'activada'}. La app solo consume las activas (RF-35).`);
      cargar();
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  return (
    <PanelShell activo="/panel/configuracion">
      <div className="encabezado-pagina">
        <h1>Cuentas y QR de pago</h1>
        <div className="fila-acciones">
          <a className="boton secundario" href="/panel/configuracion">
            Volver a Configuración
          </a>
          <button className="boton" onClick={() => setEditando('nueva')}>
            Registrar cuenta
          </button>
        </div>
      </div>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      {exito ? <Aviso tipo="exito">{exito}</Aviso> : null}
      <Aviso tipo="info">
        La app del ejecutivo y el ChatBot solo consumen las cuentas activas (RF-35). La imagen QR
        es un archivo privado PNG o JPG (RNF-10) y la alerta de «QR por vencer» salta 7 días
        antes del vencimiento.
      </Aviso>

      <div className="tarjeta">
        {cuentas === null ? (
          <Cargando />
        ) : cuentas.length === 0 ? (
          <p className="tenue">Todavía no hay cuentas registradas. Los pagos no pueden ofrecerse hasta registrar al menos una.</p>
        ) : (
          <div className="tabla-envoltura">
            <table className="tabla">
              <thead>
                <tr>
                  <th>Banco</th>
                  <th>Titular</th>
                  <th>Número</th>
                  <th>Tipo · Moneda</th>
                  <th>QR</th>
                  <th>Vence QR</th>
                  <th>Estado</th>
                  <th>Acciones</th>
                </tr>
              </thead>
              <tbody>
                {cuentas.map((cuenta) => (
                  <tr key={cuenta.id}>
                    <td>
                      <strong>{cuenta.banco}</strong>
                      {cuenta.instrucciones ? <div className="tenue">{cuenta.instrucciones}</div> : null}
                    </td>
                    <td>{cuenta.titular}</td>
                    <td className="mono">{cuenta.numero}</td>
                    <td>
                      {cuenta.tipo_cuenta} · {cuenta.moneda}
                    </td>
                    <td>
                      {cuenta.imagen_qr ? (
                        <button className="boton secundario pequeno" onClick={() => verQr(cuenta)}>
                          Ver QR
                        </button>
                      ) : (
                        <span className="tenue">Sin imagen</span>
                      )}
                    </td>
                    <td>
                      {cuenta.qr_vence ? (
                        <>
                          {cuenta.qr_vence}
                          {cuenta.qr_por_vencer ? (
                            <div>
                              <Insignia color="dorada">Por vencer</Insignia>
                            </div>
                          ) : null}
                        </>
                      ) : (
                        '—'
                      )}
                    </td>
                    <td>
                      <Insignia color={cuenta.activa ? 'verde' : 'gris'}>
                        {cuenta.activa ? 'Activa' : 'Inactiva'}
                      </Insignia>
                    </td>
                    <td>
                      <div className="fila-acciones">
                        <button className="boton secundario pequeno" onClick={() => setEditando(cuenta)}>
                          Editar
                        </button>
                        <button className="boton secundario pequeno" onClick={() => activar(cuenta)}>
                          {cuenta.activa ? 'Desactivar' : 'Activar'}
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
        <ModalCuenta
          cuenta={editando === 'nueva' ? null : editando}
          onCerrar={() => setEditando(null)}
          onListado={(mensaje) => {
            setEditando(null);
            setExito(mensaje);
            cargar();
          }}
        />
      ) : null}

      {vistaQr ? (
        <Modal titulo={`QR de ${vistaQr.cuenta.banco}`} onCerrar={() => setVistaQr(null)}>
          <img className="qr-vista" src={vistaQr.url} alt={`QR de ${vistaQr.cuenta.banco}`} />
          <div className="modal-acciones">
            <button className="boton secundario" onClick={() => setVistaQr(null)}>
              Cerrar
            </button>
          </div>
        </Modal>
      ) : null}
    </PanelShell>
  );
}

function ModalCuenta(props: {
  cuenta: Cuenta | null;
  onCerrar: () => void;
  onListado: (mensaje: string) => void;
}) {
  const editando = props.cuenta !== null;
  const [banco, setBanco] = useState(props.cuenta?.banco ?? '');
  const [titular, setTitular] = useState(props.cuenta?.titular ?? '');
  const [numero, setNumero] = useState(props.cuenta?.numero ?? '');
  const [tipoCuenta, setTipoCuenta] = useState(props.cuenta?.tipo_cuenta ?? 'Cuenta corriente');
  const [moneda, setMoneda] = useState(props.cuenta?.moneda ?? 'USD');
  const [qrVence, setQrVence] = useState(props.cuenta?.qr_vence ?? '');
  const [instrucciones, setInstrucciones] = useState(props.cuenta?.instrucciones ?? '');
  const [archivoQr, setArchivoQr] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function guardar() {
    setEnviando(true);
    setError(null);
    try {
      let imagenQr = props.cuenta?.imagen_qr ?? null;
      if (archivoQr) {
        const formulario = new FormData();
        formulario.append('archivo', archivoQr);
        const subido = await api.subir<{ id: string }>('/v1/archivos', formulario);
        imagenQr = subido.id;
      }
      const cuerpo = {
        banco,
        titular,
        numero,
        tipo_cuenta: tipoCuenta,
        moneda,
        imagen_qr: imagenQr,
        qr_vence: qrVence || null,
        instrucciones: instrucciones || null,
      };
      if (editando && props.cuenta) {
        await api.patch(`/v1/admin/cuentas/${props.cuenta.id}`, cuerpo);
        props.onListado(`Cuenta ${banco} actualizada.`);
      } else {
        await api.post('/v1/admin/cuentas', cuerpo);
        props.onListado(`Cuenta ${banco} registrada.`);
      }
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Modal titulo={editando ? `Editar cuenta ${props.cuenta?.banco}` : 'Registrar cuenta'} onCerrar={props.onCerrar}>
      {error ? <Aviso tipo="error">{error}</Aviso> : null}
      <div className="rejilla-2">
        <Campo etiqueta="Banco*">
          <input value={banco} onChange={(e) => setBanco(e.target.value)} maxLength={120} />
        </Campo>
        <Campo etiqueta="Titular*">
          <input value={titular} onChange={(e) => setTitular(e.target.value)} maxLength={160} />
        </Campo>
      </div>
      <div className="rejilla-2">
        <Campo etiqueta="Número de cuenta*">
          <input value={numero} onChange={(e) => setNumero(e.target.value)} maxLength={60} />
        </Campo>
        <Campo etiqueta="Tipo de cuenta*">
          <input value={tipoCuenta} onChange={(e) => setTipoCuenta(e.target.value)} maxLength={40} />
        </Campo>
      </div>
      <div className="rejilla-2">
        <Campo etiqueta="Moneda*">
          <select value={moneda} onChange={(e) => setMoneda(e.target.value)}>
            <option value="USD">USD</option>
            <option value="BOB">Bolivianos</option>
          </select>
        </Campo>
        <Campo etiqueta="Vencimiento del QR">
          <input type="date" value={qrVence} onChange={(e) => setQrVence(e.target.value)} />
        </Campo>
      </div>
      <Campo etiqueta="Imagen QR (PNG o JPG, máx. 5 MB)" ayuda="Archivo privado: solo se entrega con sesión.">
        <input
          type="file"
          accept="image/png,image/jpeg"
          onChange={(e) => setArchivoQr(e.target.files?.[0] ?? null)}
        />
      </Campo>
      <Campo etiqueta="Instrucciones para el cliente">
        <textarea value={instrucciones} onChange={(e) => setInstrucciones(e.target.value)} rows={2} maxLength={500} />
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
