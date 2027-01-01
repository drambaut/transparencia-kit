"""Aviso de sistema automatizado para chatbots y asistentes virtuales (requisito D007-ART15).

El art. 15 exige informar, **antes de iniciar la interacción**, de forma clara, visible y en
lenguaje comprensible, que la persona interactúa con un sistema automatizado y lo que esto
implica. :class:`AvisoChatbot` antepone el aviso a la **primera respuesta de cada conversación**
y ofrece el texto para mostrarlo al abrir el chat (por ejemplo, con ``GET /aviso``).

El texto por defecto **no proviene de la directiva**: es una propuesta en lenguaje sencillo que la
entidad debe revisar (idealmente con su equipo jurídico) y adaptar.

Ejemplo::

    >>> aviso = AvisoChatbot()
    >>> aviso.aplicar("conversacion-1", "Hola, ¿en qué puedo ayudarle?")  # primera respuesta
    'Está conversando con un sistema automatizado ...\n\nHola, ¿en qué puedo ayudarle?'
    >>> aviso.aplicar("conversacion-1", "Claro, le explico el trámite.")  # ya se informó
    'Claro, le explico el trámite.'
"""

from __future__ import annotations

import functools
import inspect
import threading
from collections import OrderedDict
from collections.abc import Callable
from typing import Any

REQUISITO_AVISO = "D007-ART15"

AVISO_POR_DEFECTO = (
    "Está conversando con un sistema automatizado, no con una persona. Las respuestas las genera "
    "un programa de computador y pueden contener errores. Si prefiere, puede pedir atención de "
    "una persona por los canales oficiales de la entidad."
)


class ErrorAviso(ValueError):
    """El aviso o la conversación no son válidos."""


class AvisoChatbot:
    """Antepone el aviso a la primera respuesta de cada conversación.

    Recuerda las conversaciones ya informadas en memoria (hasta ``max_conversaciones``). Si una
    conversación antigua se olvida, la persona **vuelve a ver el aviso**: el fallo es siempre por
    el lado de informar de más, nunca de menos. Si no se indica identificador de conversación, el
    aviso se antepone siempre.
    """

    def __init__(self, texto: str = AVISO_POR_DEFECTO, max_conversaciones: int = 100_000) -> None:
        if not isinstance(texto, str) or not texto.strip():
            raise ErrorAviso(f"[{REQUISITO_AVISO}] El texto del aviso no puede estar vacío.")
        if max_conversaciones < 1:
            raise ErrorAviso(
                f"[{REQUISITO_AVISO}] «max_conversaciones» debe ser un número mayor que cero."
            )
        self.texto = texto.strip()
        self._max = max_conversaciones
        self._vistas: OrderedDict[str, None] = OrderedDict()
        self._lock = threading.Lock()

    def primera_vez(self, conversacion_id: str | None) -> bool:
        """``True`` si aún no se informó a esta conversación (y la marca como informada)."""
        if not conversacion_id:
            return True
        with self._lock:
            if conversacion_id in self._vistas:
                self._vistas.move_to_end(conversacion_id)
                return False
            self._vistas[conversacion_id] = None
            if len(self._vistas) > self._max:
                self._vistas.popitem(last=False)
            return True

    def aplicar(self, conversacion_id: str | None, respuesta: str) -> str:
        """Devuelve la respuesta, con el aviso por delante si es la primera de la conversación."""
        if self.primera_vez(conversacion_id):
            return f"{self.texto}\n\n{respuesta}"
        return respuesta


def con_aviso(
    aviso: AvisoChatbot, conversacion: str = "conversacion_id"
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Decorador para la función que genera la respuesta del chatbot (síncrona o ``async``).

    ``conversacion`` es el nombre del parámetro de la función que identifica la conversación.
    La función debe devolver el texto de la respuesta (``str``).
    """

    def decorador(funcion: Callable[..., Any]) -> Callable[..., Any]:
        firma = inspect.signature(funcion)
        if conversacion not in firma.parameters:
            raise ErrorAviso(
                f"[{REQUISITO_AVISO}] La función «{funcion.__name__}» no tiene un parámetro "
                f"«{conversacion}» para identificar la conversación."
            )

        def identificar(args: tuple, kwargs: dict) -> Any:
            return firma.bind(*args, **kwargs).arguments.get(conversacion)

        if inspect.iscoroutinefunction(funcion):

            @functools.wraps(funcion)
            async def envoltura_async(*args: Any, **kwargs: Any) -> str:
                respuesta = await funcion(*args, **kwargs)
                return aviso.aplicar(identificar(args, kwargs), respuesta)

            return envoltura_async

        @functools.wraps(funcion)
        def envoltura(*args: Any, **kwargs: Any) -> str:
            respuesta = funcion(*args, **kwargs)
            return aviso.aplicar(identificar(args, kwargs), respuesta)

        return envoltura

    return decorador
