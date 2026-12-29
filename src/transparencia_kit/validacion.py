"""Validación completa de un proyecto: ficha (art. 9), información adicional (art. 13) y análisis
de impacto (art. 14). La usan ``tk validate`` y ``tk publish``.

Ejemplo::

    >>> resultado = validar_proyecto("examples/beneficios")
    >>> resultado.ok
    True
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from transparencia_kit.archivo import NOMBRE_ARCHIVO, cargar_ficha
from transparencia_kit.exigencias import verificar_informacion_adicional
from transparencia_kit.ficha import Ficha
from transparencia_kit.impacto import NOMBRE_ANALISIS, leer_resumen, verificar_analisis


@dataclass(frozen=True)
class ResultadoValidacion:
    """Qué se validó y qué quedó pendiente."""

    ruta: Path
    ficha: Ficha
    resumen_impacto: str | None
    faltantes_art13: list[str] = field(default_factory=list)
    problemas_impacto: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.faltantes_art13 and not self.problemas_impacto

    @property
    def esta_clasificada(self) -> bool:
        return self.ficha.clasificacion is not None

    @property
    def es_mayor_exigencia(self) -> bool:
        return self.ficha.clasificacion is not None and self.ficha.clasificacion.es_mayor_exigencia


def ruta_analisis(ruta_ficha: Path) -> Path:
    """``impact-assessment.md`` vive en la misma carpeta que la ficha."""
    return ruta_ficha.parent / NOMBRE_ANALISIS


def resolver_ruta(ruta: str | Path) -> Path:
    """Acepta el archivo de la ficha o la carpeta que lo contiene."""
    ruta = Path(ruta)
    return ruta / NOMBRE_ARCHIVO if ruta.is_dir() else ruta


def validar_proyecto(ruta: str | Path) -> ResultadoValidacion:
    """Valida la ficha y, si existe, su análisis de impacto.

    Lanza :class:`~transparencia_kit.archivo.ArchivoFichaError` o
    :class:`~transparencia_kit.ficha.FichaInvalidaError` si la ficha no se puede leer o no
    cumple el art. 9. Los pendientes del art. 13 y del análisis de impacto se devuelven en el
    resultado, no como excepción.
    """
    destino = resolver_ruta(ruta)
    ficha = cargar_ficha(destino)
    analisis = ruta_analisis(destino)
    resumen = leer_resumen(analisis)
    problemas = verificar_analisis(analisis) if analisis.is_file() else []
    return ResultadoValidacion(
        ruta=destino,
        ficha=ficha,
        resumen_impacto=resumen,
        faltantes_art13=verificar_informacion_adicional(ficha, resumen),
        problemas_impacto=problemas,
    )
