"""Validación completa de un proyecto: ficha (art. 9), información adicional (art. 13) y análisis
de impacto (art. 14). La usan ``tk validate`` y ``tk publish``.

Ejemplo::

    >>> resultado = validar_proyecto("examples/beneficios")
    >>> resultado.ok
    True
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from transparencia_kit.archivo import NOMBRE_ARCHIVO, cargar_ficha
from transparencia_kit.changelog import (
    Cambio,
    cargar_historial,
    ficha_desactualizada,
    ruta_historial,
)
from transparencia_kit.exigencias import verificar_informacion_adicional
from transparencia_kit.ficha import ESTADOS_FINALES, Ficha
from transparencia_kit.impacto import NOMBRE_ANALISIS, leer_resumen, verificar_analisis


@dataclass(frozen=True)
class ResultadoValidacion:
    """Qué se validó y qué quedó pendiente."""

    ruta: Path
    ficha: Ficha
    resumen_impacto: str | None
    faltantes_art13: list[str] = field(default_factory=list)
    problemas_impacto: list[str] = field(default_factory=list)
    tiene_analisis: bool = False
    cambios: list[Cambio] = field(default_factory=list)
    aviso_desactualizada: str | None = None

    @property
    def ok(self) -> bool:
        return not self.faltantes_art13 and not self.problemas_impacto

    @property
    def esta_clasificada(self) -> bool:
        return self.ficha.clasificacion is not None

    @property
    def es_mayor_exigencia(self) -> bool:
        return self.ficha.clasificacion is not None and self.ficha.clasificacion.es_mayor_exigencia


    @property
    def requisitos_verificados(self) -> list[tuple[str, str]]:
        """Qué requisitos se comprobaron en esta ficha, como pares (ID, qué se comprobó).

        Solo tiene sentido cuando la validación pasó (``ok``): lista lo que quedó verificado,
        para que la persona sepa exactamente qué revisó ``tk validate`` y qué no.
        """
        ficha = self.ficha
        items = [
            (
                "D007-ART9",
                "ficha algorítmica completa: nombre, objetivo, función, estado, datos que usa, "
                "desarrollador y contactos",
            )
        ]
        if ficha.estado in ESTADOS_FINALES:
            items.append(
                ("D007-ART10", "motivo y fecha de la suspensión o descontinuación del sistema")
            )
        if ficha.usa_codigo_reutilizado:
            n = len(ficha.codigo_reutilizado or [])
            origenes = "1 sistema de origen" if n == 1 else f"{n} sistemas de origen"
            items.append(("D007-ART11", f"código reutilizado: se informaron {origenes}"))
        else:
            items.append(("D007-ART11", "declaración sobre código reutilizado: no lo reutiliza"))
        items.append(
            (
                "D007-ART12",
                "canal de objeciones: contacto, área responsable y plazos para presentar la "
                "objeción y para recibir respuesta",
            )
        )
        if self.es_mayor_exigencia:
            items.append(
                (
                    "D007-ART13",
                    "información adicional de mayor exigencia: criterios de decisión, explicación "
                    "del uso, resumen del análisis de impacto, medidas de mitigación, resultados "
                    "de las objeciones y entrenamiento del sistema",
                )
            )
        if self.tiene_analisis:
            items.append(
                ("D007-ART14", "análisis de impacto (impact-assessment.md) con todas sus secciones")
            )
        if self.cambios:
            n = len(self.cambios)
            registros = "1 cambio registrado" if n == 1 else f"{n} cambios registrados"
            items.append(("D007-ART22", f"historial de cambios (changelog.yaml): {registros}"))
        return items

    @property
    def descripcion_clasificacion(self) -> str | None:
        """Cómo quedó clasificado el sistema (arts. 6 y 13); ``None`` si no se ha clasificado."""
        clasificacion = self.ficha.clasificacion
        if clasificacion is None:
            return None
        if not clasificacion.esta_cubierto:
            return "el sistema no está cubierto por la directiva (art. 6)."
        if not clasificacion.es_mayor_exigencia:
            return (
                "el sistema está cubierto y no es de mayor exigencia: no se exige la información "
                "adicional del art. 13."
            )
        return "el sistema es de mayor exigencia (art. 13): se exige información adicional."


def ruta_analisis(ruta_ficha: Path) -> Path:
    """``impact-assessment.md`` vive en la misma carpeta que la ficha."""
    return ruta_ficha.parent / NOMBRE_ANALISIS


def resolver_ruta(ruta: str | Path) -> Path:
    """Acepta el archivo de la ficha o la carpeta que lo contiene."""
    ruta = Path(ruta)
    return ruta / NOMBRE_ARCHIVO if ruta.is_dir() else ruta


def validar_proyecto(ruta: str | Path, hoy: date | None = None) -> ResultadoValidacion:
    """Valida la ficha y, si existen, su análisis de impacto y su historial de cambios.

    ``hoy`` (por defecto, la fecha actual) sirve para calcular si la ficha lleva más de 12
    meses sin actualizarse (``aviso_desactualizada``).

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
        tiene_analisis=analisis.is_file(),
        cambios=cargar_historial(ruta_historial(destino)),
        aviso_desactualizada=ficha_desactualizada(ficha, hoy),
    )
