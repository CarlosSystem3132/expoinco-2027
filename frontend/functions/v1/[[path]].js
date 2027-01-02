/**
 * Proxy same-origin `/v1/*` → API de EXPOINCO (combo gratuito `expoinco.pages.dev`,
 * docs/20-despliegue-gratuito.md).
 *
 * El sitio y el panel se publican en Cloudflare Pages y la API FastAPI en Render. El
 * panel usa una cookie httpOnly de renovación (SameSite=lax) que exige que web y API
 * compartan sitio (docs/06): esta función hace que `/v1/*` se sirva desde el MISMO
 * dominio `*.pages.dev`, reenviando la petición al servidor definido en la variable
 * `API_ORIGIN` del proyecto de Pages. Sin CORS y sin cookies de terceros.
 *
 * Plan gratuito de Cloudflare: 100.000 peticiones al día, de sobra para la operación
 * de la expo. La configuración se hace una sola vez en el panel de Pages:
 * Settings → Environment variables → API_ORIGIN = https://expoinco-api.onrender.com
 */
export async function onRequest(context) {
  const { request, env } = context;
  const origen = (env.API_ORIGIN || '').replace(/\/+$/, '');
  if (!origen) {
    return new Response(
      JSON.stringify({
        codigo: 'sin_configuracion',
        mensaje: 'Falta la variable API_ORIGIN en el proyecto de Cloudflare Pages.',
      }),
      { status: 503, headers: { 'Content-Type': 'application/json' } },
    );
  }

  const url = new URL(request.url);
  const destino = origen + url.pathname + url.search;

  const cabeceras = new Headers(request.headers);
  cabeceras.delete('host');

  const init = {
    method: request.method,
    headers: cabeceras,
    redirect: 'manual',
  };
  if (!['GET', 'HEAD'].includes(request.method)) {
    init.body = request.body;
  }

  try {
    const respuesta = await fetch(destino, init);
    // El cuerpo, el estado y las cabeceras (incluida Set-Cookie de la sesión) pasan
    // tal cual: el navegador ve todo bajo el mismo dominio pages.dev.
    return new Response(respuesta.body, respuesta);
  } catch (error) {
    return new Response(
      JSON.stringify({
        codigo: 'api_no_disponible',
        mensaje:
          'La API no respondió. Si el servicio gratuito está despertando, reintente en unos segundos.',
      }),
      { status: 502, headers: { 'Content-Type': 'application/json' } },
    );
  }
}
