// Contenido del evento leído de la API (RF-17, docs/03 §2): fechas, sede y cuenta regresiva.
// La página publicada conserva sus textos como respaldo; esto los actualiza con lo que el
// Admin tenga configurado, sin reconstruir la web.
import { useEffect } from 'react';
import { apiPublica } from '../lib/api';
import { startCountdown } from '../utils/countdown';

const MESES = [
  'enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio',
  'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre',
];

function fechasLargas(inicio: string, fin: string): string {
  const a = new Date(`${inicio}T12:00:00`);
  const b = new Date(`${fin}T12:00:00`);
  if (a.getMonth() === b.getMonth()) {
    return `${a.getDate()} al ${b.getDate()} de ${MESES[a.getMonth()]} de ${a.getFullYear()}`;
  }
  return `${a.getDate()} de ${MESES[a.getMonth()]} a ${b.getDate()} de ${MESES[b.getMonth()]} de ${a.getFullYear()}`;
}

export default function EventoVivo() {
  useEffect(() => {
    let detener: (() => void) | undefined;
    apiPublica
      .evento()
      .then((evento) => {
        const fechas = fechasLargas(evento.fecha_inicio, evento.fecha_fin);
        document.querySelectorAll('[data-w4="fechas"]').forEach((el) => {
          el.textContent = fechas;
        });
        // La cuenta regresiva toma la fecha publicada por el Admin (09:00 de Bolivia).
        const objetivo = new Date(`${evento.fecha_inicio}T09:00:00-04:00`).getTime();
        detener = startCountdown(
          { days: 'cd-days', hours: 'cd-hours', mins: 'cd-mins', secs: 'cd-secs' },
          () => {
            const status = document.getElementById('cd-status');
            if (status) status.textContent = '¡La expo ya comenzó!';
          },
          objetivo,
        );
      })
      .catch(() => {
        // Sin API quedan los textos y la fecha oficial publicados en la página.
      });
    return () => detener?.();
  }, []);
  return null;
}
