"""Variables y bloques permitidos en las plantillas (docs/09 «Plantillas»).

Cualquier variable fuera de la lista, cualquier filtro que no sea `capitalizar`,
`default` o `replace`, y cualquier sintaxis distinta de `{{variable}}` y de los bucles
`{% for x in stands|paquetes %}` se rechaza. Los bloques `clausula` pueden estar
bloqueados y entonces no se editan.
"""

import re

from app.core.errors import APIError

#: Campos permitidos por grupo, transcritos de la tabla de docs/09.
CAMPOS_PERMITIDOS: dict[str, set[str]] = {
    "empresa": {"razon_social", "nit", "rubro", "ciudad", "pais"},
    "contacto": {"nombre", "cargo", "saludo", "correo", "whatsapp"},
    "stand": {
        "codigo",
        "zona",
        "tipo",
        "area_m2",
        "precio_base",
        "precio_m2",
        "precio_m2_fmt",
        "beneficios_estandar",
    },
    "paquete": {"nombre", "precio", "beneficios"},
    "total": {"precio_stand", "precio_paquete", "precio_aplicado", "descuento", "final"},
    "moneda": set(),  # sin campo: se escribe {{moneda}}
    "ejecutivo": {"nombre", "cargo", "whatsapp", "correo"},
    "evento": {"nombre", "fecha", "fecha_larga", "anio", "lugar"},
    "documento": {
        "codigo",
        "fecha_emision",
        "fecha_emision_larga",
        "validez_hasta",
        "titulo",
        "asunto",
    },
    "remitente": {
        "razon_social",
        "nit",
        "datos_legales",
        "correo",
        "direccion",
        "contacto",
        "area",
        "ciudad",
        "whatsapp",
        "whatsapp_url",
        "telefono_fijo",
        "telefono_fijo_tel",
        "mapa_url",
    },
    "marca": {"nombre", "subtitulo", "firma_pie"},
    "sitio": {"url"},
    "condiciones": {"vigencia", "pago"},
    "qr": {"qr_svg"},
}

#: Listas para documentos con varios elementos (docs/09): stands[] y paquetes[].
LISTAS_CAMPOS: dict[str, set[str]] = {
    "stands": {"codigo", "sector", "area_m2", "paquete", "precio"},
    "paquetes": {"clave", "nombre", "precio_fmt", "beneficios"},
}

FILTROS = {"capitalizar", "default", "replace"}

TIPOS_BLOQUE = {"texto", "texto_formato", "clausula"}

_VARIABLE = re.compile(r"\{\{(.*?)\}\}", re.S)
_ETIQUETA = re.compile(r"\{%(.*?)%\}", re.S)
_NOMBRE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")


def _error_variable(expresion: str) -> APIError:
    return APIError(
        "variable_no_permitida",
        f"La variable «{expresion.strip()}» no está en la lista de docs/09.",
        422,
        {"expresion": expresion.strip()},
    )


def validar_expresion(expresion: str, variables_bucle: set[str]) -> None:
    """Valida una expresión dentro de {{ }}: ruta de campos permitida y filtros permitidos."""
    partes = [p.strip() for p in expresion.split("|")]
    ruta = partes[0]
    for filtro in partes[1:]:
        nombre_filtro = filtro.split("(", 1)[0].strip()
        if nombre_filtro not in FILTROS:
            raise APIError(
                "filtro_no_permitido",
                f"El filtro «{nombre_filtro}» no está permitido. "
                "Use solo: capitalizar, default, replace.",
                422,
                {"filtro": nombre_filtro},
            )
    if not ruta:
        raise _error_variable(expresion)

    tokens = ruta.split(".")
    raiz = tokens[0]
    if raiz in LISTAS_CAMPOS and len(tokens) == 1:
        return  # {{stands}} solo tiene sentido en un bucle; se valida su uso aparte
    if raiz not in CAMPOS_PERMITIDOS:
        raise _error_variable(expresion)
    campos = CAMPOS_PERMITIDOS[raiz]
    if not campos:
        if len(tokens) != 1:
            raise _error_variable(expresion)
        return
    if len(tokens) != 2 or tokens[1] not in campos:
        raise _error_variable(expresion)


