"""SDK de ejecución: cumplimiento en tiempo de ejecución de los arts. 12 y 15 de la directiva.

* :mod:`~transparencia_kit.sdk.aviso`: aviso de sistema automatizado en chatbots (art. 15).
* :mod:`~transparencia_kit.sdk.bitacora`: bitácora de decisiones (``@log_decision``).
* :mod:`~transparencia_kit.sdk.objeciones`: objeciones y revisión humana (art. 12).
* :mod:`~transparencia_kit.sdk.web`: rutas FastAPI (``pip install "transparencia-kit[fastapi]"``).

Ayuda a documentar y a operar el cumplimiento; no certifica cumplimiento legal.
"""

from transparencia_kit.sdk.aviso import AVISO_POR_DEFECTO, AvisoChatbot, con_aviso
from transparencia_kit.sdk.bitacora import Bitacora, Decision, decision_actual, log_decision
from transparencia_kit.sdk.objeciones import (
    EstadoObjecion,
    GestorObjeciones,
    Objecion,
    RepositorioObjeciones,
    ResultadoRevision,
)

__all__ = [
    "AVISO_POR_DEFECTO",
    "AvisoChatbot",
    "Bitacora",
    "Decision",
    "EstadoObjecion",
    "GestorObjeciones",
    "Objecion",
    "RepositorioObjeciones",
    "ResultadoRevision",
    "con_aviso",
    "decision_actual",
    "log_decision",
]
