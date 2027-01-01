"""Migración de fichas escritas antes de los arts. 11 y 12 (y de la unificación del art. 13 e).

Qué cambió en la ficha:

* Art. 12: ahora son obligatorios ``area_responsable_objeciones`` y ``plazo_respuesta_objeciones``.
* Art. 11: ahora es obligatorio declarar ``usa_codigo_reutilizado`` (y, si es verdadero, el
  detalle en ``codigo_reutilizado``).
* Art. 13 e): ``informacion_adicional.procedimiento_objeciones`` desaparece. Sus plazos, canales
  y autoridades ya se declaran con los campos del art. 12; solo se conserva ``resultados``, que
  pasa a ``informacion_adicional.resultados_objeciones``.

:func:`planear_migracion` no escribe nada ni pregunta nada: calcula qué falta, qué se puede
proponer con lo que la ficha ya decía y qué se movió. La interacción vive en ``tk migrate``.

Ejemplo::

    >>> plan = planear_migracion(datos_antiguos)
    >>> plan.faltantes
    ['usa_codigo_reutilizado', 'area_responsable_objeciones', 'plazo_respuesta_objeciones']
"""

from __future__ import annotations

import copy
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

CAMPOS_NUEVOS = (
    "usa_codigo_reutilizado",
    "area_responsable_objeciones",
    "plazo_respuesta_objeciones",
)
CLAVE_ANTIGUA = "procedimiento_objeciones"
CLAVE_NUEVA = "resultados_objeciones"

# Dato del procedimiento antiguo que sirve de propuesta para un campo nuevo del art. 12.
_SUGERENCIAS = {
    "autoridades": "area_responsable_objeciones",
    "plazos": "plazo_respuesta_objeciones",
}


@dataclass(frozen=True)
class PlanMigracion:
    """Resultado de analizar una ficha: qué hay que preguntar y qué ya se movió."""

    datos: dict[str, Any]
    faltantes: list[str] = field(default_factory=list)
    sugerencias: dict[str, str] = field(default_factory=dict)
    avisos: list[str] = field(default_factory=list)

    @property
    def hay_cambios(self) -> bool:
        return bool(self.faltantes or self.avisos)


def necesita_migracion(campos: list[str], errores: list[str]) -> bool:
    """¿Los errores de validación se explican por una ficha anterior a los arts. 11 y 12?"""
    return any(c in CAMPOS_NUEVOS for c in campos) or any(CLAVE_ANTIGUA in e for e in errores)


def planear_migracion(datos: Any) -> PlanMigracion:
    """Analiza los datos crudos de una ficha. No modifica el argumento."""
    if not isinstance(datos, Mapping):
        return PlanMigracion(datos={})
    nuevos = copy.deepcopy(dict(datos))
    sugerencias: dict[str, str] = {}
    avisos: list[str] = []

    info = nuevos.get("informacion_adicional")
    if isinstance(info, dict) and CLAVE_ANTIGUA in info:
        antiguo = info.pop(CLAVE_ANTIGUA)
        if isinstance(antiguo, Mapping):
            resultados = antiguo.get("resultados")
            if resultados and CLAVE_NUEVA not in info:
                info[CLAVE_NUEVA] = resultados
                avisos.append(
                    f"«{CLAVE_ANTIGUA}.resultados» pasó a «informacion_adicional.{CLAVE_NUEVA}» "
                    "(D007-ART13-E)."
                )
            for origen, destino in _SUGERENCIAS.items():
                if antiguo.get(origen) and destino not in nuevos:
                    sugerencias[destino] = str(antiguo[origen])
        avisos.append(
            f"Se eliminó «informacion_adicional.{CLAVE_ANTIGUA}»: los plazos, canales y "
            "autoridades del procedimiento de objeciones ahora se declaran una sola vez, en los "
            "campos del art. 12 de la ficha (D007-ART12)."
        )

    faltantes = [c for c in CAMPOS_NUEVOS if c not in nuevos]
    return PlanMigracion(nuevos, faltantes, sugerencias, avisos)
