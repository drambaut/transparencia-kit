"""Verifica la información adicional que el art. 13 exige a los sistemas de mayor exigencia.

Texto fuente: ``docs/fuentes/directiva-007-art13.md``. Los literales a) a f) son obligatorios;
el parágrafo 2 solo aplica si el sistema declara usar mecanismos de acción afirmativa.

Ejemplo::

    >>> incumplimientos = verificar_informacion_adicional(ficha)
    >>> incumplimientos
    ['[D007-ART13-C] Falta el análisis de impacto algorítmico ...']
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from transparencia_kit.ficha import Ficha, InformacionAdicional

_RAIZ = "informacion_adicional"


@dataclass(frozen=True)
class Exigencia:
    """Un elemento de información adicional del art. 13 y cómo se comprueba."""

    id: str
    titulo: str
    faltantes: Callable[[InformacionAdicional], list[str]]


@dataclass(frozen=True)
class EstadoExigencia:
    """Estado de una exigencia en una ficha: qué campos faltan para cumplirla."""

    exigencia: Exigencia
    faltantes: tuple[str, ...]

    @property
    def cumplida(self) -> bool:
        return not self.faltantes

    @property
    def mensaje(self) -> str:
        campos = ", ".join(f"«{c}»" for c in self.faltantes)
        return (
            f"[{self.exigencia.id}] Falta información sobre {self.exigencia.titulo}. "
            f"Complete: {campos}."
        )


def _campos(info: InformacionAdicional, *nombres: str) -> list[str]:
    return [f"{_RAIZ}.{n}" for n in nombres if not getattr(info, n)]


def _faltantes_objeciones(info: InformacionAdicional) -> list[str]:
    procedimiento = info.procedimiento_objeciones
    return [
        f"{_RAIZ}.procedimiento_objeciones.{n}"
        for n in ("plazos", "canales", "autoridades", "resultados")
        if procedimiento is None or not getattr(procedimiento, n)
    ]


def _faltantes_entrenamiento(info: InformacionAdicional) -> list[str]:
    base = f"{_RAIZ}.entrenamiento"
    entrenamiento = info.entrenamiento
    if entrenamiento is None or entrenamiento.usa_modelos_entrenados is None:
        return [f"{base}.usa_modelos_entrenados"]
    if not entrenamiento.usa_modelos_entrenados:
        return []
    return [
        f"{base}.{n}" for n in ("tipos_de_datos", "origen", "medidas_sesgos")
        if not getattr(entrenamiento, n)
    ]  # fmt: skip


def _faltantes_acciones_afirmativas(info: InformacionAdicional) -> list[str]:
    return _campos(info, "justificacion_acciones_afirmativas")


EXIGENCIAS = (
    Exigencia(
        "D007-ART13-A",
        "los criterios de decisión (variables, parámetros o factores que considera el sistema)",
        lambda info: _campos(info, "criterios_decision"),
    ),
    Exigencia(
        "D007-ART13-B",
        "la explicación del uso del sistema (por qué es necesario o útil automatizar la función)",
        lambda info: _campos(info, "explicacion_uso"),
    ),
    Exigencia(
        "D007-ART13-C",
        "el análisis de impacto algorítmico (resumen o principales hallazgos: sesgos, riesgos, "
        "afectaciones diferenciadas)",
        lambda info: _campos(info, "resumen_analisis_impacto"),
    ),
    Exigencia(
        "D007-ART13-D",
        "las medidas de mitigación de riesgos (incluida la revisión humana)",
        lambda info: _campos(info, "medidas_mitigacion"),
    ),
    Exigencia(
        "D007-ART13-E",
        "el procedimiento para objeciones (plazos, canales, autoridades y posibles resultados)",
        _faltantes_objeciones,
    ),
    Exigencia(
        "D007-ART13-F",
        "la información sobre el entrenamiento del sistema (tipo y origen de los datos y medidas "
        "contra sesgos)",
        _faltantes_entrenamiento,
    ),
)

EXIGENCIA_ACCIONES_AFIRMATIVAS = Exigencia(
    "D007-ART13-P2",
    "la justificación de los mecanismos de acción afirmativa (parágrafo 2)",
    _faltantes_acciones_afirmativas,
)


def estado_exigencias(
    ficha: Ficha, resumen_impacto: str | None = None
) -> list[EstadoExigencia]:
    """Estado de cada exigencia del art. 13 para esta ficha (cumplidas e incumplidas).

    ``resumen_impacto`` es el texto de la sección «Resumen publicable» de
    ``impact-assessment.md``. Si se indica, tiene prioridad sobre el campo
    ``resumen_analisis_impacto`` de la ficha (así el resumen se escribe una sola vez).

    Incluye la justificación de acciones afirmativas (parágrafo 2) solo si la ficha declara
    ``usa_acciones_afirmativas: true``.
    """
    info = ficha.informacion_adicional or InformacionAdicional()
    if resumen_impacto:
        info = info.model_copy(update={"resumen_analisis_impacto": resumen_impacto})
    exigencias = list(EXIGENCIAS)
    if info.usa_acciones_afirmativas:
        exigencias.append(EXIGENCIA_ACCIONES_AFIRMATIVAS)
    return [EstadoExigencia(e, tuple(e.faltantes(info))) for e in exigencias]


def verificar_informacion_adicional(
    ficha: Ficha, resumen_impacto: str | None = None
) -> list[str]:
    """Lista, en español, lo que falta a una ficha de mayor exigencia (vacía si está completa).

    Si el sistema no está clasificado o no es de mayor exigencia, no se exige nada adicional.
    Ver :func:`estado_exigencias` para ``resumen_impacto``.
    """
    if ficha.clasificacion is None or not ficha.clasificacion.es_mayor_exigencia:
        return []
    return [e.mensaje for e in estado_exigencias(ficha, resumen_impacto) if not e.cumplida]
