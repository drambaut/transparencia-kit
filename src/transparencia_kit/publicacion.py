"""Generación de la página pública (``index.html``) y de los datos abiertos (``ficha.json``).

La página se escribe en lenguaje claro y es accesible: HTML semántico, sin JavaScript ni
recursos externos, con un solo archivo. El contenido de la ficha es texto libre, por lo que
Jinja escapa todo el HTML y los enlaces se construyen solo para correos y URL http(s).

Ejemplo::

    >>> ficha = cargar_ficha("examples/chatbot/algorithm-card.yaml")
    >>> publicar(ficha, "public")
    [PosixPath('public/index.html'), PosixPath('public/ficha.json'),
     PosixPath('public/ficha.schema.json')]
"""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import quote

from jinja2 import Environment, PackageLoader, StrictUndefined
from markupsafe import Markup, escape

from transparencia_kit.archivo import ArchivoFichaError
from transparencia_kit.clasificador import CATEGORIAS
from transparencia_kit.ficha import EstadoSistema, Ficha, InformacionAdicional

NOMBRE_PAGINA = "index.html"
NOMBRE_DATOS = "ficha.json"
NOMBRE_ESQUEMA = "ficha.schema.json"

_MESES = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)  # fmt: skip
_CORREO = re.compile(r"[^@\s<>\"']+@[^@\s<>\"']+\.[^@\s<>\"']+")
_URL = re.compile(r"https?://[^\s<>\"']+")


def fecha_larga(valor: date) -> str:
    """``2026-01-15`` → ``15 de enero de 2026`` (sin depender del idioma del sistema)."""
    return f"{valor.day} de {_MESES[valor.month - 1]} de {valor.year}"


def parrafos(texto: str) -> list[str]:
    """Divide un texto en párrafos (separados por líneas en blanco), uniendo los saltos simples."""
    bloques = re.split(r"\n\s*\n", texto.strip())
    return [" ".join(bloque.split()) for bloque in bloques if bloque.strip()]


def enlace(valor: str) -> Markup:
    """Convierte un contacto en enlace si es un correo o una URL http(s); si no, en texto.

    Cualquier otra cosa (por ejemplo ``javascript:...``) se muestra como texto, nunca como
    enlace, y todo se escapa.
    """
    texto = valor.strip()
    if _CORREO.fullmatch(texto):
        return Markup('<a href="mailto:{}">{}</a>').format(quote(texto, safe="@+.-_"), texto)
    if _URL.fullmatch(texto):
        return Markup('<a href="{}" rel="noopener">{}</a>').format(texto, texto)
    return escape(texto)


def descripcion_estado(ficha: Ficha) -> str:
    """Etapa del sistema, en lenguaje claro."""
    if ficha.estado is EstadoSistema.DESARROLLO:
        return (
            "En desarrollo: todavía no está en uso. Se estima que pasará a implementación el "
            f"{fecha_larga(ficha.fecha_estimada_implementacion)}."
        )
    if ficha.estado is EstadoSistema.IMPLEMENTACION:
        return "En uso (fase de implementación)."
    accion = "Suspendido" if ficha.estado is EstadoSistema.SUSPENSION else "Descontinuado"
    return (
        f"{accion} el {fecha_larga(ficha.fecha_decision_estado)}. "
        f"Motivo: {ficha.motivo_estado}"
    )


def _entorno() -> Environment:
    entorno = Environment(
        loader=PackageLoader("transparencia_kit", "plantillas"),
        autoescape=True,
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )
    entorno.filters.update(fecha_larga=fecha_larga, parrafos=parrafos, enlace=enlace)
    return entorno


def ficha_publica(ficha: Ficha, resumen_impacto: str | None = None) -> Ficha:
    """La ficha tal como se publica: si es de mayor exigencia, con el resumen del análisis de
    impacto de ``impact-assessment.md`` (que tiene prioridad sobre el campo de la ficha)."""
    clasificacion = ficha.clasificacion
    if not resumen_impacto or clasificacion is None or not clasificacion.es_mayor_exigencia:
        return ficha
    info = ficha.informacion_adicional or InformacionAdicional()
    info = info.model_copy(update={"resumen_analisis_impacto": resumen_impacto})
    return ficha.model_copy(update={"informacion_adicional": info})


def generar_html(ficha: Ficha, resumen_impacto: str | None = None) -> str:
    """Página pública en HTML. Es determinista: la misma ficha produce siempre el mismo HTML."""
    publica = ficha_publica(ficha, resumen_impacto)
    clasificacion = publica.clasificacion
    claves = {c.value for c in clasificacion.categorias_mayor_exigencia} if clasificacion else set()
    return (
        _entorno()
        .get_template("index.html.j2")
        .render(
            ficha=publica,
            estado=descripcion_estado(publica),
            mayor_exigencia=bool(claves),
            categorias=[c for c in CATEGORIAS if c.clave.value in claves],
            info=publica.informacion_adicional or InformacionAdicional(),
            archivo_datos=NOMBRE_DATOS,
        )
    )


def generar_json(ficha: Ficha, resumen_impacto: str | None = None) -> str:
    """Datos abiertos: la ficha como JSON, que cumple el esquema de :func:`generar_esquema`."""
    datos = ficha_publica(ficha, resumen_impacto).model_dump(mode="json", exclude_none=True)
    return json.dumps(datos, ensure_ascii=False, indent=2) + "\n"


def generar_esquema() -> str:
    """Esquema JSON (JSON Schema) de ``ficha.json``, para quien consuma los datos abiertos."""
    return json.dumps(Ficha.model_json_schema(), ensure_ascii=False, indent=2) + "\n"


def publicar(
    ficha: Ficha, salida: str | Path, resumen_impacto: str | None = None
) -> list[Path]:
    """Escribe ``index.html``, ``ficha.json`` y ``ficha.schema.json`` en la carpeta de salida.

    Devuelve las rutas escritas. Lanza :class:`ArchivoFichaError` si no se puede escribir.
    """
    salida = Path(salida)
    archivos = {
        NOMBRE_PAGINA: generar_html(ficha, resumen_impacto),
        NOMBRE_DATOS: generar_json(ficha, resumen_impacto),
        NOMBRE_ESQUEMA: generar_esquema(),
    }
    escritos = []
    try:
        salida.mkdir(parents=True, exist_ok=True)
        for nombre, contenido in archivos.items():
            destino = salida / nombre
            destino.write_text(contenido, encoding="utf-8", newline="\n")
            escritos.append(destino)
    except OSError as exc:
        raise ArchivoFichaError(f"No se pudo escribir en «{salida}».") from exc
    return escritos
