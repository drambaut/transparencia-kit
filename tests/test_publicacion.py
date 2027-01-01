import json
import os
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, ValidationError

from transparencia_kit.archivo import ArchivoFichaError, cargar_ficha
from transparencia_kit.ficha import Clasificacion, EstadoSistema, InformacionAdicional
from transparencia_kit.impacto import leer_resumen
from transparencia_kit.publicacion import (
    NOMBRE_DATOS,
    NOMBRE_ESQUEMA,
    NOMBRE_PAGINA,
    descripcion_estado,
    enlace,
    fecha_larga,
    ficha_publica,
    generar_esquema,
    generar_html,
    generar_json,
    parrafos,
    publicar,
)

EJEMPLOS = Path(__file__).parents[1] / "examples"
SNAPSHOTS = Path(__file__).parent / "snapshots"


@pytest.fixture
def chatbot():
    return cargar_ficha(EJEMPLOS / "chatbot" / "algorithm-card.yaml")


@pytest.fixture
def beneficios():
    return cargar_ficha(EJEMPLOS / "beneficios" / "algorithm-card.yaml")


@pytest.fixture
def resumen_beneficios():
    return leer_resumen(EJEMPLOS / "beneficios" / "impact-assessment.md")


def comparar_con_instantanea(nombre: str, actual: str) -> None:
    """Compara con ``tests/snapshots/<nombre>``. Para regenerarlas tras un cambio intencional:
    ``UPDATE_SNAPSHOTS=1 pytest tests/test_publicacion.py`` y revisar el diff antes del commit."""
    archivo = SNAPSHOTS / nombre
    if os.environ.get("UPDATE_SNAPSHOTS") == "1":
        archivo.parent.mkdir(parents=True, exist_ok=True)
        archivo.write_text(actual, encoding="utf-8", newline="\n")
    assert actual == archivo.read_text(encoding="utf-8"), (
        f"La página generada cambió respecto de {archivo.name}. Si el cambio es intencional, "
        "regenere la instantánea con UPDATE_SNAPSHOTS=1."
    )


# ------------------------------------------------------------- instantáneas


def test_instantanea_del_html_del_chatbot(chatbot):
    comparar_con_instantanea("chatbot.index.html", generar_html(chatbot))


def test_instantanea_del_html_de_beneficios(beneficios, resumen_beneficios):
    comparar_con_instantanea("beneficios.index.html", generar_html(beneficios, resumen_beneficios))


def test_instantanea_del_json_de_beneficios(beneficios, resumen_beneficios):
    comparar_con_instantanea("beneficios.ficha.json", generar_json(beneficios, resumen_beneficios))


def test_el_html_es_determinista(beneficios, resumen_beneficios):
    assert generar_html(beneficios, resumen_beneficios) == generar_html(
        beneficios, resumen_beneficios
    )


# ------------------------------------------------------------------- JSON


def test_el_json_cumple_el_esquema(beneficios, resumen_beneficios):
    esquema = json.loads(generar_esquema())
    datos = json.loads(generar_json(beneficios, resumen_beneficios))

    Draft202012Validator.check_schema(esquema)
    Draft202012Validator(esquema).validate(datos)


def test_el_json_del_chatbot_cumple_el_esquema(chatbot):
    Draft202012Validator(json.loads(generar_esquema())).validate(json.loads(generar_json(chatbot)))


def test_un_json_incompleto_no_cumple_el_esquema(chatbot):
    datos = json.loads(generar_json(chatbot))
    del datos["nombre"]

    with pytest.raises(ValidationError):
        Draft202012Validator(json.loads(generar_esquema())).validate(datos)


def test_el_json_no_tiene_campos_vacios_y_conserva_las_tildes(chatbot):
    texto = generar_json(chatbot)

    assert "null" not in texto
    assert "Asistente virtual de trámites" in texto
    assert texto.endswith("}\n")


def test_el_json_incluye_el_resumen_del_analisis_de_impacto(beneficios, resumen_beneficios):
    datos = json.loads(generar_json(beneficios, resumen_beneficios))

    resumen = datos["informacion_adicional"]["resumen_analisis_impacto"]
    assert resumen.startswith("Antes de poner en marcha el sistema")


