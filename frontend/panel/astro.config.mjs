import { defineConfig } from 'astro/config';
import react from '@astrojs/react';

// Panel Admin de EXPOINCO (docs/03 §1): app Astro con islas interactivas en panel.dominio.
// La URL de la API se toma de PUBLIC_API_URL en tiempo de compilación (T16).
export default defineConfig({
  site: 'https://panel.expoinmobiliariayconstruccion.com',
  integrations: [react()],
});
