import copy
from pathlib import Path

import pytest

from transparencia_kit.archivo import cargar_ficha
from transparencia_kit.exigencias import estado_exigencias, verificar_informacion_adicional
from transparencia_kit.ficha import Ficha
from transparencia_kit.impacto import leer_resumen

CARPETA_BENEFICIOS = Path(__file__).parents[1] / "examples" / "beneficios"
EJEMPLO_BENEFICIOS = CARPETA_BENEFICIOS / "algorithm-card.yaml"


@pytest.fixture
def datos() -> dict:
    """Ficha de mayor exigencia COMPLETA (copia del ejemplo de beneficios, como diccionario).

    El ejemplo trae el resumen del análisis de impacto en ``impact-assessment.md``; aquí se
    añade a la ficha para probar las exigencias sin depender de ese archivo.
    """
    ficha = cargar_ficha(EJEMPLO_BENEFICIOS)
    datos = copy.deepcopy(ficha.model_dump(mode="json", exclude_none=True))
    datos["informacion_adicional"]["resumen_analisis_impacto"] = "Resumen de hallazgos."
    return datos


def verificar(datos: dict) -> list[str]:
    return verificar_informacion_adicional(Ficha.desde_diccionario(datos))


def test_el_ejemplo_de_beneficios_esta_completo():
    resumen = leer_resumen(CARPETA_BENEFICIOS / "impact-assessment.md")

    assert verificar_informacion_adicional(cargar_ficha(EJEMPLO_BENEFICIOS), resumen) == []


def test_sin_el_resumen_del_archivo_el_ejemplo_de_beneficios_incumple_el_literal_c():
    (error,) = verificar_informacion_adicional(cargar_ficha(EJEMPLO_BENEFICIOS))

    assert error.startswith("[D007-ART13-C]")


def test_el_resumen_del_analisis_de_impacto_puede_venir_del_archivo(datos):
    del datos["informacion_adicional"]["resumen_analisis_impacto"]
    ficha = Ficha.desde_diccionario(datos)

    assert verificar_informacion_adicional(ficha) != []
    assert verificar_informacion_adicional(ficha, "Hallazgos del análisis.") == []


def test_el_resumen_del_archivo_tiene_prioridad_sobre_el_de_la_ficha(datos):
    ficha = Ficha.desde_diccionario(datos)

    estados = estado_exigencias(ficha, "Resumen del archivo")

    assert all(e.cumplida for e in estados)


def test_ficha_completa_cumple_las_seis_exigencias_y_el_paragrafo_2(datos):
    estados = estado_exigencias(Ficha.desde_diccionario(datos))

    assert [e.exigencia.id for e in estados] == [
        "D007-ART13-A",
        "D007-ART13-B",
        "D007-ART13-C",
        "D007-ART13-D",
        "D007-ART13-E",
        "D007-ART13-F",
        "D007-ART13-P2",
    ]
    assert all(e.cumplida for e in estados)


def test_mayor_exigencia_sin_analisis_de_impacto_falla(datos):
    # Prueba del paso 2.3 del plan.
    del datos["informacion_adicional"]["resumen_analisis_impacto"]

    errores = verificar(datos)

    assert len(errores) == 1
    assert errores[0].startswith(
        "[D007-ART13-C] Falta información sobre el análisis de impacto algorítmico"
    )
    assert "«informacion_adicional.resumen_analisis_impacto»" in errores[0]


@pytest.mark.parametrize(
    ("campo", "requisito"),
    [
        ("criterios_decision", "D007-ART13-A"),
        ("explicacion_uso", "D007-ART13-B"),
        ("resumen_analisis_impacto", "D007-ART13-C"),
        ("medidas_mitigacion", "D007-ART13-D"),
        ("resultados_objeciones", "D007-ART13-E"),
        ("entrenamiento", "D007-ART13-F"),
    ],
)
def test_cada_elemento_faltante_se_reporta_con_su_requisito(datos, campo, requisito):
    del datos["informacion_adicional"][campo]

    errores = verificar(datos)

    assert len(errores) == 1
    assert errores[0].startswith(f"[{requisito}]")
    assert f"informacion_adicional.{campo}" in errores[0]