# --------------------------------------------------------- ficha publicada


def test_el_resumen_del_archivo_tiene_prioridad_sobre_el_de_la_ficha(beneficios):
    info = beneficios.informacion_adicional.model_copy(
        update={"resumen_analisis_impacto": "Resumen viejo de la ficha"}
    )
    ficha = beneficios.model_copy(update={"informacion_adicional": info})

    publica = ficha_publica(ficha, "Resumen del archivo")

    assert publica.informacion_adicional.resumen_analisis_impacto == "Resumen del archivo"


def test_sin_resumen_externo_la_ficha_queda_igual(beneficios):
    assert ficha_publica(beneficios, None) is beneficios


def test_un_sistema_que_no_es_de_mayor_exigencia_no_recibe_informacion_adicional(chatbot):
    sin_mayor_exigencia = Clasificacion(
        criterios_alcance=["usa_ia"], categorias_mayor_exigencia=[]
    )
    clasificada = chatbot.model_copy(update={"clasificacion": sin_mayor_exigencia})

    assert ficha_publica(clasificada, "Un resumen") is clasificada
    assert ficha_publica(chatbot, "Un resumen") is chatbot


def test_mayor_exigencia_sin_seccion_previa_crea_la_informacion_adicional(beneficios):
    sin_info = beneficios.model_copy(update={"informacion_adicional": None})

    publica = ficha_publica(sin_info, "Resumen")

    assert publica.informacion_adicional.resumen_analisis_impacto == "Resumen"


# ------------------------------------------------------------ contenido HTML


def test_la_pagina_muestra_lo_que_el_ciudadano_necesita(chatbot):
    html = generar_html(chatbot)

    assert "<h1>Asistente virtual de trámites</h1>" in html
    assert "Información actualizada el 15 de enero de 2026 · Versión 1.0.0" in html
    assert "En uso (fase de implementación)." in html
    assert "Sí, el sistema usa datos personales." in html
    assert "<li>correo electrónico</li>" in html
    assert '<a href="mailto:objeciones@example.org">objeciones@example.org</a>' in html
    assert "Cinco días hábiles desde la fecha de la interacción." in html
    assert "artículo 14 de la Ley 1755 de 2015" in html
    assert '<a href="ficha.json">' in html


def test_la_pagina_aclara_que_no_certifica_cumplimiento(chatbot):
    assert "no certifica el cumplimiento de la ley" in generar_html(chatbot)


def test_un_sistema_que_no_es_de_mayor_exigencia_no_muestra_la_informacion_adicional(chatbot):
    html = generar_html(chatbot)

    assert "mayor exigencia" not in html
    assert "¿Cómo decide el sistema?" not in html


def test_un_sistema_de_mayor_exigencia_muestra_la_informacion_adicional(
    beneficios, resumen_beneficios
):
    html = generar_html(beneficios, resumen_beneficios)

    assert "Información adicional: sistema de mayor exigencia" in html
    assert "asignación o denegación de beneficios" in html
    for pregunta in (
        "¿Cómo decide el sistema?",
        "¿Por qué se usa un sistema automatizado?",
        "¿Qué riesgos se analizaron antes de ponerlo en marcha?",
        "¿Qué se hace para reducir los riesgos?",
        "¿Qué puede pasar con una objeción?",
        "¿Cómo se entrenó el sistema?",
        "Medidas para promover la equidad",
    ):
        assert pregunta in html


def test_los_datos_del_art_12_aparecen_una_sola_vez_en_un_sistema_de_mayor_exigencia(
    beneficios, resumen_beneficios
):
    html = generar_html(beneficios, resumen_beneficios)

    for dato in (
        beneficios.area_responsable_objeciones,
        beneficios.plazo_objeciones,
        beneficios.plazo_respuesta_objeciones,
    ):
        assert html.count(dato) == 1
    assert beneficios.informacion_adicional.resultados_objeciones in html


