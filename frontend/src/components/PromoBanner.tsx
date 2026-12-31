// Banner de promociones (petición del propietario, docs/15 entrada 20): cuando el Admin
// publica promociones activas y vigentes, la empresa que visita la página ve un banner
// destacado en la parte superior, debajo del menú. Si hay varias, rotan solas. Se puede
// cerrar y no vuelve a molestar en la misma visita, salvo que el Admin publique una nueva.
import { useEffect, useState } from 'react';
import { apiPublica, dinero, type PromocionPublica } from '../lib/api';
import '../styles/w4.css';

const CLAVE_SESION = 'expoinco_banner_cerrado';

export default function PromoBanner() {
  const [promociones, setPromociones] = useState<PromocionPublica[]>([]);
  const [indice, setIndice] = useState(0);
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    apiPublica
      .promociones()
      .then((lista) => {
        if (lista.length === 0) return;
        setPromociones(lista);
        // El cierre vale solo para estas promociones: una publicación nueva vuelve a mostrarse.
        const huella = lista.map((p) => p.id).sort().join('|');
        if (sessionStorage.getItem(CLAVE_SESION) !== huella) setVisible(true);
      })
      .catch(() => {
        // Sin API no se muestra banner: la página queda como está.
      });
  }, []);

  // Rotación suave cuando hay más de una promoción vigente.
  useEffect(() => {
    if (!visible || promociones.length < 2) return;
    const timer = window.setInterval(
      () => setIndice((i) => (i + 1) % promociones.length),
      6000,
    );
    return () => window.clearInterval(timer);
  }, [visible, promociones.length]);

  if (!visible || promociones.length === 0) return null;
  const promocion = promociones[indice % promociones.length];

  function cerrar() {
    const huella = promociones.map((p) => p.id).sort().join('|');
    sessionStorage.setItem(CLAVE_SESION, huella);
    setVisible(false);
  }

  return (
    <div className="w4-banner" role="region" aria-label="Promociones vigentes">
      <div className="w4-banner-contenido" key={promocion.id}>
        <span className="w4-banner-etiqueta">Promoción</span>
        <span className="w4-banner-texto">
          <strong>{promocion.nombre}</strong>{' '}
          {promocion.tipo === 'porcentaje'
            ? `· ${Number(promocion.valor)} % de rebaja`
            : `· ${dinero(promocion.valor)} de rebaja`}
          {promocion.detalle ? ` · ${promocion.detalle}` : ''}
          {promocion.hasta ? ` · hasta el ${new Date(`${promocion.hasta}T12:00:00`).toLocaleDateString('es-BO')}` : ''}
        </span>
        <a className="w4-banner-boton" href="#plano">
          Reservar ahora
        </a>
        {promociones.length > 1 ? (
          <span className="w4-banner-puntos" aria-hidden="true">
            {promociones.map((p, i) => (
              <span key={p.id} className={i === indice % promociones.length ? 'activo' : ''} />
            ))}
          </span>
        ) : null}
      </div>
      <button type="button" className="w4-banner-cerrar" onClick={cerrar} aria-label="Cerrar promoción">
        ✕
      </button>
    </div>
  );
}
