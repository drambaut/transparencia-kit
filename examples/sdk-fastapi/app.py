"""Ejemplo de punta a punta del SDK de transparencia-kit con FastAPI (entidad ficticia).

Cubre tres obligaciones en tiempo de ejecución:

* Art. 15: el chatbot informa que es un sistema automatizado (``GET /aviso`` y primera respuesta).
* Decisiones trazables: ``@log_decision`` guarda cada decisión y devuelve su ID.
* Art. 12: la persona objeta una decisión con su ID; un revisor humano la revisa y responde.

Para ejecutarlo::

    pip install "transparencia-kit[fastapi]" uvicorn
    REVISOR_TOKEN="un-secreto-largo" uvicorn app:app --reload   # desde esta carpeta

Las rutas del revisor están protegidas con un token de ejemplo. **En un sistema real** use la
autenticación de su entidad (SSO, OAuth2...) en lugar de un token compartido.
"""

import os
import secrets

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

from transparencia_kit.sdk import (
    AvisoChatbot,
    Bitacora,
    GestorObjeciones,
    RepositorioObjeciones,
    con_aviso,
    decision_actual,
    log_decision,
)
from transparencia_kit.sdk.web import crear_router_aviso, crear_router_objeciones

VERSION_MODELO = "1.0.0"
# Debe coincidir con «plazo_respuesta_objeciones» de la ficha (10 días hábiles).
PLAZO_RESPUESTA_DIAS_HABILES = 10


class MensajeChat(BaseModel):
    conversacion_id: str
    mensaje: str


class SolicitudSubsidio(BaseModel):
    documento: str  # dato personal: no se guarda en la bitácora
    ingresos_mensuales: float
    personas_en_el_hogar: int


def crear_app(ruta_bd: str = ":memory:") -> FastAPI:
    """Crea la aplicación. Con ``ruta_bd`` de archivo, los registros sobreviven a los reinicios."""
    bitacora = Bitacora(ruta_bd)
    gestor = GestorObjeciones(
        bitacora,
        plazo_respuesta_dias_habiles=PLAZO_RESPUESTA_DIAS_HABILES,
        repositorio=RepositorioObjeciones(ruta_bd),
    )
    aviso = AvisoChatbot()

    @con_aviso(aviso)
    def responder_chat(conversacion_id: str, mensaje: str) -> str:
        return f"Recibí su mensaje: «{mensaje}». ¿En qué trámite puedo orientarle?"

    @log_decision(bitacora, version_modelo=VERSION_MODELO, ocultar=("documento",))
    def calcular_prioridad(
        documento: str, ingresos_mensuales: float, personas_en_el_hogar: int
    ) -> dict:
        ingreso_por_persona = ingresos_mensuales / max(personas_en_el_hogar, 1)
        prioridad = "alta" if ingreso_por_persona < 500_000 else "media"
        return {"prioridad": prioridad, "ingreso_por_persona": round(ingreso_por_persona)}

    def revisor_autenticado(x_revisor_token: str = Header(default="")) -> str:
        esperado = os.environ.get("REVISOR_TOKEN", "")
        if not esperado:
            raise HTTPException(503, "Las rutas del revisor no están configuradas (REVISOR_TOKEN).")
        if not secrets.compare_digest(x_revisor_token, esperado):
            raise HTTPException(401, "Credenciales de revisor no válidas.")
        return "Revisor de ejemplo"

    app = FastAPI(title="Ejemplo de transparencia algorítmica")
    app.include_router(crear_router_aviso(aviso))
    app.include_router(crear_router_objeciones(gestor, dependencia_revisor=revisor_autenticado))

    @app.post("/chat")
    def chat(datos: MensajeChat) -> dict:
        return {"respuesta": responder_chat(datos.conversacion_id, datos.mensaje)}

    @app.post("/decision")
    def decidir(solicitud: SolicitudSubsidio) -> dict:
        resultado = calcular_prioridad(**solicitud.model_dump())
        # El ID permite a la persona citar esta decisión si presenta una objeción (art. 12).
        return {"decision_id": decision_actual(), **resultado}

    return app


app = crear_app()