def test_el_resumen_del_analisis_de_impacto_aparece_en_la_pagina_publica(
    beneficios, resumen_beneficios
):
    # Criterio de cierre del paso 3.2: «el resumen aparece en la página pública».
    html = generar_html(beneficios, resumen_beneficios)

    assert "Se encontró que los hogares sin ingresos formales recibían un puntaje menor" in html
    # Es lo único del análisis que se publica: las demás secciones son internas.
    assert "Un funcionario del comité de revisión" not in html


def test_los_parrafos_del_resumen_se_publican_como_parrafos_separados(
    beneficios, resumen_beneficios
):
    html = generar_html(beneficios, resumen_beneficios)

    assert html.count("<p>Antes de poner en marcha el sistema") == 1
    assert "</p>\n  <p>Se encontró que" in html


def test_sin_modelos_entrenados_la_pagina_lo_dice(beneficios, resumen_beneficios):
    info = beneficios.informacion_adicional.model_copy(
        update={"entrenamiento": beneficios.informacion_adicional.entrenamiento.model_copy(
            update={"usa_modelos_entrenados": False}
        )}
    )
    ficha = beneficios.model_copy(update={"informacion_adicional": info})

    html = generar_html(ficha, resumen_beneficios)

    assert "El sistema no usa modelos entrenados con datos." in html
    assert "Datos con los que se entrenó" not in html


def test_sin_acciones_afirmativas_no_se_muestra_esa_seccion(beneficios, resumen_beneficios):
    info = beneficios.informacion_adicional.model_copy(update={"usa_acciones_afirmativas": False})
    ficha = beneficios.model_copy(update={"informacion_adicional": info})

    assert "Medidas para promover la equidad" not in generar_html(ficha, resumen_beneficios)


def test_la_pagina_de_un_sistema_sin_datos_personales(chatbot):
    ficha = chatbot.model_copy(update={"usa_datos_personales": False})

    assert "No, el sistema no usa datos personales." in generar_html(ficha)


def test_el_html_de_una_ficha_de_mayor_exigencia_incompleta_no_falla(beneficios):
    # `tk publish` valida antes de publicar, pero el generador no debe romperse con huecos.
    vacia = beneficios.model_copy(update={"informacion_adicional": InformacionAdicional()})

    html = generar_html(vacia)

    assert "Información adicional: sistema de mayor exigencia" in html
    assert "¿Cómo decide el sistema?" not in html


# ------------------------------------------------------------ estado y fechas


@pytest.mark.parametrize(
    ("estado", "extra", "esperado"),
    [
        (
            EstadoSistema.DESARROLLO,
            {"fecha_estimada_implementacion": date(2027, 6, 1)},
            "En desarrollo: todavía no está en uso. Se estima que pasará a implementación el "
            "1 de junio de 2027.",
        ),
        (EstadoSistema.IMPLEMENTACION, {}, "En uso (fase de implementación)."),
        (
            EstadoSistema.SUSPENSION,
            {"fecha_decision_estado": date(2026, 3, 1), "motivo_estado": "Se detectaron sesgos."},
            "Suspendido el 1 de marzo de 2026. Motivo: Se detectaron sesgos.",
        ),
        (
            EstadoSistema.DESCONTINUACION,
            {"fecha_decision_estado": date(2026, 12, 31), "motivo_estado": "Reemplazado."},
            "Descontinuado el 31 de diciembre de 2026. Motivo: Reemplazado.",
        ),
    ],
)
def test_descripcion_del_estado_en_lenguaje_claro(chatbot, estado, extra, esperado):
    ficha = chatbot.model_copy(update={"estado": estado, **extra})

    assert descripcion_estado(ficha) == esperado
    assert esperado.replace("&", "&amp;") in generar_html(ficha)


@pytest.mark.parametrize(
    ("fecha", "esperado"),
    [
        (date(2026, 1, 15), "15 de enero de 2026"),
        (date(2026, 9, 5), "5 de septiembre de 2026"),
        (date(2025, 12, 31), "31 de diciembre de 2025"),
    ],
)
def test_fecha_larga_en_espanol(fecha, esperado):
    assert fecha_larga(fecha) == esperado


