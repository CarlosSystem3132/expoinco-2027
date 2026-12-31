// Tipado mínimo de import.meta.env (Astro/Vite) sin dependencias adicionales.
interface ImportMetaEnv {
  readonly PUBLIC_API_URL?: string;
}
interface ImportMeta {
  readonly env: ImportMetaEnv;
}
