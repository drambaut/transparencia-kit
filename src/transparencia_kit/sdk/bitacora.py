"""Bitácora de decisiones automatizadas (trazabilidad para los arts. 12 y 22).

El decorador :func:`log_decision` guarda, por cada llamada, la entrada, la salida, la versión del
modelo y la fecha, bajo un **ID de decisión** que la persona afectada puede citar al presentar una
objeción (ver :mod:`transparencia_kit.sdk.objeciones`). Los registros se consultan por ese ID.

Privacidad: la entrada suele contener datos personales. Use ``ocultar`` para reemplazar por
``[OCULTO]`` los parámetros que no deben quedar en la bitácora (Ley 1581 de 2012), y proteja el
archivo de la bitácora con los controles de acceso de su entidad.

Ejemplo::

    >>> bitacora = Bitacora("bitacora.sqlite")
    >>> @log_decision(bitacora, version_modelo="2.1.0", ocultar=("cedula",))
    ... def calcular_puntaje(cedula: str, ingresos: float) -> float:
    ...     return 0.8
    >>> calcular_puntaje("123", 1_500_000.0)
    0.8
    >>> bitacora.obtener(decision_actual()).version_modelo
    '2.1.0'
"""

from __future__ import annotations

import functools
import inspect
import json
import sqlite3
import threading
import uuid
from collections.abc import Callable, Iterable
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

REQUISITO_BITACORA = "D007-ART12"
OCULTO = "[OCULTO]"

_decision_en_curso: ContextVar[str | None] = ContextVar("decision_en_curso", default=None)


class ErrorBitacora(RuntimeError):
    """No se pudo registrar o leer una decisión.

    Si la bitácora falla, la decisión **no** se entrega sin registro: una decisión automatizada que
    no se puede rastrear no podría revisarse después (art. 12).
    """


@dataclass(frozen=True)
class Decision:
    """Una decisión registrada."""

    id: str
    fecha: datetime
    funcion: str
    version_modelo: str
    entrada: Any
    salida: Any


def _a_json(valor: Any) -> str:
    return json.dumps(valor, default=str, ensure_ascii=False, sort_keys=True)


class Bitacora:
    """Almacén de decisiones en SQLite (``":memory:"`` por defecto: se pierde al cerrar)."""

    def __init__(self, ruta: str | Path = ":memory:") -> None:
        self._lock = threading.RLock()
        try:
            self._con = sqlite3.connect(str(ruta), check_same_thread=False)
            with self._lock, self._con:
                self._con.execute(
                    "CREATE TABLE IF NOT EXISTS decisiones ("
                    "id TEXT PRIMARY KEY, fecha TEXT NOT NULL, funcion TEXT NOT NULL, "
                    "version_modelo TEXT NOT NULL, entrada TEXT NOT NULL, salida TEXT NOT NULL)"
                )
        except sqlite3.Error as exc:
            raise ErrorBitacora(
                f"[{REQUISITO_BITACORA}] No se pudo abrir la bitácora «{ruta}»: {exc}"
            ) from exc

    def registrar(
        self, funcion: str, version_modelo: str, entrada: Any, salida: Any
    ) -> Decision:
        """Guarda una decisión y devuelve el registro con su ID."""
        decision = Decision(
            id=str(uuid.uuid4()),
            fecha=datetime.now(UTC),
            funcion=funcion,
            version_modelo=version_modelo,
            entrada=json.loads(_a_json(entrada)),
            salida=json.loads(_a_json(salida)),
        )
        try:
            with self._lock, self._con:
                self._con.execute(
                    "INSERT INTO decisiones VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        decision.id,
                        decision.fecha.isoformat(),
                        funcion,
                        version_modelo,
                        _a_json(entrada),
                        _a_json(salida),
                    ),
                )
        except sqlite3.Error as exc:
            raise ErrorBitacora(
                f"[{REQUISITO_BITACORA}] No se pudo registrar la decisión: {exc}"
            ) from exc
        return decision

    def obtener(self, decision_id: str) -> Decision | None:
        """La decisión con ese ID, o ``None`` si no existe."""
        try:
            with self._lock:
                fila = self._con.execute(
                    "SELECT id, fecha, funcion, version_modelo, entrada, salida "
                    "FROM decisiones WHERE id = ?",
                    (decision_id,),
                ).fetchone()
        except sqlite3.Error as exc:
            raise ErrorBitacora(
                f"[{REQUISITO_BITACORA}] No se pudo consultar la bitácora: {exc}"
            ) from exc
        if fila is None:
            return None
        return Decision(
            id=fila[0],
            fecha=datetime.fromisoformat(fila[1]),
            funcion=fila[2],
            version_modelo=fila[3],
            entrada=json.loads(fila[4]),
            salida=json.loads(fila[5]),
        )

    def cerrar(self) -> None:
        with self._lock:
            self._con.close()


def decision_actual() -> str | None:
    """ID de la última decisión registrada por :func:`log_decision` en este contexto.

    Úselo justo después de llamar a la función decorada para entregar el ID a la persona afectada
    (así podrá citarlo en una objeción).
    """
    return _decision_en_curso.get()


def _entrada(firma: inspect.Signature, args: tuple, kwargs: dict, ocultar: Iterable[str]) -> dict:
    enlazados = firma.bind(*args, **kwargs)
    enlazados.apply_defaults()
    ocultos = set(ocultar)
    return {n: (OCULTO if n in ocultos else v) for n, v in enlazados.arguments.items()}


def log_decision(
    bitacora: Bitacora,
    *,
    version_modelo: str,
    ocultar: Iterable[str] = (),
    nombre: str | None = None,
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Decorador: registra la entrada, la salida, la versión del modelo y la fecha de cada llamada.

    Funciona con funciones síncronas y ``async``. El valor devuelto no cambia; el ID del registro
    se obtiene con :func:`decision_actual`. Si la función lanza una excepción no se registra nada
    (no hubo decisión) y la excepción se propaga. Si la bitácora falla se lanza
    :class:`ErrorBitacora`.
    """
    if not version_modelo or not version_modelo.strip():
        raise ErrorBitacora(f"[{REQUISITO_BITACORA}] Indique la versión del modelo.")

    def decorador(funcion: Callable[..., Any]) -> Callable[..., Any]:
        firma = inspect.signature(funcion)
        etiqueta = nombre or funcion.__qualname__
        ocultos = tuple(ocultar)
        desconocidos = [o for o in ocultos if o not in firma.parameters]
        if desconocidos:
            raise ErrorBitacora(
                f"[{REQUISITO_BITACORA}] La función «{etiqueta}» no tiene los parámetros "
                f"que se pidió ocultar: {', '.join(desconocidos)}."
            )

        def registrar(args: tuple, kwargs: dict, resultado: Any) -> None:
            decision = bitacora.registrar(
                etiqueta, version_modelo, _entrada(firma, args, kwargs, ocultos), resultado
            )
            _decision_en_curso.set(decision.id)

        if inspect.iscoroutinefunction(funcion):

            @functools.wraps(funcion)
            async def envoltura_async(*args: Any, **kwargs: Any) -> Any:
                resultado = await funcion(*args, **kwargs)
                registrar(args, kwargs, resultado)
                return resultado

            return envoltura_async

        @functools.wraps(funcion)
        def envoltura(*args: Any, **kwargs: Any) -> Any:
            resultado = funcion(*args, **kwargs)
            registrar(args, kwargs, resultado)
            return resultado

        return envoltura

    return decorador