def test_parrafos():
    texto = "Primero,\nsigue aquí.\n\n\n  Segundo.  \n\n"

    assert parrafos(texto) == ["Primero, sigue aquí.", "Segundo."]
    assert parrafos("   ") == []


# ----------------------------------------------------------- lenguaje claro


def test_la_pagina_no_expone_nombres_de_campos_ni_codigos_internos(beneficios, resumen_beneficios):
    html = generar_html(beneficios, resumen_beneficios)
    texto = re.sub(r"<style.*?</style>", "", html, flags=re.DOTALL)
    texto = re.sub(r"<[^>]+>", " ", texto)

    for jerga in (
        "usa_datos_personales",
        "informacion_adicional",
        "tipos_de_datos",
        "D007-",
        "None",
        "True",
        "False",
        "null",
        "{{",
        "{%",
    ):
        assert jerga not in texto, f"aparece «{jerga}» en el texto visible"


# ------------------------------------------------------------ accesibilidad


class _Revisor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lang = None
        self.titulo = ""
        self.niveles: list[int] = []
        self.ids: list[str] = []
        self.etiquetas: list[str] = []
        self.enlaces: list[dict] = []
        self.en_titulo = False
        self.en_enlace = False
        self.texto_enlace = ""
        self.textos_de_enlaces: list[str] = []

    def handle_starttag(self, etiqueta, atributos):
        atributos = dict(atributos)
        self.etiquetas.append(etiqueta)
        if etiqueta == "html":
            self.lang = atributos.get("lang")
        if etiqueta == "title":
            self.en_titulo = True
        if re.fullmatch(r"h[1-6]", etiqueta):
            self.niveles.append(int(etiqueta[1]))
        if "id" in atributos:
            self.ids.append(atributos["id"])
        if etiqueta == "a":
            self.enlaces.append(atributos)
            self.en_enlace = True
            self.texto_enlace = ""

    def handle_endtag(self, etiqueta):
        if etiqueta == "title":
            self.en_titulo = False
        if etiqueta == "a":
            self.en_enlace = False
            self.textos_de_enlaces.append(self.texto_enlace.strip())

    def handle_data(self, datos):
        if self.en_titulo:
            self.titulo += datos
        if self.en_enlace:
            self.texto_enlace += datos


@pytest.fixture
def revisor(beneficios, resumen_beneficios):
    revisor = _Revisor()
    revisor.feed(generar_html(beneficios, resumen_beneficios))
    return revisor


def test_accesibilidad_idioma_titulo_y_puntos_de_referencia(revisor):
    assert revisor.lang == "es"
    assert revisor.titulo.strip()
    for punto in ("header", "main", "footer"):
        assert revisor.etiquetas.count(punto) == 1


def test_accesibilidad_un_solo_h1_y_jerarquia_sin_saltos(revisor):
    assert revisor.niveles.count(1) == 1
    assert revisor.niveles[0] == 1
    for anterior, siguiente in zip(revisor.niveles, revisor.niveles[1:], strict=False):
        assert siguiente <= anterior + 1, "la jerarquía de títulos salta un nivel"


def test_accesibilidad_enlace_para_saltar_al_contenido(revisor):
    saltar = [e for e in revisor.enlaces if e.get("class") == "saltar"]

    assert saltar
    assert saltar[0]["href"] == "#contenido"
    assert "contenido" in revisor.ids


def test_accesibilidad_ids_unicos_y_enlaces_internos_validos(revisor):
    assert len(revisor.ids) == len(set(revisor.ids))
    for enlace_ in revisor.enlaces:
        if enlace_["href"].startswith("#"):
            assert enlace_["href"][1:] in revisor.ids


def test_accesibilidad_todos_los_enlaces_tienen_texto(revisor):
    assert revisor.textos_de_enlaces
    assert all(revisor.textos_de_enlaces)


def test_la_pagina_no_usa_javascript_ni_recursos_externos(beneficios, resumen_beneficios):
    html = generar_html(beneficios, resumen_beneficios)

    assert "<script" not in html
    assert "<link" not in html
    assert "<img" not in html
    assert "src=" not in html
    assert "@import" not in html


