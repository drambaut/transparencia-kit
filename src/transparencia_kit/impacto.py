"""Análisis de impacto algorítmico (arts. 13 literal c y 14 de la directiva).

`tk impact init` crea la plantilla ``impact-assessment.md`` junto a la ficha. El archivo tiene
secciones (títulos ``##``); :func:`verificar_analisis` detecta las que están vacías y
:func:`leer_resumen` extrae la sección «Resumen publicable», que es la única que se publica.

Ejemplo::

    >>> crear_plantilla("impact-assessment.md", "Asistente de trámites")
    >>> verificar_analisis("impact-assessment.md")
    ['[D007-ART14] La sección «Resumen publicable» de «impact-assessment.md» está vacía. ...']
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from jinja2 import Environment, PackageLoader, StrictUndefined

from transparencia_kit.archivo import ArchivoFichaError

NOMBRE_ANALISIS = "impact-assessment.md"
REQUISITO_ANALISIS = "D007-ART14"


@dataclass(frozen=True)
class Seccion:
    """Una sección obligatoria del análisis de impacto."""

    clave: str
    titulo: str


RESUMEN = Seccion("resumen", "Resumen publicable")
SECCIONES = (
    RESUMEN,
    Seccion("riesgos", "Riesgos"),
    Seccion("sesgos", "Sesgos"),
    Seccion("afectaciones", "Afectaciones diferenciadas"),
    Seccion("mitigacion", "Medidas de mitigación"),
    Seccion("revision_humana", "Revisión humana"),
)

_COMENTARIOS = re.compile(r"<!--.*?-->", re.DOTALL)
_TITULO_H2 = re.compile(r"^##(?!#)\s+(.*?)\s*#*\s*$")


def _normalizar(titulo: str) -> str:
    """Compara títulos sin importar mayúsculas ni tildes («Mitigacion» = «mitigación»)."""
    sin_tildes = unicodedata.normalize("NFKD", titulo)
    return "".join(c for c in sin_tildes if not unicodedata.combining(c)).casefold().strip()


_CLAVE_POR_TITULO = {_normalizar(s.titulo): s.clave for s in SECCIONES}


def crear_plantilla(ruta: str | Path, nombre_sistema: str) -> None:
    """Escribe la plantilla del análisis de impacto (UTF-8), creando las carpetas que falten."""
    ruta = Path(ruta)
    entorno = Environment(
        loader=PackageLoader("transparencia_kit", "plantillas"),
        autoescape=False,  # la plantilla es Markdown, no HTML
        undefined=StrictUndefined,
        keep_trailing_newline=True,
    )
    texto = entorno.get_template("impact-assessment.md.j2").render(nombre=nombre_sistema)
    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(texto, encoding="utf-8", newline="\n")
    except OSError as exc:
        raise ArchivoFichaError(f"No se pudo escribir «{ruta}».") from exc


def leer_secciones(texto: str) -> dict[str, str]:
    """Contenido de cada sección conocida, sin comentarios HTML ni espacios sobrantes.

    Las secciones que no existen no aparecen en el resultado. Los títulos que no son de la
    plantilla se ignoran.
    """
    secciones: dict[str, list[str]] = {}
    actual: str | None = None
    for linea in _COMENTARIOS.sub("", texto).splitlines():
        titulo = _TITULO_H2.match(linea)
        if titulo:
            actual = _CLAVE_POR_TITULO.get(_normalizar(titulo.group(1)))
            if actual:
                secciones.setdefault(actual, [])
        elif actual:
            secciones[actual].append(linea)
    return {clave: "\n".join(lineas).strip() for clave, lineas in secciones.items()}


def _leer(ruta: Path) -> str:
    try:
        return ruta.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise ArchivoFichaError(f"No se encontró el archivo «{ruta}».") from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise ArchivoFichaError(
            f"No se pudo leer «{ruta}». Verifique que sea un archivo de texto UTF-8 accesible."
        ) from exc


def verificar_analisis(ruta: str | Path) -> list[str]:
    """Lista, en español, las secciones que faltan o están vacías (vacía si todo está completo)."""
    ruta = Path(ruta)
    secciones = leer_secciones(_leer(ruta))
    problemas = []
    for seccion in SECCIONES:
        if seccion.clave not in secciones:
            problemas.append(
                f"[{REQUISITO_ANALISIS}] Falta la sección «{seccion.titulo}» "
                f"(título «## {seccion.titulo}») en «{ruta.name}»."
            )
        elif not secciones[seccion.clave]:
            problemas.append(
                f"[{REQUISITO_ANALISIS}] La sección «{seccion.titulo}» de «{ruta.name}» "
                "está vacía. Complétela (los comentarios no cuentan como contenido)."
            )
    return problemas


def leer_resumen(ruta: str | Path) -> str | None:
    """Texto de la sección «Resumen publicable», o ``None`` si el archivo no existe o está vacío."""
    ruta = Path(ruta)
    if not ruta.is_file():
        return None
    return leer_secciones(_leer(ruta)).get(RESUMEN.clave) or None
