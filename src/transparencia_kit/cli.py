"""Interfaz de línea de comandos `tk`.

Comandos:
    tk init [RUTA]       Crea una ficha algorítmica con preguntas interactivas.
    tk classify [RUTA]   Clasifica el sistema (arts. 6 y 13) y guarda el resultado en la ficha.
    tk validate [RUTA]   Valida la ficha según su nivel. Código de salida 0 si es válida, 1 si no.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Annotated, Any

import typer

from transparencia_kit import __version__
from transparencia_kit.archivo import (
    NOMBRE_ARCHIVO,
    ArchivoFichaError,
    cargar_ficha,
    guardar_ficha,
)
from transparencia_kit.clasificador import (
    CATEGORIAS,
    CRITERIOS,
    evaluar_alcance,
    evaluar_mayor_exigencia,
)
from transparencia_kit.exigencias import estado_exigencias
from transparencia_kit.ficha import (
    ESTADOS_FINALES,
    REQUISITO_FICHA,
    Clasificacion,
    EstadoSistema,
    Ficha,
    FichaInvalidaError,
)
from transparencia_kit.impacto import crear_plantilla, leer_resumen
from transparencia_kit.publicacion import publicar
from transparencia_kit.validacion import (
    ResultadoValidacion,
    resolver_ruta,
    ruta_analisis,
    validar_proyecto,
)

app = typer.Typer(
    help="transparencia-kit: documente y valide la transparencia algorítmica "
    "(Directiva Conjunta 007 de 2025). Ayuda a documentar; no certifica cumplimiento legal.",
    no_args_is_help=True,
    add_completion=False,
)

_TEXTOS = {
    "nombre": "Nombre del sistema algorítmico",
    "objetivo": "Objetivo: ¿para qué existe el sistema?",
    "funcion": "Función: ¿en qué trámite, programa o proceso interviene y qué papel cumple?",
    "desarrollador": "Desarrollador: escriba «interno» si lo desarrolló la propia entidad, "
    "o el nombre del proveedor",
    "contacto_objeciones": "Contacto para objeciones (correo o medio de contacto institucional)",
    "plazo_objeciones": "Plazo para presentar objeciones (por ejemplo: 5 días hábiles)",
    "contacto_informacion": "Contacto para más información (correo o medio institucional)",
    "motivo_estado": "Motivo de la suspensión o descontinuación",
}
_ORDEN = [
    "nombre",
    "objetivo",
    "funcion",
    "estado",
    "fecha_estimada_implementacion",
    "motivo_estado",
    "fecha_decision_estado",
    "usa_datos_personales",
    "tipos_de_datos",
    "desarrollador",
    "contacto_objeciones",
    "plazo_objeciones",
    "contacto_informacion",
    "version",
    "fecha_actualizacion",
]
# Campos que solo se preguntan según el estado del sistema (art. 9 literal d y art. 10).
_CONDICIONALES = {
    "fecha_estimada_implementacion": lambda r: r["estado"] == EstadoSistema.DESARROLLO,
    "motivo_estado": lambda r: r["estado"] in ESTADOS_FINALES,
    "fecha_decision_estado": lambda r: r["estado"] in ESTADOS_FINALES,
}
_ESTADOS = [e.value for e in EstadoSistema]
_SI = {"s", "si", "sí", "y", "yes"}
_NO = {"n", "no"}


def _version(mostrar: bool) -> None:
    if mostrar:
        typer.echo(f"transparencia-kit {__version__}")
        raise typer.Exit


@app.callback()
def principal(
    version: Annotated[
        bool,
        typer.Option("--version", callback=_version, is_eager=True, help="Muestra la versión."),
    ] = False,
) -> None:
    """Punto de entrada del grupo de comandos."""


def _a_booleano(texto: str) -> bool:
    valor = texto.strip().lower()
    if valor in _SI:
        return True
    if valor in _NO:
        return False
    raise typer.BadParameter("responda «s» (sí) o «n» (no)")


def _preguntar_si_no(pregunta: str) -> bool:
    return typer.prompt(f"{pregunta} [s/n]", value_proc=_a_booleano)


def _validar_estado(texto: str) -> str:
    valor = texto.strip()
    if valor not in _ESTADOS:
        raise typer.BadParameter(f"elija uno de: {', '.join(_ESTADOS)}")
    return valor


def _preguntar(campo: str, respuestas: dict[str, Any]) -> Any:
    if campo == "estado":
        return typer.prompt(
            f"Estado del sistema ({', '.join(_ESTADOS)})", value_proc=_validar_estado
        )
    if campo == "usa_datos_personales":
        return _preguntar_si_no("¿El sistema usa datos personales?")
    if campo == "tipos_de_datos":
        texto = typer.prompt(
            "Tipos de datos que usa el sistema, separados por comas (por ejemplo: texto, "
            "imágenes, registros transaccionales, datos de localización)"
        )
        return [t.strip() for t in texto.split(",") if t.strip()]
    if campo == "fecha_estimada_implementacion":
        return typer.prompt("Fecha estimada de paso a implementación (AAAA-MM-DD)")
    if campo == "fecha_decision_estado":
        return typer.prompt("Fecha en que se decidió la suspensión o descontinuación (AAAA-MM-DD)")
    if campo == "version":
        return typer.prompt("Versión de la ficha (MAYOR.MENOR.PARCHE)", default="0.1.0")
    if campo == "fecha_actualizacion":
        return typer.prompt("Fecha de actualización (AAAA-MM-DD)", default=date.today().isoformat())
    return typer.prompt(_TEXTOS[campo])


def _interrogar() -> Ficha:
    respuestas: dict[str, Any] = {}
    for campo in _ORDEN:
        if campo in _CONDICIONALES and not _CONDICIONALES[campo](respuestas):
            continue
        respuestas[campo] = _preguntar(campo, respuestas)
    while True:
        try:
            return Ficha.desde_diccionario(respuestas)
        except FichaInvalidaError as exc:
            typer.echo("\nHay datos por corregir:", err=True)
            for error in exc.errores:
                typer.echo(f"  - {error}", err=True)
            for campo in dict.fromkeys(exc.campos):
                respuestas[campo] = _preguntar(campo, respuestas)


def _cargar_o_salir(destino: Path) -> Ficha:
    try:
        return cargar_ficha(destino)
    except (FichaInvalidaError, ArchivoFichaError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc


@app.command()
def init(
    ruta: Annotated[
        Path, typer.Argument(help="Archivo (o carpeta) donde guardar la ficha.")
    ] = Path(NOMBRE_ARCHIVO),
    forzar: Annotated[bool, typer.Option("--forzar", help="Sobrescribe si ya existe.")] = False,
) -> None:
    """Crea una ficha algorítmica respondiendo unas preguntas."""
    destino = resolver_ruta(ruta)
    if destino.exists() and not forzar:
        typer.echo(
            f"Ya existe «{destino}». Use --forzar para sobrescribirla o elija otra ruta.",
            err=True,
        )
        raise typer.Exit(1)

    typer.echo("Vamos a crear la ficha algorítmica (art. 9). Responda en lenguaje sencillo.\n")
    ficha = _interrogar()
    try:
        guardar_ficha(ficha, destino)
    except ArchivoFichaError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc
    typer.echo(f"\nFicha creada en «{destino}».")
    typer.echo(f"Siguiente paso: tk classify {destino}")


def _clasificar() -> tuple[Clasificacion, str]:
    """Hace las preguntas de los arts. 6 y 13. Devuelve la clasificación y su explicación."""
    typer.echo("Paso 1 de 2. Alcance (art. 6). Responda s (sí) o n (no).\n")
    respuestas_alcance = {c.clave.value: _preguntar_si_no(c.pregunta) for c in CRITERIOS}
    alcance = evaluar_alcance(**respuestas_alcance)
    if not alcance.cubierto:
        sin_clasificar = Clasificacion(criterios_alcance=[], categorias_mayor_exigencia=[])
        return sin_clasificar, alcance.explicacion

    typer.echo("\nPaso 2 de 2. Mayor exigencia (art. 13): ¿para qué se usa el sistema?\n")
    respuestas_exigencia = {c.clave.value: _preguntar_si_no(c.pregunta) for c in CATEGORIAS}
    exigencia = evaluar_mayor_exigencia(**respuestas_exigencia)
    clasificacion = Clasificacion(
        criterios_alcance=[c.clave for c in alcance.criterios],
        categorias_mayor_exigencia=[c.clave for c in exigencia.categorias],
    )
    return clasificacion, f"{alcance.explicacion}\n{exigencia.explicacion}"


def _mostrar_documentos_requeridos(ficha: Ficha, destino: Path) -> None:
    clasificacion = ficha.clasificacion
    if clasificacion is None or not clasificacion.esta_cubierto:
        return
    if not clasificacion.es_mayor_exigencia:
        typer.echo("\nDocumentos requeridos: la ficha algorítmica (art. 9).")
        typer.echo(f"Siguiente paso: tk validate {destino}")
        return

    try:
        resumen = leer_resumen(ruta_analisis(destino))
    except ArchivoFichaError:
        resumen = None  # `tk validate` informará el problema con el archivo

    typer.echo("\nDocumentos requeridos: la ficha algorítmica (art. 9) y, además, publicar:")
    estados = estado_exigencias(ficha, resumen)
    for estado in estados:
        marca = "x" if estado.cumplida else " "
        typer.echo(f"  [{marca}] {estado.exigencia.id}: {estado.exigencia.titulo}")
        for campo in estado.faltantes:
            typer.echo(f"        falta: {campo}")
    if any(e.exigencia.id == "D007-ART13-C" and not e.cumplida for e in estados):
        typer.echo(
            f"\nPara el análisis de impacto (D007-ART13-C, art. 14) puede crear una plantilla "
            f"con: tk impact init {destino}"
        )
    typer.echo(
        "\nSi el sistema usa mecanismos de acción afirmativa, debe justificarlos "
        "(D007-ART13-P2): indique usa_acciones_afirmativas: true en informacion_adicional."
    )
    typer.echo(f"\nComplete los campos que faltan y ejecute: tk validate {destino}")


@app.command()
def classify(
    ruta: Annotated[
        Path, typer.Argument(help="Archivo (o carpeta) con la ficha a clasificar.")
    ] = Path(NOMBRE_ARCHIVO),
) -> None:
    """Clasifica el sistema (¿está cubierto? ¿es de mayor exigencia?) y lo guarda en la ficha."""
    destino = resolver_ruta(ruta)
    ficha = _cargar_o_salir(destino)

    clasificacion, explicacion = _clasificar()
    ficha = ficha.model_copy(update={"clasificacion": clasificacion})
    try:
        guardar_ficha(ficha, destino)
    except ArchivoFichaError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc

    typer.echo(f"\n{explicacion}")
    typer.echo(f"Clasificación guardada en «{destino}».")
    _mostrar_documentos_requeridos(ficha, destino)


def _validar_o_salir(ruta: Path) -> ResultadoValidacion:
    """Valida el proyecto; si hay pendientes, los muestra y sale con código 1."""
    try:
        resultado = validar_proyecto(ruta)
    except (FichaInvalidaError, ArchivoFichaError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc

    if resultado.faltantes_art13:
        typer.echo(
            f"La ficha «{resultado.ruta}» cumple {REQUISITO_FICHA}, pero está incompleta para "
            "un sistema de mayor exigencia (art. 13):",
            err=True,
        )
        for mensaje in resultado.faltantes_art13:
            typer.echo(f"  - {mensaje}", err=True)
    if resultado.problemas_impacto:
        typer.echo(
            f"\nEl análisis de impacto «{ruta_analisis(resultado.ruta)}» está incompleto "
            "(art. 14):",
            err=True,
        )
        for mensaje in resultado.problemas_impacto:
            typer.echo(f"  - {mensaje}", err=True)
    if not resultado.ok:
        raise typer.Exit(1)
    return resultado


@app.command()
def validate(
    ruta: Annotated[
        Path, typer.Argument(help="Archivo (o carpeta) con la ficha a validar.")
    ] = Path(NOMBRE_ARCHIVO),
) -> None:
    """Valida la ficha y su análisis de impacto. Sale con 0 si es válida y con 1 si no."""
    resultado = _validar_o_salir(ruta)

    if resultado.es_mayor_exigencia:
        typer.echo(
            f"OK: la ficha «{resultado.ruta}» cumple {REQUISITO_FICHA} y la información "
            "adicional de mayor exigencia (D007-ART13)."
        )
        return

    typer.echo(f"OK: la ficha «{resultado.ruta}» cumple {REQUISITO_FICHA}.")
    if not resultado.esta_clasificada:
        typer.echo(
            "Aviso: el sistema aún no está clasificado. Ejecute «tk classify» para saber si "
            "aplican las exigencias adicionales del artículo 13.",
            err=True,
        )


@app.command()
def publish(
    ruta: Annotated[
        Path, typer.Argument(help="Archivo (o carpeta) con la ficha a publicar.")
    ] = Path(NOMBRE_ARCHIVO),
    salida: Annotated[
        Path | None,
        typer.Option("--salida", help="Carpeta de salida. Por defecto, «public» junto a la ficha."),
    ] = None,
) -> None:
    """Genera la página pública (index.html) y los datos abiertos (ficha.json).

    Solo publica fichas que pasan «tk validate»: una página con información faltante sería
    engañosa.
    """
    resultado = _validar_o_salir(ruta)
    carpeta = salida if salida is not None else resultado.ruta.parent / "public"
    try:
        escritos = publicar(resultado.ficha, carpeta, resultado.resumen_impacto)
    except ArchivoFichaError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc

    typer.echo("Publicación generada:")
    for archivo in escritos:
        typer.echo(f"  - {archivo}")
    typer.echo(f"\nSuba la carpeta «{carpeta}» al sitio web oficial de la entidad (art. 9).")
    if not resultado.esta_clasificada:
        typer.echo(
            "Aviso: el sistema aún no está clasificado. Ejecute «tk classify» para saber si "
            "debe publicar información adicional (art. 13).",
            err=True,
        )


impact_app = typer.Typer(
    help="Análisis de impacto algorítmico (arts. 13 y 14).", no_args_is_help=True
)
app.add_typer(impact_app, name="impact")


@impact_app.command("init")
def impact_init(
    ruta: Annotated[
        Path, typer.Argument(help="Archivo (o carpeta) con la ficha del sistema.")
    ] = Path(NOMBRE_ARCHIVO),
    forzar: Annotated[bool, typer.Option("--forzar", help="Sobrescribe si ya existe.")] = False,
) -> None:
    """Crea impact-assessment.md, la plantilla del análisis de impacto, junto a la ficha."""
    destino = resolver_ruta(ruta)
    ficha = _cargar_o_salir(destino)
    analisis = ruta_analisis(destino)
    if analisis.exists() and not forzar:
        typer.echo(
            f"Ya existe «{analisis}». Use --forzar para sobrescribirla o edite el archivo.",
            err=True,
        )
        raise typer.Exit(1)
    try:
        crear_plantilla(analisis, ficha.nombre)
    except ArchivoFichaError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc
    typer.echo(f"Plantilla creada en «{analisis}».")
    typer.echo(
        "Complete cada sección y, sobre todo, «Resumen publicable»: es lo único que se "
        "publica en la página pública."
    )
    typer.echo(f"Luego ejecute: tk validate {destino}")