def test_la_pagina_es_adaptable_a_pantallas_pequenas(chatbot):
    assert 'name="viewport" content="width=device-width, initial-scale=1"' in generar_html(chatbot)


# ---------------------------------------------------------------- seguridad


def test_el_contenido_de_la_ficha_se_escapa_en_el_html(chatbot):
    ficha = chatbot.model_copy(
        update={
            "nombre": "<script>alert('x')</script>",
            "objetivo": '<img src=x onerror="alert(1)"> & más',
            "tipos_de_datos": ["<b>negrita</b>"],
        }
    )

    html = generar_html(ficha)

    assert "<script>alert" not in html
    assert "&lt;script&gt;alert(&#39;x&#39;)&lt;/script&gt;" in html
    assert "<img src=x" not in html
    assert "&lt;img src=x onerror=&#34;alert(1)&#34;&gt; &amp; más" in html
    assert "<b>negrita</b>" not in html


@pytest.mark.parametrize(
    "contacto",
    ["javascript:alert(1)", "data:text/html,<b>x</b>", 'a"onmouseover="x@b.co', "ftp://sitio.org"],
)
def test_los_contactos_peligrosos_o_desconocidos_no_se_convierten_en_enlaces(chatbot, contacto):
    ficha = chatbot.model_copy(update={"contacto_objeciones": contacto})

    html = generar_html(ficha)

    assert f'href="{contacto}"' not in html
    assert 'href="javascript' not in html
    assert "onmouseover=" not in html.replace("onmouseover=&#34;", "")


def test_enlace_a_correo():
    assert str(enlace("  Nombre@entidad.gov.co ")) == (
        '<a href="mailto:Nombre@entidad.gov.co">Nombre@entidad.gov.co</a>'
    )


def test_enlace_a_url_escapa_los_parametros():
    assert str(enlace("https://entidad.gov.co/objeciones?a=1&b=2")) == (
        '<a href="https://entidad.gov.co/objeciones?a=1&amp;b=2" rel="noopener">'
        "https://entidad.gov.co/objeciones?a=1&amp;b=2</a>"
    )


@pytest.mark.parametrize(
    "texto", ["Ventanilla de atención, piso 2", "Línea 018000 123456", "dos@@dominio.co"]
)
def test_enlace_deja_como_texto_lo_que_no_es_correo_ni_url(texto):
    resultado = str(enlace(texto))

    assert "<a" not in resultado
    assert resultado == texto


def test_enlace_escapa_el_texto_plano():
    assert str(enlace("Oficina <1> & 2")) == "Oficina &lt;1&gt; &amp; 2"


# ------------------------------------------------------------------ publicar


def test_publicar_escribe_la_pagina_los_datos_y_el_esquema(chatbot, tmp_path):
    salida = tmp_path / "nueva" / "public"

    escritos = publicar(chatbot, salida)

    assert [p.name for p in escritos] == [NOMBRE_PAGINA, NOMBRE_DATOS, NOMBRE_ESQUEMA]
    assert all(p.is_file() for p in escritos)
    assert (salida / NOMBRE_PAGINA).read_text(encoding="utf-8") == generar_html(chatbot)
    assert json.loads((salida / NOMBRE_DATOS).read_text(encoding="utf-8"))["version"] == "1.0.0"
    Draft202012Validator.check_schema(
        json.loads((salida / NOMBRE_ESQUEMA).read_text(encoding="utf-8"))
    )


def test_publicar_usa_el_resumen_del_analisis_de_impacto(beneficios, resumen_beneficios, tmp_path):
    publicar(beneficios, tmp_path, resumen_beneficios)

    assert "Se encontró que los hogares" in (tmp_path / NOMBRE_PAGINA).read_text(encoding="utf-8")


def test_publicar_en_una_ruta_imposible(chatbot, tmp_path):
    archivo = tmp_path / "es-un-archivo"
    archivo.write_text("x", encoding="utf-8")

    with pytest.raises(ArchivoFichaError, match="No se pudo escribir en"):
        publicar(chatbot, archivo / "public")
