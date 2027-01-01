"""Objeciones y solicitudes de revisión humana de decisiones automatizadas (D007-ART12).

Flujo: **decisión → objeción → revisión → respuesta**.

1. Una decisión queda registrada en la :class:`~transparencia_kit.sdk.bitacora.Bitacora`.
2. La persona afectada presenta una objeción citando el ID de la decisión
   (:meth:`GestorObjeciones.presentar`). Se le asigna un ID, el estado ``recibida`` y la fecha
   límite de respuesta.
3. Un **revisor humano** inicia la revisión (``en_revision``) y responde con un resultado
   (``confirmada``, ``corregida`` o ``nueva_evaluacion``) y una explicación (``resuelta``).

Plazo: el art. 12 exige publicar el plazo de respuesta de fondo pero no fija su duración; la
entidad lo indica en ``plazo_respuesta_dias_habiles`` (debe coincidir con el
``plazo_respuesta_objeciones`` de su ficha). Los días hábiles son de lunes a viernes; los festivos
se pasan en ``festivos`` (cualquier objeto que soporte ``fecha in festivos``, por ejemplo
``holidays.Colombia()``). **Sin la lista de festivos el plazo se calcula sin descontarlos.**

Ejemplo::

    >>> gestor = GestorObjeciones(bitacora, plazo_respuesta_dias_habiles=15)
    >>> objecion = gestor.presentar(decision_id, "El puntaje no refleja mi ingreso", "a@b.co")
    >>> gestor.responder(objecion.id, "Ana Pérez", ResultadoRevision.CORREGIDA, "Se corrigió.")
"""

from __future__ import annotations

import sqlite3
import threading
import uuid
from collections.abc import Callable, Container
from dataclasses import dataclass, replace
from datetime import date, timedelta
from enum import StrEnum
from pathlib import Path

from pydantic import TypeAdapter, ValidationError

from transparencia_kit.ficha import Contacto
from transparencia_kit.sdk.bitacora import Bitacora

REQUISITO_OBJECIONES = "D007-ART12"
_CONTACTO = TypeAdapter(Contacto)


class EstadoObjecion(StrEnum):
    RECIBIDA = "recibida"
    EN_REVISION = "en_revision"
    RESUELTA = "resuelta"


class ResultadoRevision(StrEnum):
    """Resultados posibles de la revisión (publicados en ``resultados_objeciones`` de la ficha)."""

    CONFIRMADA = "confirmada"
    CORREGIDA = "corregida"
    NUEVA_EVALUACION = "nueva_evaluacion"


class ErrorObjecion(ValueError):
    """Error al gestionar una objeción. Los mensajes están en español y citan D007-ART12."""


class DecisionNoEncontrada(ErrorObjecion):
    """El ID de decisión no existe en la bitácora."""


class ObjecionNoEncontrada(ErrorObjecion):
    """El ID de objeción no existe."""


class TransicionInvalida(ErrorObjecion):
    """La acción no corresponde al estado actual de la objeción."""


class DatoInvalido(ErrorObjecion):
    """Falta un dato o no tiene el formato esperado."""


@dataclass(frozen=True)
class Objecion:
    id: str
    decision_id: str
    motivo: str
    contacto: str
    estado: EstadoObjecion
    fecha_presentacion: date
    fecha_limite: date
    revisor: str | None = None
    resultado: ResultadoRevision | None = None
    respuesta: str | None = None
    fecha_respuesta: date | None = None

    def vencida(self, hoy: date) -> bool:
        """``True`` si sigue sin resolverse y ya pasó la fecha límite."""
        return self.estado is not EstadoObjecion.RESUELTA and hoy > self.fecha_limite


def sumar_dias_habiles(desde: date, dias: int, festivos: Container[date] = ()) -> date:
    """Fecha en que se cumplen ``dias`` días hábiles (lunes a viernes, sin festivos) después de
    ``desde``. El día de ``desde`` no cuenta."""
    fecha = desde
    restantes = dias
    while restantes > 0:
        fecha += timedelta(days=1)
        if fecha.weekday() < 5 and fecha not in festivos:
            restantes -= 1
    return fecha


_COLUMNAS = (
    "id, decision_id, motivo, contacto, estado, fecha_presentacion, fecha_limite, "
    "revisor, resultado, respuesta, fecha_respuesta"
)


