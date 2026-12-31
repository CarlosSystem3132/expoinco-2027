# EXPOINCO · Plataforma Comercial EMC

**Expo Inmobiliaria y Construcción EMC El Alto 2027** · 21, 22 y 23 de abril de 2027 · Organiza EMC Producciones.
Venta de stands a urbanizaciones, inmobiliarias, constructoras, bancos, proveedores, fabricantes, distribuidores de maquinaria pesada, importadoras y emprendedores de Bolivia, Perú, Brasil y Argentina.

Marca: **EXPOINCO** (nombre largo en documentos) · dorado `#F5B301` · oscuro `#3A3A3A`.

| Documento | Contenido |
|---|---|
| AGENTS.md | Cómo debe trabajar la IA desarrolladora |
| docs/01-objetivos-alcance.md | Problema, objetivos y alcance |
| docs/02-requerimientos.md | Requerimientos funcionales y no funcionales |
| docs/03-pantallas.md | Panel, web y app: pantallas, campos y acciones |
| docs/04-modelo-datos.md | Entidades, campos y restricciones |
| docs/05-flujos-por-rol.md | Recorridos paso a paso |
| docs/06-arquitectura.md | Tecnología, API, seguridad y despliegue |
| docs/07-reglas-negocio.md | Estados, precios, pagos, cartera |
| docs/08-agente-ia.md | Agentes de IA (ejecutivo y Admin), ChatBot y enrutador |
| docs/09-documentos-correos.md | Plantillas, PDF, correos y recordatorios |
| docs/10-fases.md | Orden de desarrollo y criterios de aceptación |
| docs/11-decisiones.md | Decisiones aprobadas, detalles a revisar e insumos |
| docs/12-funcionalidades-por-rol.md | Qué puede hacer cada persona, sin términos técnicos |
| docs/13-arquitectura-requerida.md | Estructura del repositorio, componentes y dominios |
| docs/14-acta-decisiones.md | Cierre de decisiones, hallazgos y su estado |
| docs/15-registro-procesos.md | Bitácora de lo que hace la IA desarrolladora |
| docs/16-guia-arranque.md | Cómo arrancar el backend y las interfaces (sitio y panel) |
| docs/17-guia-usuario.md | Guía de uso sin términos técnicos para el administrador y la empresa cliente |
| docs/18-guia-configuraciones.md | Guía de configuraciones paso a paso: buzón en Hostinger, relay de correo, claves de IA y demás ajustes |

Precedencia ante contradicción: 07 → 05 → 02 → resto, con docs/11 §5 a §11 prevalentes sobre las anteriores. Ante contradicción entre el código y los documentos, mandan los documentos. Estos documentos reemplazan a `Requerimientos.md` y a los borradores anteriores.

## Sitio público y panel de administración

Ambos viven en una **única app Astro** en `frontend/` (un solo `npm install`, un solo puerto y recursos compartidos):

```bash
cd frontend
npm install
npm run dev      # http://localhost:4321 (sitio en /, panel en /panel)
npm run build    # estáticos en frontend/dist/
```

La URL de la API se toma de `PUBLIC_API_URL` (por defecto `http://localhost:8000`; en producción, `https://api.dominio`). El acceso a `/panel` es solo para el Admin (rol `ejecutivo` recibe 403, T6).

Pantallas del panel implementadas (`frontend/src/pages/panel/`): acceso, plano e inventario, paquetes, ejecutivos, cuentas y QR, configuración (W1); empresas, reservas y ventas, pagos y conciliación, plantillas y envíos (W2); inicio con indicadores, chat y FAQ, reportes con respaldos, auditoría, promociones y comunicados, y agentes IA con bandeja, ajustes, proveedores y gobierno (W3).

Sitio público (`frontend/src/pages/index.astro`, W4): conectado a `/v1/public` — plano en vivo con reserva por stand y por paquete, retención de 10 minutos, constancia con enlace temporal, botón de WhatsApp con asignación equitativa, chat de FAQ, banner de promociones y contenidos del evento leídos de la API.

