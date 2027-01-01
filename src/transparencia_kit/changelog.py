"""Control de cambios de la ficha (requisito D007-ART22) y alerta de ficha desactualizada.

El art. 22 exige incorporar «sin dilación» toda modificación significativa del sistema: cambios en
sus **objetivos, criterios de decisión, tipo de datos utilizados, proveedores, metodologías de
entrenamiento, análisis de impacto o medidas de mitigación de riesgos**. Cada cambio se registra
en ``changelog.yaml`` (junto a la ficha). El art. 9 (parágrafo) pide además actualizar la
información cada año: :func:`ficha_desactualizada` avisa cuando pasaron más de 12 meses.

Ejemplo::

    >>> registrar_cambio("changelog.yaml", Cambio(
    ...     fecha=date(2026, 5, 2), version="1.1.0", tipo=TipoCambio.PROVEEDORES,
    ...     descripcion="Se cambió el proveedor del modelo de lenguaje."))
    >>> [c.tipo.value for c in cargar_historial("changelog.yaml")]
    ['proveedores']
"""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from pathlib import Path
from typing import Annotated

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator
from pydantic_core import PydanticCustomError

from transparencia_kit.archivo import ArchivoFichaError
from transparencia_kit.ficha import Ficha, Texto

REQUISITO_CAMBIOS = "D007-ART22"
NOMBRE_HISTORIAL = "changelog.yaml"
PLAZO_ACTUALIZACION_MESES = 12


class TipoCambio(StrEnum):
    """Las siete clases de modificación significativa que enumera el art. 22."""

    OBJETIVOS = "objetivos"
    CRITERIOS_DECISION = "criterios_decision"
    TIPO_DE_DATOS = "tipo_de_datos"
    PROVEEDORES = "proveedores"
    METODOLOGIAS_ENTRENAMIENTO = "metodologias_entrenamiento"
    ANALISIS_IMPACTO = "analisis_impacto"
    MEDIDAS_MITIGACION = "medidas_mitigacion"


TIPOS_DE_CAMBIO = tuple(t.value for t in TipoCambio)


def hoy() -> date:
    """Fecha actual (se aísla en una función para poder fijarla en las pruebas)."""
    return date.today()


class Cambio(BaseModel):
    """Una modificación significativa del sistema."""

    model_config = ConfigDict(extra="forbid")

    fecha: date
    version: Annotated[str, Field(pattern=r"^\d+\.\d+\.\d+$")]
    tipo: TipoCambio
    descripcion: Texto

    @field_validator("fecha")
    @classmethod
    def _fecha_no_futura(cls, valor: date) -> date:
        if valor > hoy():
            raise PydanticCustomError("fecha_futura", "no puede ser una fecha futura")
        return valor


class _Historial(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cambios: list[Cambio] = []


def ruta_historial(ruta_ficha: Path) -> Path:
    """``changelog.yaml`` vive en la misma carpeta que la ficha."""
    return ruta_ficha.parent / NOMBRE_HISTORIAL


def traducir_error(error: dict) -> str:
    campo = ".".join(str(p) for p in error["loc"])
    tipo = error["type"]
    if tipo == "missing":
        detalle = "es obligatorio"
    elif tipo == "enum":
        detalle = f"no es un tipo de cambio permitido; use uno de: {', '.join(TIPOS_DE_CAMBIO)}"
    elif tipo in {"date_type", "date_parsing", "date_from_datetime_parsing"}:
        detalle = "debe ser una fecha con formato AAAA-MM-DD"
    elif tipo == "string_pattern_mismatch":
        detalle = "debe tener formato MAYOR.MENOR.PARCHE (por ejemplo, 1.0.0)"
    elif tipo in {"string_type", "string_too_short"}:
        detalle = "debe ser un texto que no esté vacío"
    elif tipo == "fecha_futura":
        detalle = error["msg"]
    elif tipo == "extra_forbidden":
        detalle = "no es un campo reconocido"
    else:
        detalle = "no es válido"
    return f"[{REQUISITO_CAMBIOS}] El campo «{campo}» {detalle}."


def cargar_historial(ruta: str | Path) -> list[Cambio]:
    """Lee ``changelog.yaml``. Si el archivo no existe, el historial está vacío.

    Lanza :class:`~transparencia_kit.archivo.ArchivoFichaError` (en español) si el archivo no se
    puede leer, no es YAML válido o algún registro no cumple el formato.
    """
    ruta = Path(ruta)
    if not ruta.exists():
        return []
    try:
        datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as exc:
        raise ArchivoFichaError(f"No se pudo leer «{ruta}».") from exc
    except yaml.YAMLError as exc:
        raise ArchivoFichaError(f"«{ruta}» no es un YAML válido.") from exc
    if datos is None:
        return []
    try:
        return _Historial.model_validate(datos).cambios
    except ValidationError as exc:
        detalle = "\n".join(f"  - {traducir_error(e)}" for e in exc.errors())
        raise ArchivoFichaError(
            f"El historial de cambios «{ruta}» no es válido:\n{detalle}"
        ) from exc


def registrar_cambio(ruta: str | Path, cambio: Cambio) -> None:
    """Añade un cambio al final de ``changelog.yaml`` (lo crea si no existe)."""
    ruta = Path(ruta)
    cambios = [*cargar_historial(ruta), cambio]
    datos = {
        "cambios": [
            {**c.model_dump(mode="json"), "fecha": c.fecha}  # fecha YAML sin comillas
            for c in cambios
        ]
    }
    texto = yaml.safe_dump(datos, sort_keys=False, allow_unicode=True, default_flow_style=False)
    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(texto, encoding="utf-8", newline="\n")
    except OSError as exc:
        raise ArchivoFichaError(f"No se pudo escribir «{ruta}».") from exc


def meses_completos(desde: date, hasta: date) -> int:
    """Meses completos transcurridos entre dos fechas (0 si ``hasta`` es anterior)."""
    meses = (hasta.year - desde.year) * 12 + (hasta.month - desde.month)
    if hasta.day < desde.day:
        meses -= 1
    return max(meses, 0)


def ficha_desactualizada(ficha: Ficha, hasta: date | None = None) -> str | None:
    """Mensaje de advertencia si la ficha lleva más de 12 meses sin actualizarse; si no, ``None``.

    «Más de 12 meses» significa que ya se cumplió el año y pasó al menos un día más: una ficha
    actualizada el 2026-01-15 aún está al día el 2027-01-15 y se avisa desde el 2027-01-16.
    """
    hasta = hasta or hoy()
    meses = meses_completos(ficha.fecha_actualizacion, hasta)
    if meses < PLAZO_ACTUALIZACION_MESES or (
        meses == PLAZO_ACTUALIZACION_MESES and hasta.day == ficha.fecha_actualizacion.day
    ):
        return None
    return (
        f"[{REQUISITO_CAMBIOS}] La ficha se actualizó por última vez el "
        f"{ficha.fecha_actualizacion.isoformat()}, hace {meses} meses. La directiva pide "
        "actualizar la información al menos cada año (art. 9, parágrafo). Revísela y, si hubo "
        "cambios, regístrelos con «tk changelog add»; si no, confirme que sigue vigente "
        "actualizando «fecha_actualizacion» en la ficha."
    )