def _fecha(texto: str | None) -> date | None:
    return date.fromisoformat(texto) if texto else None


def _desde_fila(fila: tuple) -> Objecion:
    return Objecion(
        id=fila[0],
        decision_id=fila[1],
        motivo=fila[2],
        contacto=fila[3],
        estado=EstadoObjecion(fila[4]),
        fecha_presentacion=date.fromisoformat(fila[5]),
        fecha_limite=date.fromisoformat(fila[6]),
        revisor=fila[7],
        resultado=ResultadoRevision(fila[8]) if fila[8] else None,
        respuesta=fila[9],
        fecha_respuesta=_fecha(fila[10]),
    )


class RepositorioObjeciones:
    """Almacén de objeciones en SQLite (``":memory:"`` por defecto: se pierde al cerrar)."""

    def __init__(self, ruta: str | Path = ":memory:") -> None:
        self._lock = threading.RLock()
        try:
            self._con = sqlite3.connect(str(ruta), check_same_thread=False)
            with self._lock, self._con:
                self._con.execute(
                    "CREATE TABLE IF NOT EXISTS objeciones ("
                    "id TEXT PRIMARY KEY, decision_id TEXT NOT NULL, motivo TEXT NOT NULL, "
                    "contacto TEXT NOT NULL, estado TEXT NOT NULL, "
                    "fecha_presentacion TEXT NOT NULL, fecha_limite TEXT NOT NULL, "
                    "revisor TEXT, resultado TEXT, respuesta TEXT, fecha_respuesta TEXT)"
                )
        except sqlite3.Error as exc:
            raise ErrorObjecion(
                f"[{REQUISITO_OBJECIONES}] No se pudo abrir el almacén de objeciones «{ruta}»: "
                f"{exc}"
            ) from exc

    def guardar(self, objecion: Objecion) -> None:
        valores = (
            objecion.id,
            objecion.decision_id,
            objecion.motivo,
            objecion.contacto,
            objecion.estado.value,
            objecion.fecha_presentacion.isoformat(),
            objecion.fecha_limite.isoformat(),
            objecion.revisor,
            objecion.resultado.value if objecion.resultado else None,
            objecion.respuesta,
            objecion.fecha_respuesta.isoformat() if objecion.fecha_respuesta else None,
        )
        try:
            with self._lock, self._con:
                self._con.execute(
                    f"INSERT OR REPLACE INTO objeciones ({_COLUMNAS}) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    valores,
                )
        except sqlite3.Error as exc:
            raise ErrorObjecion(
                f"[{REQUISITO_OBJECIONES}] No se pudo guardar la objeción: {exc}"
            ) from exc

    def obtener(self, objecion_id: str) -> Objecion | None:
        with self._lock:
            fila = self._con.execute(
                f"SELECT {_COLUMNAS} FROM objeciones WHERE id = ?", (objecion_id,)
            ).fetchone()
        return _desde_fila(fila) if fila else None

    def listar(self, *, sin_resolver: bool = False) -> list[Objecion]:
        consulta = f"SELECT {_COLUMNAS} FROM objeciones"
        if sin_resolver:
            consulta += f" WHERE estado != '{EstadoObjecion.RESUELTA.value}'"
        with self._lock:
            filas = self._con.execute(consulta + " ORDER BY fecha_presentacion, id").fetchall()
        return [_desde_fila(f) for f in filas]

    def cerrar(self) -> None:
        with self._lock:
            self._con.close()


def _texto_obligatorio(nombre: str, valor: str | None) -> str:
    if not isinstance(valor, str) or not valor.strip():
        raise DatoInvalido(f"[{REQUISITO_OBJECIONES}] «{nombre}» es obligatorio.")
    return valor.strip()


