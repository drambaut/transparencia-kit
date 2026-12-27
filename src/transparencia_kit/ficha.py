"""Modelo de la ficha algorítmica (requisito D007-ART9).

El camino soportado para crear una ficha desde datos externos (YAML, JSON, formularios)
es :meth:`Ficha.desde_diccionario`, que devuelve errores en español claro y citando el
requisito incumplido. Construir ``Ficha(...)`` directamente lanza el
``pydantic.ValidationError`` estándar (en inglés).

Ejemplo::

    >>> ficha = Ficha.desde_diccionario({
    ...     "nombre": "Asistente virtual de trámites",
    ...     "objetivo": "Orientar a la ciudadanía sobre trámites.",
    ...     "funcion": "Responde preguntas frecuentes en lenguaje natural.",
    ...     "estado": "en_produccion",
    ...     "usa_datos_personales": False,
    ...     "tipos_de_datos": [],
    ...     "desarrollador": "Entidad X",
    ...     "contacto_objeciones": "objeciones@entidad.gov.co",
    ...     "contacto_informacion": "info@entidad.gov.co",
    ...     "version": "1.0.0",
    ...     "fecha_actualizacion": "2026-01-15",
    ... })
    >>> ficha.nombre
    'Asistente virtual de trámites'
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date
from enum import StrEnum
from typing import Annotated, Any

from email_validator import EmailNotValidError, validate_email
from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    ValidationInfo,
    field_validator,
)
from pydantic_core import PydanticCustomError

REQUISITO_FICHA = "D007-ART9"


class EstadoSistema(StrEnum):
    """Estados permitidos del sistema.

    [TBD] Verificar contra el texto oficial de la directiva (art. 9): los valores
    actuales son provisionales.
    """

    EN_DISENO = "en_diseno"
    EN_DESARROLLO = "en_desarrollo"
    EN_PRODUCCION = "en_produccion"
    FUERA_DE_SERVICIO = "fuera_de_servicio"


def _validar_correo(valor: str) -> str:
    try:
        return validate_email(valor, check_deliverability=False).normalized
    except EmailNotValidError as exc:
        # No se propaga el detalle de la librería: viene en inglés.
        raise PydanticCustomError(
            "correo_invalido",
            "no es un correo electrónico válido (ejemplo: nombre@entidad.gov.co)",
        ) from exc


Texto = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Correo = Annotated[Texto, AfterValidator(_validar_correo)]


class Ficha(BaseModel):
    """Ficha algorítmica: los 9 campos del art. 9 más versión y fecha de actualización."""

    model_config = ConfigDict(extra="forbid")

    nombre: Texto
    objetivo: Texto
    funcion: Texto
    estado: EstadoSistema
    usa_datos_personales: bool
    tipos_de_datos: list[Texto]
    desarrollador: Texto
    contacto_objeciones: Correo
    contacto_informacion: Correo
    version: Annotated[str, Field(pattern=r"^\d+\.\d+\.\d+$")]
    fecha_actualizacion: date

    @field_validator("tipos_de_datos")
    @classmethod
    def _exigir_tipos_si_hay_datos_personales(
        cls, valor: list[str], info: ValidationInfo
    ) -> list[str]:
        if info.data.get("usa_datos_personales") and not valor:
            raise PydanticCustomError(
                "tipos_de_datos_requeridos",
                "debe indicar al menos un tipo de dato cuando el sistema usa datos personales",
            )
        return valor

    @field_validator("fecha_actualizacion")
    @classmethod
    def _fecha_no_futura(cls, valor: date) -> date:
        if valor > date.today():
            raise PydanticCustomError("fecha_futura", "no puede ser una fecha futura")
        return valor

    @classmethod
    def desde_diccionario(cls, datos: Any) -> Ficha:
        """Crea una ficha validada o lanza :class:`FichaInvalidaError` con mensajes en español."""
        if not isinstance(datos, Mapping):
            raise FichaInvalidaError(
                [f"[{REQUISITO_FICHA}] La ficha debe ser un conjunto de campos (clave: valor)."]
            )
        try:
            return cls.model_validate(dict(datos))
        except ValidationError as exc:
            raise FichaInvalidaError([_traducir_error(e) for e in exc.errors()]) from exc


class FichaInvalidaError(ValueError):
    """La ficha no cumple el requisito D007-ART9. ``errores`` lista cada problema en español."""

    def __init__(self, errores: list[str]) -> None:
        self.errores = errores
        detalle = "\n".join(f"  - {e}" for e in errores)
        super().__init__(f"La ficha algorítmica no es válida:\n{detalle}")


_MENSAJES_ESTANDAR = {
    "missing": "es obligatorio",
    "string_type": "debe ser texto",
    "string_too_short": "no puede estar vacío",
    "bool_type": "debe ser verdadero o falso (true/false)",
    "bool_parsing": "debe ser verdadero o falso (true/false)",
    "list_type": "debe ser una lista",
    "date_type": "debe ser una fecha con formato AAAA-MM-DD",
    "date_parsing": "debe ser una fecha con formato AAAA-MM-DD",
    "date_from_datetime_parsing": "debe ser una fecha con formato AAAA-MM-DD",
    "string_pattern_mismatch": "tiene un formato no permitido",
    "extra_forbidden": "no es un campo reconocido de la ficha",
}


def _traducir_error(error: Mapping[str, Any]) -> str:
    campo = ".".join(str(parte) for parte in error["loc"])
    tipo = error["type"]
    if tipo == "enum":
        permitidos = ", ".join(e.value for e in EstadoSistema)
        detalle = f"no es un valor permitido; use uno de: {permitidos}"
    elif tipo == "string_pattern_mismatch" and campo == "version":
        detalle = "debe tener formato MAYOR.MENOR.PARCHE (por ejemplo, 1.0.0)"
    elif tipo in _MENSAJES_ESTANDAR:
        detalle = _MENSAJES_ESTANDAR[tipo]
    elif tipo in {"correo_invalido", "tipos_de_datos_requeridos", "fecha_futura"}:
        detalle = error["msg"]
    else:
        detalle = f"no es válido ({error['msg']})"
    return f"[{REQUISITO_FICHA}] El campo «{campo}» {detalle}."
