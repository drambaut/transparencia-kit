"""Rutas FastAPI del SDK: ``GET /aviso`` (art. 15) y ``/objeciones`` (art. 12).

Requiere FastAPI: ``pip install "transparencia-kit[fastapi]"``.

Seguridad, por diseño:

* Presentar una objeción (``POST /objeciones``) y consultarla con su ID (``GET /objeciones/{id}``)
  son rutas **públicas**: cualquier persona afectada debe poder ejercer su derecho. El ID de la
  objeción es un UUID aleatorio que hace de llave de consulta. Proteja estas rutas contra abuso
  (límite de peticiones) en su infraestructura.
* Las rutas del **revisor** (listar pendientes, iniciar la revisión y responder) solo se montan si
  se indica ``dependencia_revisor``: una dependencia de FastAPI que autentica a la persona y
  devuelve su nombre. Sin ella no existen, de modo que nadie puede responder sin autenticarse.

Ejemplo::

    app = FastAPI()
    app.include_router(crear_router_aviso(AvisoChatbot()))
    app.include_router(crear_router_objeciones(gestor, dependencia_revisor=revisor_autenticado))
"""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from transparencia_kit.sdk.aviso import AvisoChatbot
from transparencia_kit.sdk.objeciones import (
    DatoInvalido,
    DecisionNoEncontrada,
    ErrorObjecion,
    EstadoObjecion,
    GestorObjeciones,
    Objecion,
    ObjecionNoEncontrada,
    ResultadoRevision,
    TransicionInvalida,
)

# Decisión de diseño: qué error de negocio corresponde a qué código HTTP.
_CODIGOS = {
    DecisionNoEncontrada: 404,
    ObjecionNoEncontrada: 404,
    TransicionInvalida: 409,
    DatoInvalido: 422,
}


class RespuestaAviso(BaseModel):
    aviso: str


class NuevaObjecion(BaseModel):
    decision_id: str = Field(description="ID de la decisión que recibió junto con el resultado.")
    motivo: str = Field(description="Por qué no está de acuerdo con la decisión.")
    contacto: str = Field(description="Correo u otro medio para responderle.")


class ObjecionPublica(BaseModel):
    """Lo que ve la persona que presentó la objeción (no incluye su contacto ni al revisor)."""

    id: str
    decision_id: str
    estado: EstadoObjecion
    fecha_presentacion: date
    fecha_limite: date
    resultado: ResultadoRevision | None = None
    respuesta: str | None = None
    fecha_respuesta: date | None = None


class ObjecionInterna(ObjecionPublica):
    """Lo que ve el revisor."""

    motivo: str
    contacto: str
    revisor: str | None = None


class RespuestaRevision(BaseModel):
    resultado: ResultadoRevision
    respuesta: str = Field(description="Explicación de la decisión de la revisión.")


def _publica(o: Objecion) -> ObjecionPublica:
    return ObjecionPublica(
        id=o.id,
        decision_id=o.decision_id,
        estado=o.estado,
        fecha_presentacion=o.fecha_presentacion,
        fecha_limite=o.fecha_limite,
        resultado=o.resultado,
        respuesta=o.respuesta,
        fecha_respuesta=o.fecha_respuesta,
    )


def _interna(o: Objecion) -> ObjecionInterna:
    return ObjecionInterna(
        **_publica(o).model_dump(), motivo=o.motivo, contacto=o.contacto, revisor=o.revisor
    )


def _http(error: ErrorObjecion) -> HTTPException:
    codigo = next((c for tipo, c in _CODIGOS.items() if isinstance(error, tipo)), 400)
    return HTTPException(status_code=codigo, detail=str(error))


def crear_router_aviso(aviso: AvisoChatbot, ruta: str = "/aviso") -> APIRouter:
    """``GET /aviso``: el texto del aviso, para mostrarlo al abrir el chat (art. 15: antes de
    iniciar la interacción)."""
    router = APIRouter(tags=["Transparencia algorítmica"])

    @router.get(ruta, response_model=RespuestaAviso)
    def obtener_aviso() -> RespuestaAviso:
        return RespuestaAviso(aviso=aviso.texto)

    return router


def crear_router_objeciones(
    gestor: GestorObjeciones, *, dependencia_revisor=None, prefijo: str = "/objeciones"
) -> APIRouter:
    """Rutas estándar de objeciones (art. 12). Ver la seguridad en la documentación del módulo."""
    router = APIRouter(prefix=prefijo, tags=["Objeciones (art. 12)"])

    @router.post("", status_code=201, response_model=ObjecionPublica)
    def presentar(datos: NuevaObjecion) -> ObjecionPublica:
        try:
            return _publica(gestor.presentar(datos.decision_id, datos.motivo, datos.contacto))
        except ErrorObjecion as exc:
            raise _http(exc) from exc

    @router.get("/{objecion_id}", response_model=ObjecionPublica)
    def consultar(objecion_id: str) -> ObjecionPublica:
        try:
            return _publica(gestor.consultar(objecion_id))
        except ErrorObjecion as exc:
            raise _http(exc) from exc

    if dependencia_revisor is None:
        return router

    @router.get("", response_model=list[ObjecionInterna])
    def pendientes(revisor: str = Depends(dependencia_revisor)) -> list[ObjecionInterna]:
        return [_interna(o) for o in gestor.sin_resolver()]

    @router.post("/{objecion_id}/revision", response_model=ObjecionInterna)
    def iniciar_revision(
        objecion_id: str, revisor: str = Depends(dependencia_revisor)
    ) -> ObjecionInterna:
        try:
            return _interna(gestor.iniciar_revision(objecion_id, revisor))
        except ErrorObjecion as exc:
            raise _http(exc) from exc

    @router.post("/{objecion_id}/respuesta", response_model=ObjecionInterna)
    def responder(
        objecion_id: str,
        datos: RespuestaRevision,
        revisor: str = Depends(dependencia_revisor),
    ) -> ObjecionInterna:
        try:
            return _interna(
                gestor.responder(objecion_id, revisor, datos.resultado, datos.respuesta)
            )
        except ErrorObjecion as exc:
            raise _http(exc) from exc

    return router
