// Tipado mínimo de import.meta.env (Astro/Vite) sin dependencias adicionales.
interface ImportMetaEnv {
  readonly PUBLIC_API_URL?: string;
}
interface ImportMeta {
  readonly env: ImportMetaEnv;
}

// Los estilos se importan por su efecto secundario (Vite los procesa).
declare module '*.css';