class GestorObjeciones:
    """Gestiona el ciclo de vida de las objeciones sobre decisiones de una bitácora."""

    def __init__(
        self,
        bitacora: Bitacora,
        plazo_respuesta_dias_habiles: int,
        *,
        repositorio: RepositorioObjeciones | None = None,
        festivos: Container[date] = (),
        reloj: Callable[[], date] = date.today,
    ) -> None:
        if isinstance(plazo_respuesta_dias_habiles, bool) or not isinstance(
            plazo_respuesta_dias_habiles, int
        ) or plazo_respuesta_dias_habiles < 1:
            raise DatoInvalido(
                f"[{REQUISITO_OBJECIONES}] «plazo_respuesta_dias_habiles» debe ser un número "
                "entero de días hábiles mayor que cero (el mismo plazo que publica la ficha)."
            )
        self._bitacora = bitacora
        self._plazo = plazo_respuesta_dias_habiles
        self._repositorio = repositorio or RepositorioObjeciones()
        self._festivos = festivos
        self._reloj = reloj

    def presentar(self, decision_id: str, motivo: str, contacto: str) -> Objecion:
        """Registra una objeción sobre una decisión. Fija el estado ``recibida`` y el plazo."""
        decision_id = _texto_obligatorio("decision_id", decision_id)
        motivo = _texto_obligatorio("motivo", motivo)
        contacto = _texto_obligatorio("contacto", contacto)
        try:
            contacto = _CONTACTO.validate_python(contacto)
        except ValidationError as exc:
            raise DatoInvalido(
                f"[{REQUISITO_OBJECIONES}] «contacto» parece un correo electrónico pero no es "
                "válido (ejemplo: nombre@correo.co)."
            ) from exc
        if self._bitacora.obtener(decision_id) is None:
            raise DecisionNoEncontrada(
                f"[{REQUISITO_OBJECIONES}] No existe una decisión con el ID «{decision_id}». "
                "Verifique el ID que recibió junto con la decisión."
            )
        hoy = self._reloj()
        objecion = Objecion(
            id=str(uuid.uuid4()),
            decision_id=decision_id,
            motivo=motivo,
            contacto=contacto,
            estado=EstadoObjecion.RECIBIDA,
            fecha_presentacion=hoy,
            fecha_limite=sumar_dias_habiles(hoy, self._plazo, self._festivos),
        )
        self._repositorio.guardar(objecion)
        return objecion

    def consultar(self, objecion_id: str) -> Objecion:
        objecion = self._repositorio.obtener(objecion_id)
        if objecion is None:
            raise ObjecionNoEncontrada(
                f"[{REQUISITO_OBJECIONES}] No existe una objeción con el ID «{objecion_id}»."
            )
        return objecion

    def iniciar_revision(self, objecion_id: str, revisor: str) -> Objecion:
        """Un revisor humano toma la objeción (``recibida`` → ``en_revision``)."""
        revisor = _texto_obligatorio("revisor", revisor)
        objecion = self.consultar(objecion_id)
        if objecion.estado is not EstadoObjecion.RECIBIDA:
            raise TransicionInvalida(
                f"[{REQUISITO_OBJECIONES}] La revisión solo puede iniciarse sobre una objeción "
                f"recibida; esta está «{objecion.estado.value}»."
            )
        actualizada = replace(objecion, estado=EstadoObjecion.EN_REVISION, revisor=revisor)
        self._repositorio.guardar(actualizada)
        return actualizada

    def responder(
        self,
        objecion_id: str,
        revisor: str,
        resultado: ResultadoRevision | str,
        respuesta: str,
    ) -> Objecion:
        """El revisor humano cierra la objeción con un resultado y una explicación."""
        revisor = _texto_obligatorio("revisor", revisor)
        respuesta = _texto_obligatorio("respuesta", respuesta)
        try:
            resultado = ResultadoRevision(resultado)
        except ValueError as exc:
            permitidos = ", ".join(r.value for r in ResultadoRevision)
            raise DatoInvalido(
                f"[{REQUISITO_OBJECIONES}] «resultado» debe ser uno de: {permitidos}."
            ) from exc
        objecion = self.consultar(objecion_id)
        if objecion.estado is EstadoObjecion.RESUELTA:
            raise TransicionInvalida(
                f"[{REQUISITO_OBJECIONES}] La objeción ya fue resuelta y no puede modificarse."
            )
        actualizada = replace(
            objecion,
            estado=EstadoObjecion.RESUELTA,
            revisor=revisor,
            resultado=resultado,
            respuesta=respuesta,
            fecha_respuesta=self._reloj(),
        )
        self._repositorio.guardar(actualizada)
        return actualizada

    def sin_resolver(self) -> list[Objecion]:
        """Objeciones recibidas o en revisión."""
        return self._repositorio.listar(sin_resolver=True)

    def vencidas(self) -> list[Objecion]:
        """Objeciones sin resolver cuyo plazo de respuesta ya pasó."""
        hoy = self._reloj()
        return [o for o in self.sin_resolver() if o.vencida(hoy)]
