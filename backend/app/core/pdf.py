"""Generación de PDF de una sola hoja (docs/09 «Plantillas», RF-21).

Implementa la referencia de `design/render_test.py`: entorno Jinja2 de sandbox, filtros
permitidos, `url_fetcher` que solo lee archivos dentro del layout y verificación de que el
documento cabe en UNA hoja; si no cabe se rechaza con `document_overflow`, nunca se recorta.
"""

from pathlib import Path

import weasyprint.urls
from jinja2 import FileSystemLoader, StrictUndefined, TemplateSyntaxError, UndefinedError
from jinja2.sandbox import SandboxedEnvironment

from app.core.errors import APIError

LAYOUT = Path(__file__).resolve().parents[3] / "templates" / "layouts" / "expoinco"

#: Filtros admitidos por docs/09. Ningún otro.
FILTROS_PERMITIDOS = {"capitalizar", "default", "replace"}


def capitalizar(texto: str) -> str:
    return texto[:1].upper() + texto[1:] if texto else texto


class _SoloArchivosDelLayout(weasyprint.urls.URLFetcher):
    """WeasyPrint solo puede leer archivos DENTRO del directorio del layout (sin red)."""

    def __init__(self, base: Path):
        super().__init__()
        self._base = base.resolve().as_uri()

    def fetch(self, url: str, headers=None):
        base = self._base
        permitido = url == base or url.startswith(base + "/")
        if url.startswith("data:"):
            return super().fetch(url, headers)
        if not permitido or ".." in url:
            raise APIError(
                "recurso_bloqueado",
                "La plantilla intentó leer un recurso fuera del layout permitido.",
                422,
                {"url": url[:120]},
            )
        return super().fetch(url, headers)


class DocumentoNoCabe(APIError):
    def __init__(self, detalle: str):
        super().__init__(
            "document_overflow",
            "El contenido no cabe en una sola hoja: el documento se rechaza, no se recorta.",
            422,
            {"detalle": detalle},
        )


def entorno_plantillas() -> SandboxedEnvironment:
    entorno = SandboxedEnvironment(
        loader=FileSystemLoader(str(LAYOUT)), undefined=StrictUndefined, autoescape=True
    )
    entorno.filters["capitalizar"] = capitalizar
    return entorno


def renderizar_html(plantilla: str, contexto: dict) -> str:
    entorno = entorno_plantillas()
    try:
        return entorno.get_template(plantilla).render(**contexto)
    except TemplateSyntaxError as error:
        raise APIError(
            "sintaxis_plantilla_invalida",
            f"La plantilla tiene sintaxis inválida: {error.message} (línea {error.lineno}).",
            422,
        ) from error
    except UndefinedError as error:
        raise APIError(
            "variable_no_definida",
            f"Falta una variable necesaria para el documento: {error.message}.",
            422,
        ) from error


def medir_margen_libre_px(documento) -> float:
    """Píxeles CSS entre la última línea del cuerpo y el pie. Negativo = el texto llega al pie."""
    from weasyprint.formatting_structure import boxes

    cajas = list(documento.pages[0]._page_box.descendants())
    pie = next(b for b in cajas if getattr(b, "element_tag", "") == "footer")
    cuerpo = next(b for b in cajas if getattr(b, "element_tag", "") == "main")
    fin = max(b.position_y + b.height for b in cuerpo.descendants() if isinstance(b, boxes.TextBox))
    return pie.position_y - fin


def html_a_pdf_una_hoja(html: str) -> bytes:
    """Convierte a PDF y garantiza UNA hoja. Si no cabe, `document_overflow` (docs/09)."""
    import weasyprint

    documento = weasyprint.HTML(
        string=html,
        base_url=LAYOUT.resolve().as_uri() + "/",
        url_fetcher=_SoloArchivosDelLayout(LAYOUT),
    ).render()
    if len(documento.pages) != 1:
        raise DocumentoNoCabe(f"el resultado tiene {len(documento.pages)} páginas")
    libre = medir_margen_libre_px(documento)
    if libre < 0:
        raise DocumentoNoCabe(f"el texto excede la hoja en {-libre:.0f} px")
    return documento.write_pdf()
