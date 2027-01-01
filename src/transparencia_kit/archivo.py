"""Lectura y escritura de la ficha algorítmica en `algorithm-card.yaml`.

Ejemplo::

    >>> ficha = cargar_ficha("examples/chatbot/algorithm-card.yaml")
    >>> guardar_ficha(ficha, "salida/algorithm-card.yaml")
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from transparencia_kit.ficha import Ficha

NOMBRE_ARCHIVO = "algorithm-card.yaml"


class ArchivoFichaError(ValueError):
    """No se pudo leer o escribir el archivo de la ficha (no existe, YAML mal formado, etc.)."""


def leer_datos(ruta: str | Path) -> Any:
    """Lee el YAML de la ficha sin validarlo (lo usa la migración de fichas antiguas).

    Lanza :class:`ArchivoFichaError` si el archivo no se puede leer o no es YAML válido.
    """
    ruta = Path(ruta)
    try:
        texto = ruta.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise ArchivoFichaError(f"No se encontró el archivo «{ruta}».") from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise ArchivoFichaError(
            f"No se pudo leer «{ruta}». Verifique que sea un archivo de texto UTF-8 accesible."
        ) from exc

    try:
        datos = yaml.safe_load(texto)
    except yaml.YAMLError as exc:
        marca = getattr(exc, "problem_mark", None)
        donde = f" (línea {marca.line + 1}, columna {marca.column + 1})" if marca else ""
        raise ArchivoFichaError(f"«{ruta}» no es un YAML válido{donde}.") from exc
    return datos


def cargar_ficha(ruta: str | Path) -> Ficha:
    """Lee y valida una ficha desde un archivo YAML.

    Lanza :class:`ArchivoFichaError` si el archivo no se puede leer o no es YAML válido, y
    :class:`~transparencia_kit.ficha.FichaInvalidaError` si el contenido no cumple los
    requisitos de la ficha (D007-ART9, D007-ART11, D007-ART12...).
    """
    return Ficha.desde_diccionario(leer_datos(ruta))


def guardar_ficha(ficha: Ficha, ruta: str | Path) -> None:
    """Escribe la ficha como YAML (UTF-8), creando las carpetas que falten.

    Los campos vacíos (``None``) no se escriben, para que el archivo solo contenga lo que la
    persona ha completado.
    """
    ruta = Path(ruta)
    datos = ficha.model_dump(mode="json", exclude_none=True)
    for campo in ("fecha_actualizacion", "fecha_estimada_implementacion", "fecha_decision_estado"):
        if campo in datos:
            datos[campo] = getattr(ficha, campo)  # fecha YAML sin comillas
    texto = yaml.safe_dump(datos, sort_keys=False, allow_unicode=True, default_flow_style=False)
    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(texto, encoding="utf-8", newline="\n")
    except OSError as exc:
        raise ArchivoFichaError(f"No se pudo escribir «{ruta}».") from exc
