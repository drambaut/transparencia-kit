from itertools import product

import pytest

from transparencia_kit.clasificador import (
    CATEGORIAS,
    CRITERIOS,
    evaluar_alcance,
    evaluar_mayor_exigencia,
)

# Tabla de casos del paso 2.1. Cada fila describe el perfil de un sistema (respuestas a las
# tres preguntas del art. 6), el resultado esperado y los criterios que lo activan.
CASOS = [
    pytest.param(
        dict(usa_ia=True, es_sda=False, rastrea_individuos=False),
        True,
        ["D007-ART6-C1"],
        id="chatbot-con-IA",
    ),
    pytest.param(
        dict(usa_ia=False, es_sda=False, rastrea_individuos=False),
        False,
        [],
        id="portal-de-datos-abiertos",
    ),
    pytest.param(
        dict(usa_ia=False, es_sda=False, rastrea_individuos=False),
        False,
        [],
        id="sistema-de-pagos-sin-IA-ni-decisiones-automatizadas",
    ),
    pytest.param(
        dict(usa_ia=False, es_sda=False, rastrea_individuos=True),
        True,
        ["D007-ART6-C3"],
        id="app-de-rastreo-por-proximidad",
    ),
    pytest.param(
        dict(usa_ia=False, es_sda=True, rastrea_individuos=False),
        True,
        ["D007-ART6-C2"],
        id="sistema-de-decisiones-automatizadas-sin-IA",
    ),
    pytest.param(
        dict(usa_ia=True, es_sda=True, rastrea_individuos=True),
        True,
        ["D007-ART6-C1", "D007-ART6-C2", "D007-ART6-C3"],
        id="cumple-los-tres-criterios",
    ),
]


@pytest.mark.parametrize(("respuestas", "cubierto", "ids"), CASOS)
def test_tabla_de_casos(respuestas, cubierto, ids):
    resultado = evaluar_alcance(**respuestas)

    assert resultado.cubierto is cubierto
    assert [c.id for c in resultado.criterios] == ids


@pytest.mark.parametrize("combinacion", list(product([False, True], repeat=3)))
def test_esta_cubierto_si_cumple_al_menos_un_criterio(combinacion):
    usa_ia, es_sda, rastrea = combinacion

    resultado = evaluar_alcance(usa_ia=usa_ia, es_sda=es_sda, rastrea_individuos=rastrea)

    assert resultado.cubierto is any(combinacion)
    assert len(resultado.criterios) == sum(combinacion)


def test_hay_tres_criterios_con_id_y_pregunta_propios():
    assert [c.id for c in CRITERIOS] == ["D007-ART6-C1", "D007-ART6-C2", "D007-ART6-C3"]
    assert len({c.clave for c in CRITERIOS}) == 3
    assert all(c.pregunta.startswith("¿") and "?" in c.pregunta for c in CRITERIOS)


def test_las_preguntas_siguen_el_texto_del_articulo():
    ia, sda, rastreo = CRITERIOS

    assert "inteligencia artificial" in ia.pregunta
    assert "infiere" in ia.pregunta  # definición de sistema de IA (art. 2, literal g)
    assert "asiste o sustituye el juicio" in sda.pregunta  # definición de SDA (literal f)
    assert "geolocalización" in rastreo.pregunta
    assert "rastreo por proximidad" in rastreo.pregunta


def test_la_pregunta_del_sda_incluye_las_exclusiones_del_art_2_literal_f():
    sda = CRITERIOS[1].pregunta

    assert "NO cuentan como SDA" in sda
    for exclusion in ("portales de datos abiertos", "estadísticas agregadas", "pago"):
        assert exclusion in sda


def test_las_claves_coinciden_con_los_argumentos_de_evaluar_alcance():
    respuestas = {c.clave: True for c in CRITERIOS}

    assert evaluar_alcance(**respuestas).cubierto is True


def test_explicacion_cuando_esta_cubierto():
    resultado = evaluar_alcance(usa_ia=True, es_sda=False, rastrea_individuos=True)

    texto = resultado.explicacion

    assert "está cubierto" in texto
    assert "D007-ART6-C1" in texto
    assert "D007-ART6-C3" in texto
    assert "D007-ART6-C2" not in texto


def test_explicacion_cuando_no_esta_cubierto_recomienda_revision_juridica():
    resultado = evaluar_alcance(usa_ia=False, es_sda=False, rastrea_individuos=False)

    texto = resultado.explicacion

    assert "no cumple ninguno de los tres criterios" in texto
    assert "asesoría jurídica" in texto


def test_exige_las_tres_respuestas():
    with pytest.raises(TypeError):
        evaluar_alcance(usa_ia=True)  # type: ignore[call-arg]


# ------------------------------------------------------------------- art. 13

NINGUNA = {c.clave.value: False for c in CATEGORIAS}

# Una fila por categoría del art. 13: (clave, ID del requisito, literal, texto que debe aparecer
# en la pregunta, tomado del artículo).
CATEGORIAS_ESPERADAS = [
    ("beneficios", "D007-ART13-I", "i", "asignación o denegación de beneficios, subsidios"),
    ("riesgos", "D007-ART13-II", "ii", "predecir riesgos asociados a conductas"),
    ("perfilamiento", "D007-ART13-III", "iii", "perfiles individuales o colectivos"),
    ("emociones", "D007-ART13-IV", "iv", "inferencia de emociones"),
    ("poblaciones_vulnerables", "D007-ART13-V", "v", "niñas, niños y adolescentes (NNA)"),
    ("diagnostico_salud", "D007-ART13-VI", "vi", "predecir o diagnosticar enfermedades"),
    ("salud_mental", "D007-ART13-VII", "vii", "enfermedades mentales"),
]


@pytest.mark.parametrize(("clave", "id_", "literal", "texto"), CATEGORIAS_ESPERADAS)
def test_cada_categoria_por_si_sola_es_de_mayor_exigencia(clave, id_, literal, texto):
    resultado = evaluar_mayor_exigencia(**{**NINGUNA, clave: True})

    assert resultado.mayor_exigencia is True
    assert [c.id for c in resultado.categorias] == [id_]
    assert resultado.categorias[0].literal == literal
    assert texto in resultado.categorias[0].pregunta


def test_sin_ninguna_categoria_no_es_de_mayor_exigencia():
    resultado = evaluar_mayor_exigencia(**NINGUNA)

    assert resultado.mayor_exigencia is False
    assert resultado.categorias == ()


def test_hay_siete_categorias_con_id_y_pregunta_propios():
    assert [c.clave.value for c in CATEGORIAS] == [fila[0] for fila in CATEGORIAS_ESPERADAS]
    assert [c.id for c in CATEGORIAS] == [fila[1] for fila in CATEGORIAS_ESPERADAS]
    assert all(c.pregunta.startswith("¿") and c.pregunta.endswith("?") for c in CATEGORIAS)


def test_varias_categorias_a_la_vez():
    resultado = evaluar_mayor_exigencia(**{**NINGUNA, "beneficios": True, "emociones": True})

    assert [c.clave.value for c in resultado.categorias] == ["beneficios", "emociones"]


def test_explicacion_de_mayor_exigencia_cita_las_categorias():
    resultado = evaluar_mayor_exigencia(**{**NINGUNA, "perfilamiento": True})

    assert "mayor exigencia (art. 13)" in resultado.explicacion
    assert "D007-ART13-III" in resultado.explicacion


def test_explicacion_cuando_no_es_de_mayor_exigencia():
    texto = evaluar_mayor_exigencia(**NINGUNA).explicacion

    assert "no es de mayor exigencia" in texto
    assert "art. 9" in texto
