// Paquetes y promociones leídos de la API (RF-17, docs/03 §2). La sección comercial solo
// muestra Oro, Platino y Diamante: el Básico no se anuncia porque todo stand lo incluye por
// defecto (docs/11 §11.3). Si la API no responde se muestran los valores publicados del
// sitio, sin inventar nada.
import { useEffect, useState } from 'react';
import { apiPublica, dinero, type PaquetePublico, type PromocionPublica } from '../lib/api';
import '../styles/w4.css';

// Valores publicados vigentes del sitio (docs/11 §7.1): respaldo si la API no responde.
const RESPALDO: PaquetePublico[] = [
  {
    id: 'respaldo-oro', nombre: 'Oro', descripcion: 'Para empresas que buscan una presencia destacada en el pabellón.',
    precio: '1800.00', stands_incluidos: 1, aplica_a: 'stand', activo: true, orden: 1,
    beneficios: [
      { posicion_stand: 1, texto: 'Incluye 1 stand de 3 × 3 m', orden: 0 },
      { posicion_stand: 1, texto: 'Marca en volantes y afiches', orden: 1 },
      { posicion_stand: 1, texto: 'Presencia en la página web oficial del evento', orden: 2 },
      { posicion_stand: 1, texto: 'Presencia en las redes sociales del evento', orden: 3 },
    ],
  },
  {
    id: 'respaldo-platino', nombre: 'Platino', descripcion: 'Dupla tu presencia con dos stands y visibilidad preferente.',
    precio: '2850.00', stands_incluidos: 2, aplica_a: 'paquete', activo: true, orden: 2,
    beneficios: [
      { posicion_stand: 1, texto: 'Incluye 2 stands de 3 × 3 m', orden: 0 },
      { posicion_stand: 1, texto: 'Marca en volantes, afiches y merchandising', orden: 1 },
      { posicion_stand: 1, texto: 'Entrevista en medios oficiales del evento', orden: 2 },
      { posicion_stand: 1, texto: 'Presencia destacada en web y redes del evento', orden: 3 },
    ],
  },
  {
    id: 'respaldo-diamante', nombre: 'Diamante', descripcion: 'La máxima exposición de la feria para tu marca.',
    precio: '3800.00', stands_incluidos: 3, aplica_a: 'paquete', activo: true, orden: 3,
    beneficios: [
      { posicion_stand: 1, texto: 'Incluye 3 stands de 3 × 3 m', orden: 0 },
      { posicion_stand: 1, texto: 'Marca principal en toda la campaña del evento', orden: 1 },
      { posicion_stand: 1, texto: 'Espacio de conferencia o presentación en agenda oficial', orden: 2 },
      { posicion_stand: 1, texto: 'Entrevista y contenido destacado en medios del evento', orden: 3 },
    ],
  },
];

export default function PackagesLive() {
  const [paquetes, setPaquetes] = useState<PaquetePublico[]>(RESPALDO);
  const [promociones, setPromociones] = useState<PromocionPublica[]>([]);
  const [enVivo, setEnVivo] = useState(false);

  useEffect(() => {
    apiPublica
      .paquetes()
      .then((lista) => {
        setPaquetes(lista.sort((a, b) => a.orden - b.orden));
        setEnVivo(true);
      })
      .catch(() => setEnVivo(false));
    apiPublica.promociones().then(setPromociones).catch(() => setPromociones([]));
  }, []);

  function elegir(nombre: string) {
    // Avisa al plano para que preseleccione este paquete (InteractivePlano lo escucha).
    window.dispatchEvent(new CustomEvent('expoinco:elegir-paquete', { detail: { nombre } }));
    document.getElementById('plano')?.scrollIntoView({ behavior: 'smooth' });
  }

  return (
    <section className="packages" id="paquetes">
      <div className="wrap">
        <div className="section-head">
          <span className="section-tag">Participación Comercial</span>
          <h2>Paquetes de Auspicio y Stands</h2>
          <p>
            Posiciona tu marca ante más de 25.000 tomadores de decisión, empresarios del sector
            inmobiliario, profesionales de la construcción e inversores.
          </p>
        </div>

        <div className="pkg-grid">
          {paquetes.map((paquete) => (
            <div
              className={`pkg-card ${paquete.nombre.toLowerCase() === 'platino' ? 'featured' : ''}`}
              key={paquete.id}
            >
              <div className="pkg-name">{paquete.nombre.toUpperCase()}</div>
              <div className="pkg-price">{dinero(paquete.precio)}</div>
              <div className="pkg-desc">{paquete.descripcion ?? ''}</div>
              <ul className="pkg-feats">
                {paquete.beneficios
                  .slice()
                  .sort((a, b) => a.orden - b.orden)
                  .map((beneficio, i) => (
                    <li key={i}>{beneficio.texto}</li>
                  ))}
              </ul>
              <button
                type="button"
                className={`btn ${paquete.nombre.toLowerCase() === 'platino' ? 'btn-primary' : 'btn-outline'}`}
                style={{ width: '100%', justifyContent: 'center' }}
                onClick={() => elegir(paquete.nombre)}
              >
                Elegir Paquete {paquete.nombre}
              </button>
            </div>
          ))}
        </div>

        {/* El Básico no se anuncia: todo stand lo incluye por defecto (docs/11 §11.3, D2). */}
        <p style={{ textAlign: 'center', marginTop: '14px', opacity: 0.8, fontSize: '0.9rem' }}>
          Todo stand incluye el paquete Básico: panelería, energía eléctrica, limpieza, seguridad
          y cenefa. Puedes mejorar a Oro al elegir tu stand en el plano.
          {enVivo ? null : ' (Precios publicados; el plano en vivo se carga aparte.)'}
        </p>

        {promociones.length > 0 ? (
          <div className="w4-promo-strip" aria-label="Promociones vigentes">
            {promociones.map((promocion) => (
              <span className="w4-promo" key={promocion.id}>
                <strong>{promocion.nombre}:</strong>{' '}
                {promocion.tipo === 'porcentaje'
                  ? `${Number(promocion.valor)} % de rebaja`
                  : `${dinero(promocion.valor)} de rebaja`}
                {promocion.detalle ? ` · ${promocion.detalle}` : ''}
              </span>
            ))}
          </div>
        ) : null}
      </div>
    </section>
  );
}