def _campos_bucle_declarados(etiqueta: str) -> tuple[str, str] | None:
    """Reconoce `for x in stands` / `for x in paquetes`. Devuelve (x, lista) o None."""
    coincidencia = re.fullmatch(
        r"for\s+([a-zA-Z_][a-zA-Z0-9_]*)\s+in\s+(stands|paquetes)\s*", etiqueta.strip()
    )
    if coincidencia:
        return coincidencia.group(1), coincidencia.group(2)
    return None


def validar_contenido(contenido: str) -> None:
    """Valida un bloque de texto: solo {{variables}} permitidas y bucles de listas."""
    # Bucles declarados en este bloque: {% for s in stands %} ... {% endfor %}
    variables_bucle: dict[str, set[str]] = {}
    pila = 0
    for etiqueta in _ETIQUETA.findall(contenido):
        texto = etiqueta.strip()
        declarado = _campos_bucle_declarados(texto)
        if declarado:
            variable, lista = declarado
            if variable in CAMPOS_PERMITIDOS or variable in LISTAS_CAMPOS:
                raise _error_variable(variable)
            variables_bucle[variable] = LISTAS_CAMPOS[lista]
            pila += 1
        elif texto == "endfor":
            if pila == 0:
                raise APIError("sintaxis_plantilla_invalida", "{% endfor %} sin su {% for %}.", 422)
            pila -= 1
        else:
            raise APIError(
                "sintaxis_plantilla_invalida",
                f"Sintaxis de plantilla no permitida: {{% {texto} %}}.",
                422,
            )
    if pila != 0:
        raise APIError("sintaxis_plantilla_invalida", "Falta {% endfor %}.", 422)

    for expresion in _VARIABLE.findall(contenido):
        # Permite variable.campo de las listas declaradas en los bucles de este bloque.
        tokens = expresion.split("|")[0].strip().split(".")
        if tokens and tokens[0] in variables_bucle:
            if len(tokens) == 2 and tokens[1] in variables_bucle[tokens[0]]:
                continue
            raise _error_variable(expresion)
        validar_expresion(expresion, set(variables_bucle))


def validar_bloques(bloques: list[dict]) -> None:
    """Valida la lista de bloques de una versión de plantilla (docs/09)."""
    if not isinstance(bloques, list) or not bloques:
        raise APIError("bloques_invalidos", "La plantilla necesita al menos un bloque.", 422)
    for posicion, bloque in enumerate(bloques):
        tipo = bloque.get("tipo")
        if tipo not in TIPOS_BLOQUE:
            raise APIError(
                "tipo_bloque_invalido",
                f"Bloque {posicion + 1}: tipo «{tipo}» no permitido. "
                "Use texto, texto_formato o clausula.",
                422,
            )
        contenido = bloque.get("contenido")
        if not isinstance(contenido, str) or not contenido.strip():
            raise APIError(
                "bloque_vacio", f"Bloque {posicion + 1}: el contenido es obligatorio.", 422
            )
        validar_contenido(contenido)
        if tipo == "clausula" and not isinstance(bloque.get("bloqueado", False), bool):
            raise APIError(
                "bloques_invalidos",
                f"Bloque {posicion + 1}: «bloqueado» debe ser verdadero o falso.",
                422,
            )


def aplicar_edicion(bloques_actuales: list[dict], bloques_nuevos: list[dict]) -> list[dict]:
    """Los bloques marcados como bloqueados no se editan (docs/09)."""
    validar_bloques(bloques_nuevos)
    bloqueados = {i: b for i, b in enumerate(bloques_actuales) if b.get("bloqueado") is True}
    for indice, original in bloqueados.items():
        if indice >= len(bloques_nuevos) or bloques_nuevos[indice] != original:
            raise APIError(
                "clausula_bloqueada",
                f"El bloque {indice + 1} es una cláusula bloqueada y no se puede editar.",
                422,
                {"bloque": indice + 1},
            )
    return bloques_nuevos
