"""Modelo de la ficha algorítmica (requisitos D007-ART6, ART9, ART11, ART12 y ART13).

El camino soportado para crear una ficha desde datos externos (YAML, JSON, formularios)
es :meth:`Ficha.desde_diccionario`, que devuelve errores en español claro y citando el
requisito incumplido. Construir ``Ficha(...)`` directamente lanza el
``pydantic.ValidationError`` estándar (en inglés).

La ficha tiene tres partes:

* Los campos del art. 9 (obligatorios siempre), más los de los arts. 11 (declaración sobre
  código reutilizado) y 12 (área responsable y plazo de respuesta de las objeciones).
* ``clasificacion``: resultado de ``tk classify`` (arts. 6 y 13). Opcional hasta clasificar.
* ``informacion_adicional``: lo que el art. 13 exige a los sistemas de mayor exigencia. Su
  completitud se verifica en :mod:`transparencia_kit.exigencias`, no al leer el archivo,
  para poder guardar una ficha clasificada que aún está incompleta.

Ejemplo::

    >>> ficha = Ficha.desde_diccionario({
    ...     "nombre": "Asistente virtual de trámites",
    ...     "objetivo": "Orientar a la ciudadanía sobre trámites.",
    ...     "funcion": "Responde preguntas frecuentes en lenguaje natural.",
    ...     "estado": "implementacion",
    ...     "usa_datos_personales": False,
    ...     "tipos_de_datos": ["texto"],
    ...     "desarrollador": "Desarrollado internamente por la entidad",
    ...     "contacto_objeciones": "objeciones@entidad.gov.co",
    ...     "plazo_objeciones": "5 días hábiles",
    ...     "area_responsable_objeciones": "Oficina de Atención al Ciudadano",
    ...     "plazo_respuesta_objeciones": "15 días hábiles",
    ...     "usa_codigo_reutilizado": False,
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

from transparencia_kit.clasificador import ClaveAlcance, ClaveCategoria

REQUISITO_FICHA = "D007-ART9"
REQUISITO_CLASIFICACION = "D007-ART6, D007-ART13"
REQUISITO_INFORMACION_ADICIONAL = "D007-ART13"
REQUISITO_ESTADO_FINAL = "D007-ART10"
REQUISITO_CODIGO_REUTILIZADO = "D007-ART11"
REQUISITO_OBJECIONES = "D007-ART12"

# Requisito que se cita en el mensaje de error según el primer campo afectado.
# Lo que no aparece aquí se atribuye al art. 9 (ficha algorítmica).
_REQUISITO_POR_CAMPO = {
    "clasificacion": REQUISITO_CLASIFICACION,
    "informacion_adicional": REQUISITO_INFORMACION_ADICIONAL,
    "motivo_estado": REQUISITO_ESTADO_FINAL,
    "fecha_decision_estado": REQUISITO_ESTADO_FINAL,
    "usa_codigo_reutilizado": REQUISITO_CODIGO_REUTILIZADO,
    "codigo_reutilizado": REQUISITO_CODIGO_REUTILIZADO,
    "area_responsable_objeciones": REQUISITO_OBJECIONES,
    "plazo_respuesta_objeciones": REQUISITO_OBJECIONES,
}


class EstadoSistema(StrEnum):
    """Etapa del sistema, según el art. 9, literal d) de la directiva."""

    DESARROLLO = "desarrollo"
    IMPLEMENTACION = "implementacion"
    SUSPENSION = "suspension"
    DESCONTINUACION = "descontinuacion"


ESTADOS_FINALES = (EstadoSistema.SUSPENSION, EstadoSistema.DESCONTINUACION)


def _validar_contacto(valor: str) -> str:
    """Art. 9, literales h) e i): correo electrónico y/o medio de contacto institucional.

    Si el texto contiene «@» se trata como un correo y debe estar bien formado; si no, se
    acepta como otro medio institucional (ventanilla, línea telefónica, formulario web...).
    """
    if "@" not in valor:
        return valor
    try:
        return validate_email(valor, check_deliverability=False).normalized
    except EmailNotValidError as exc:
        # No se propaga el detalle de la librería: viene en inglés.
        raise PydanticCustomError(
            "correo_invalido",
            "parece un correo electrónico pero no es válido (ejemplo: nombre@entidad.gov.co)",
        ) from exc


Texto = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Contacto = Annotated[Texto, AfterValidator(_validar_contacto)]


class _Seccion(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Clasificacion(_Seccion):
    """Resultado de ``tk classify``: qué criterios del art. 6 y qué categorías del art. 13 aplican.

    Solo se guardan las respuestas afirmativas; el resto se deriva (``esta_cubierto``,
    ``es_mayor_exigencia``) para que no puedan contradecirse al editar el archivo a mano.
    """

    criterios_alcance: list[ClaveAlcance]
    categorias_mayor_exigencia: list[ClaveCategoria]

    @property
    def esta_cubierto(self) -> bool:
        return bool(self.criterios_alcance)

    @property
    def es_mayor_exigencia(self) -> bool:
        return bool(self.categorias_mayor_exigencia)


class CodigoReutilizado(_Seccion):
    """Art. 11: un sistema de origen del código reutilizado."""

    sistema_origen: Texto
    funcionalidades: Texto
    razones: Texto


class Entrenamiento(_Seccion):
    """Art. 13, literal f): solo aplica si el sistema usa modelos entrenados con datos."""

    usa_modelos_entrenados: bool | None = None
    tipos_de_datos: list[Texto] | None = None
    origen: Texto | None = None
    medidas_sesgos: Texto | None = None


class InformacionAdicional(_Seccion):
    """Información que el art. 13 exige publicar a los sistemas de mayor exigencia."""

    criterios_decision: Texto | None = None  # literal a)
    explicacion_uso: Texto | None = None  # literal b)
    resumen_analisis_impacto: Texto | None = None  # literal c)
    medidas_mitigacion: Texto | None = None  # literal d)
    # Literal e): los plazos, canales y autoridades ya se declaran en los campos del art. 12 de
    # la ficha (obligatorios para todo sistema); aquí solo se añaden los posibles resultados.
    resultados_objeciones: Texto | None = None
    entrenamiento: Entrenamiento | None = None  # literal f)
    usa_acciones_afirmativas: bool | None = None  # parágrafo 2
    justificacion_acciones_afirmativas: Texto | None = None  # parágrafo 2


class Ficha(BaseModel):
    """Ficha algorítmica: los 9 campos del art. 9 más versión y fecha de actualización."""

    model_config = ConfigDict(extra="forbid")

    nombre: Texto
    objetivo: Texto
    funcion: Texto
    estado: EstadoSistema
    fecha_estimada_implementacion: date | None = Field(default=None, validate_default=True)
    motivo_estado: Texto | None = Field(default=None, validate_default=True)
    fecha_decision_estado: date | None = Field(default=None, validate_default=True)
    usa_datos_personales: bool
    tipos_de_datos: Annotated[list[Texto], Field(min_length=1)]
    desarrollador: Texto
    contacto_objeciones: Contacto
    plazo_objeciones: Texto
    area_responsable_objeciones: Texto
    plazo_respuesta_objeciones: Texto
    usa_codigo_reutilizado: bool
    codigo_reutilizado: list[CodigoReutilizado] | None = Field(
        default=None, validate_default=True
    )
    contacto_informacion: Contacto
    version: Annotated[str, Field(pattern=r"^\d+\.\d+\.\d+$")]
    fecha_actualizacion: date
    clasificacion: Clasificacion | None = None
    informacion_adicional: InformacionAdicional | None = None

    @field_validator("fecha_estimada_implementacion")
    @classmethod
    def _fecha_estimada_si_esta_en_desarrollo(
        cls, valor: date | None, info: ValidationInfo
    ) -> date | None:
        if valor is None and info.data.get("estado") == EstadoSistema.DESARROLLO:
            raise PydanticCustomError(
                "obligatorio_segun_estado",
                "es obligatorio cuando el sistema está en desarrollo (fecha estimada de paso "
                "a implementación)",
            )
        return valor

    @field_validator("motivo_estado", "fecha_decision_estado")
    @classmethod
    def _motivo_y_fecha_si_esta_suspendido_o_descontinuado(
        cls, valor: Any, info: ValidationInfo
    ) -> Any:
        if valor is None and info.data.get("estado") in ESTADOS_FINALES:
            raise PydanticCustomError(
                "obligatorio_segun_estado",
                "es obligatorio cuando el sistema está suspendido o descontinuado",
            )
        return valor

    @field_validator("codigo_reutilizado")
    @classmethod
    def _detalle_del_codigo_reutilizado(
        cls, valor: list[CodigoReutilizado] | None, info: ValidationInfo
    ) -> list[CodigoReutilizado] | None:
        reutiliza = info.data.get("usa_codigo_reutilizado")
        if reutiliza is True and not valor:
            raise PydanticCustomError(
                "obligatorio_si_reutiliza",
                "es obligatorio cuando el sistema reutiliza código: indique al menos un sistema "
                "de origen, las funcionalidades heredadas o adaptadas y las razones",
            )
        if reutiliza is False and valor:
            raise PydanticCustomError(
                "solo_si_reutiliza",
                "solo aplica cuando el sistema reutiliza código; elimínelo o marque "
                "«usa_codigo_reutilizado» como verdadero",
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
        """Crea una ficha validada o lanza :class:`FichaInvalidaError` con mensajes en español.

        Valida el formato de todos los campos y el art. 9. La completitud de la información
        adicional del art. 13 se verifica aparte, con
        :func:`transparencia_kit.exigencias.verificar_informacion_adicional`.
        """
        if not isinstance(datos, Mapping):
            raise FichaInvalidaError(
                [f"[{REQUISITO_FICHA}] La ficha debe ser un conjunto de campos (clave: valor)."]
            )
        try:
            return cls.model_validate(dict(datos))
        except ValidationError as exc:
            detalles = exc.errors()
            raise FichaInvalidaError(
                [_traducir_error(e) for e in detalles],
                [str(e["loc"][0]) for e in detalles if e["loc"]],
            ) from exc


class FichaInvalidaError(ValueError):
    """La ficha no cumple los requisitos de formato o del art. 9.

    ``errores`` lista cada problema en español; ``campos`` los nombres de los campos afectados.
    """

    def __init__(self, errores: list[str], campos: list[str] | None = None) -> None:
        self.errores = errores
        self.campos = campos or []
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
    "model_type": "debe ser un conjunto de campos (clave: valor)",
    "too_short": "debe indicar al menos un tipo de dato (por ejemplo: texto, imágenes, "
    "registros transaccionales, datos personales)",
}


def _traducir_error(error: Mapping[str, Any]) -> str:
    campo = ".".join(str(parte) for parte in error["loc"])
    primero = str(error["loc"][0]) if error["loc"] else ""
    requisito = _REQUISITO_POR_CAMPO.get(primero, REQUISITO_FICHA)
    tipo = error["type"]
    if tipo == "enum":
        # Pydantic une las opciones con " or " (inglés): se reemplaza por una coma.
        permitidos = error["ctx"]["expected"].replace("'", "").replace(" or ", ", ")
        detalle = f"no es un valor permitido; use uno de: {permitidos}"
    elif tipo == "string_pattern_mismatch" and campo == "version":
        detalle = "debe tener formato MAYOR.MENOR.PARCHE (por ejemplo, 1.0.0)"
    elif tipo in _MENSAJES_ESTANDAR:
        detalle = _MENSAJES_ESTANDAR[tipo]
    elif tipo in {
        "correo_invalido",
        "obligatorio_segun_estado",
        "obligatorio_si_reutiliza",
        "solo_si_reutiliza",
        "fecha_futura",
    }:
        detalle = error["msg"]
    else:
        detalle = f"no es válido ({error['msg']})"
    return f"[{requisito}] El campo «{campo}» {detalle}."
