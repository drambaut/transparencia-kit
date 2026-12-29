"""Clasificador: ¿el sistema está cubierto (art. 6) y es de mayor exigencia (art. 13)?

* Art. 6: la directiva aplica a los sistemas que cumplan **al menos uno** de tres criterios.
  Texto fuente: ``docs/fuentes/directiva-007-art6.md``.
* Art. 13: un sistema es de mayor exigencia si se usa para **al menos una** de siete finalidades.
  Texto fuente: ``docs/fuentes/directiva-007-art13.md``.

Ejemplo::

    >>> resultado = evaluar_alcance(usa_ia=True, es_sda=False, rastrea_individuos=False)
    >>> resultado.cubierto
    True
    >>> [c.id for c in resultado.criterios]
    ['D007-ART6-C1']
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class ClaveAlcance(StrEnum):
    """Identificador estable de cada criterio del art. 6 (es lo que se guarda en la ficha)."""

    USA_IA = "usa_ia"
    ES_SDA = "es_sda"
    RASTREA_INDIVIDUOS = "rastrea_individuos"


class ClaveCategoria(StrEnum):
    """Identificador estable de cada categoría del art. 13 (es lo que se guarda en la ficha)."""

    BENEFICIOS = "beneficios"
    RIESGOS = "riesgos"
    PERFILAMIENTO = "perfilamiento"
    EMOCIONES = "emociones"
    POBLACIONES_VULNERABLES = "poblaciones_vulnerables"
    DIAGNOSTICO_SALUD = "diagnostico_salud"
    SALUD_MENTAL = "salud_mental"


# ---------------------------------------------------------------------------- art. 6


@dataclass(frozen=True)
class Criterio:
    """Un criterio del art. 6. ``clave`` es el nombre del argumento en :func:`evaluar_alcance`."""

    id: str
    clave: ClaveAlcance
    nombre: str
    pregunta: str


CRITERIOS = (
    Criterio(
        id="D007-ART6-C1",
        clave=ClaveAlcance.USA_IA,
        nombre="utiliza inteligencia artificial",
        # Definición del art. 2, literal g).
        pregunta=(
            "¿El sistema utiliza inteligencia artificial? Es decir, ¿es un sistema basado en "
            "máquinas que, a partir de los datos de entrada que recibe, infiere cómo generar "
            "predicciones, contenidos, recomendaciones o decisiones? (art. 2, literal g)"
        ),
    ),
    Criterio(
        id="D007-ART6-C2",
        clave=ClaveAlcance.ES_SDA,
        nombre="es un sistema de toma de decisiones automatizadas (SDA)",
        # Definición y exclusiones del art. 2, literal f).
        pregunta=(
            "¿El sistema es un Sistema de toma de decisiones automatizadas (SDA)? Es decir, "
            "¿es una tecnología que asiste o sustituye el juicio de los responsables humanos "
            "de la toma de decisiones (por ejemplo, sistemas basados en reglas, regresión, "
            "análisis predictivo, aprendizaje automático o redes neuronales)? "
            "NO cuentan como SDA: los sistemas usados solo para generar, transmitir, manejar, "
            "procesar o almacenar datos digitales; los que solo sistematizan información a la "
            "ciudadanía (observatorios, portales de datos abiertos o estadísticas agregadas); "
            "ni los sistemas de gestión, transacciones, pago y planificación administrativa. "
            "(art. 2, literal f)"
        ),
    ),
    Criterio(
        id="D007-ART6-C3",
        clave=ClaveAlcance.RASTREA_INDIVIDUOS,
        nombre="recolecta datos de individuos para rastreo por proximidad y monitoreo de riesgos",
        pregunta=(
            "¿El sistema o aplicación permite recolectar datos de individuos, en particular de "
            "geolocalización u otros datos sensibles, para el rastreo por proximidad y el "
            "monitoreo de riesgos?"
        ),
    ),
)


@dataclass(frozen=True)
class ResultadoAlcance:
    """Resultado de evaluar el art. 6: si está cubierto y qué criterios cumple."""

    cubierto: bool
    criterios: tuple[Criterio, ...]

    @property
    def explicacion(self) -> str:
        if not self.cubierto:
            return (
                "Según estas respuestas, el sistema no cumple ninguno de los tres criterios del "
                "artículo 6 (D007-ART6), por lo que no estaría dentro del alcance de la "
                "directiva. Confirme esta conclusión con asesoría jurídica."
            )
        detalle = "; ".join(f"{c.id}: {c.nombre}" for c in self.criterios)
        return (
            "El sistema está cubierto por la directiva: cumple al menos uno de los criterios "
            f"del artículo 6 ({detalle})."
        )


def evaluar_alcance(*, usa_ia: bool, es_sda: bool, rastrea_individuos: bool) -> ResultadoAlcance:
    """Evalúa el art. 6: el sistema está cubierto si cumple **al menos uno** de los 3 criterios."""
    respuestas = {"usa_ia": usa_ia, "es_sda": es_sda, "rastrea_individuos": rastrea_individuos}
    cumplidos = tuple(c for c in CRITERIOS if respuestas[c.clave])
    return ResultadoAlcance(cubierto=bool(cumplidos), criterios=cumplidos)


# --------------------------------------------------------------------------- art. 13


@dataclass(frozen=True)
class Categoria:
    """Una de las siete finalidades del art. 13 que convierten un sistema en de mayor exigencia."""

    id: str
    clave: ClaveCategoria
    literal: str
    nombre: str
    pregunta: str


CATEGORIAS = (
    Categoria(
        id="D007-ART13-I",
        clave=ClaveCategoria.BENEFICIOS,
        literal="i",
        nombre="evaluar, priorizar y determinar la asignación o denegación de beneficios, "
        "subsidios, apoyos, empleos o servicios",
        pregunta=(
            "¿Se usa para evaluar, priorizar y determinar la asignación o denegación de "
            "beneficios, subsidios, apoyos, empleos o servicios?"
        ),
    ),
    Categoria(
        id="D007-ART13-II",
        clave=ClaveCategoria.RIESGOS,
        literal="ii",
        nombre="predecir riesgos asociados a conductas (criminalidad, reincidencia, fraude, "
        "deserción u otras situaciones que puedan afectar derechos)",
        pregunta=(
            "¿Se usa para predecir riesgos asociados a conductas como criminalidad, "
            "reincidencia, fraude, deserción u otras situaciones que puedan afectar derechos?"
        ),
    ),
    Categoria(
        id="D007-ART13-III",
        clave=ClaveCategoria.PERFILAMIENTO,
        literal="iii",
        nombre="generar perfiles individuales o colectivos de personas",
        pregunta="¿Se usa para generar perfiles individuales o colectivos de personas?",
    ),
    Categoria(
        id="D007-ART13-IV",
        clave=ClaveCategoria.EMOCIONES,
        literal="iv",
        nombre="realizar inferencia de emociones",
        pregunta="¿Se usa para realizar inferencia de emociones?",
    ),
    Categoria(
        id="D007-ART13-V",
        clave=ClaveCategoria.POBLACIONES_VULNERABLES,
        literal="v",
        nombre="intervenir o apoyar servicios a niñas, niños y adolescentes, minorías étnicas, "
        "personas con discapacidad, migrantes u otras poblaciones en situación de vulnerabilidad",
        pregunta=(
            "¿Se usa para intervenir o apoyar procesos relacionados con la prestación de "
            "servicios a niñas, niños y adolescentes (NNA), minorías étnicas, personas con "
            "discapacidad, migrantes u otras poblaciones en situación de vulnerabilidad?"
        ),
    ),
    Categoria(
        id="D007-ART13-VI",
        clave=ClaveCategoria.DIAGNOSTICO_SALUD,
        literal="vi",
        nombre="predecir o diagnosticar enfermedades",
        pregunta="¿Se usa para predecir o diagnosticar enfermedades?",
    ),
    Categoria(
        id="D007-ART13-VII",
        clave=ClaveCategoria.SALUD_MENTAL,
        literal="vii",
        nombre="realizar acompañamiento a personas con enfermedades mentales",
        pregunta="¿Se usa para realizar acompañamiento a personas con enfermedades mentales?",
    ),
)


@dataclass(frozen=True)
class ResultadoExigencia:
    """Resultado de evaluar el art. 13: si es de mayor exigencia y por qué categorías."""

    mayor_exigencia: bool
    categorias: tuple[Categoria, ...]

    @property
    def explicacion(self) -> str:
        if not self.mayor_exigencia:
            return (
                "Según estas respuestas, el sistema no es de mayor exigencia (art. 13): basta "
                "con la información mínima de la ficha algorítmica (art. 9)."
            )
        detalle = "; ".join(f"{c.id} ({c.literal}): {c.nombre}" for c in self.categorias)
        return f"El sistema es de mayor exigencia (art. 13). Se usa para: {detalle}."


def evaluar_mayor_exigencia(
    *,
    beneficios: bool,
    riesgos: bool,
    perfilamiento: bool,
    emociones: bool,
    poblaciones_vulnerables: bool,
    diagnostico_salud: bool,
    salud_mental: bool,
) -> ResultadoExigencia:
    """Evalúa el art. 13: es de mayor exigencia si se usa para **al menos una** de 7 finalidades."""
    respuestas = {
        "beneficios": beneficios,
        "riesgos": riesgos,
        "perfilamiento": perfilamiento,
        "emociones": emociones,
        "poblaciones_vulnerables": poblaciones_vulnerables,
        "diagnostico_salud": diagnostico_salud,
        "salud_mental": salud_mental,
    }
    activas = tuple(c for c in CATEGORIAS if respuestas[c.clave])
    return ResultadoExigencia(mayor_exigencia=bool(activas), categorias=activas)