def test_sin_seccion_de_informacion_adicional_faltan_los_seis_elementos(datos):
    del datos["informacion_adicional"]

    errores = verificar(datos)

    assert [e[:14] for e in errores] == [f"[D007-ART13-{x}]" for x in "ABCDEF"]


def test_el_literal_e_solo_pide_los_resultados_porque_el_resto_esta_en_el_art_12(datos):
    del datos["informacion_adicional"]["resultados_objeciones"]

    (error,) = verificar(datos)

    assert error.startswith("[D007-ART13-E]")
    assert "«informacion_adicional.resultados_objeciones»" in error
    assert "campos del art. 12 de la ficha" in error
    for dato_del_art_12 in ("plazos", "canales", "autoridades"):
        assert f"informacion_adicional.{dato_del_art_12}" not in error


def test_entrenamiento_sin_responder_si_usa_modelos_entrenados(datos):
    datos["informacion_adicional"]["entrenamiento"] = {}

    (error,) = verificar(datos)

    assert error.startswith("[D007-ART13-F]")
    assert "entrenamiento.usa_modelos_entrenados" in error


def test_entrenamiento_con_modelos_exige_tipo_origen_y_medidas(datos):
    datos["informacion_adicional"]["entrenamiento"] = {"usa_modelos_entrenados": True}

    (error,) = verificar(datos)

    for campo in ("tipos_de_datos", "origen", "medidas_sesgos"):
        assert f"entrenamiento.{campo}" in error


def test_sin_modelos_entrenados_no_se_exige_mas_sobre_entrenamiento(datos):
    datos["informacion_adicional"]["entrenamiento"] = {"usa_modelos_entrenados": False}

    assert verificar(datos) == []


def test_acciones_afirmativas_sin_justificacion_falla(datos):
    del datos["informacion_adicional"]["justificacion_acciones_afirmativas"]

    (error,) = verificar(datos)

    assert error.startswith("[D007-ART13-P2]")
    assert "justificacion_acciones_afirmativas" in error


@pytest.mark.parametrize("valor", [False, None])
def test_sin_acciones_afirmativas_no_se_exige_justificacion(datos, valor):
    info = datos["informacion_adicional"]
    del info["justificacion_acciones_afirmativas"]
    if valor is None:
        del info["usa_acciones_afirmativas"]
    else:
        info["usa_acciones_afirmativas"] = valor

    estados = estado_exigencias(Ficha.desde_diccionario(datos))

    assert verificar(datos) == []
    assert "D007-ART13-P2" not in [e.exigencia.id for e in estados]


def test_sistema_sin_clasificar_no_exige_informacion_adicional(datos):
    del datos["clasificacion"]
    del datos["informacion_adicional"]

    assert verificar(datos) == []


def test_sistema_cubierto_pero_no_de_mayor_exigencia_no_exige_informacion_adicional(datos):
    datos["clasificacion"] = {"criterios_alcance": ["usa_ia"], "categorias_mayor_exigencia": []}
    del datos["informacion_adicional"]

    assert verificar(datos) == []


def test_el_estado_distingue_cumplidas_de_incumplidas(datos):
    del datos["informacion_adicional"]["medidas_mitigacion"]

    estados = {e.exigencia.id: e for e in estado_exigencias(Ficha.desde_diccionario(datos))}

    assert estados["D007-ART13-D"].cumplida is False
    assert estados["D007-ART13-D"].faltantes == ("informacion_adicional.medidas_mitigacion",)
    assert estados["D007-ART13-A"].cumplida is True
    assert estados["D007-ART13-A"].faltantes == ()
