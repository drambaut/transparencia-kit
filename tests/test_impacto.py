from pathlib import Path

import pytest

from transparencia_kit.archivo import ArchivoFichaError
from transparencia_kit.impacto import (
    NOMBRE_ANALISIS,
    SECCIONES,
    crear_plantilla,
    leer_resumen,
    leer_secciones,
    verificar_analisis,
)

EJEMPLO = Path(__file__).parents[1] / "examples" / "beneficios" / NOMBRE_ANALISIS
TITULOS = [s.titulo for s in SECCIONES]


def completar(texto: str) -> str:
    """Rellena todas las secciones de la plantilla con contenido."""
    for titulo in TITULOS:
        texto = texto.replace(f"## {titulo}\n", f"## {titulo}\n\nContenido de {titulo}.\n", 1)
    return texto


@pytest.fixture
def plantilla(tmp_path) -> Path:
    ruta = tmp_path / NOMBRE_ANALISIS
    crear_plantilla(ruta, "Asistente <de> trámites")
    return ruta


def test_la_plantilla_tiene_las_secciones_del_plan_y_el_nombre_del_sistema(plantilla):
    texto = plantilla.read_text(encoding="utf-8")

    assert texto.startswith("# Análisis de impacto algorítmico: Asistente <de> trámites")
    assert TITULOS == [
        "Resumen publicable",
        "Riesgos",
        "Sesgos",
        "Afectaciones diferenciadas",
        "Medidas de mitigación",
        "Revisión humana",
    ]
    for titulo in TITULOS:
        assert f"\n## {titulo}\n" in texto


def test_la_plantilla_cita_los_articulos_en_los_que_se_basa(plantilla):
    texto = plantilla.read_text(encoding="utf-8")

    assert "art. 13 literal c" in texto
    assert "art. 14" in texto
    assert "igualdad, la no discriminación, la intimidad, el debido proceso" in texto


def test_crear_la_plantilla_crea_las_carpetas_y_escribe_utf8(tmp_path):
    ruta = tmp_path / "a" / "b" / NOMBRE_ANALISIS

    crear_plantilla(ruta, "Sistema ñandú")

    assert "ñandú" in ruta.read_text(encoding="utf-8")


def test_crear_la_plantilla_en_una_ruta_imposible(tmp_path):
    archivo = tmp_path / "es-un-archivo"
    archivo.write_text("x", encoding="utf-8")

    with pytest.raises(ArchivoFichaError, match="No se pudo escribir"):
        crear_plantilla(archivo / NOMBRE_ANALISIS, "Sistema")


def test_la_plantilla_sin_editar_tiene_todas_las_secciones_vacias(plantilla):
    problemas = verificar_analisis(plantilla)

    assert len(problemas) == len(SECCIONES)
    for titulo, problema in zip(TITULOS, problemas, strict=True):
        assert problema.startswith(f"[D007-ART14] La sección «{titulo}» de «impact-assessment.md»")
        assert "está vacía" in problema


def test_la_plantilla_completa_no_tiene_problemas(plantilla):
    plantilla.write_text(completar(plantilla.read_text(encoding="utf-8")), encoding="utf-8")

    assert verificar_analisis(plantilla) == []


def test_el_ejemplo_del_repositorio_esta_completo():
    assert verificar_analisis(EJEMPLO) == []


def test_detecta_solo_la_seccion_vacia(plantilla):
    texto = completar(plantilla.read_text(encoding="utf-8"))
    texto = texto.replace("Contenido de Sesgos.", "")
    plantilla.write_text(texto, encoding="utf-8")

    (problema,) = verificar_analisis(plantilla)

    assert "«Sesgos»" in problema


def test_una_seccion_con_solo_espacios_o_comentarios_esta_vacia(tmp_path):
    ruta = tmp_path / NOMBRE_ANALISIS
    ruta.write_text(
        "## Resumen publicable\n   \n\n<!-- solo una guía -->\n\n"
        "## Riesgos\n<!--\nvarias\nlíneas\n-->\n",
        encoding="utf-8",
    )

    problemas = verificar_analisis(ruta)

    assert any("«Resumen publicable»" in p and "está vacía" in p for p in problemas)
    assert any("«Riesgos»" in p and "está vacía" in p for p in problemas)


def test_detecta_una_seccion_que_no_existe(tmp_path):
    ruta = tmp_path / NOMBRE_ANALISIS
    ruta.write_text("## Riesgos\n\nAlgo.\n", encoding="utf-8")

    problemas = verificar_analisis(ruta)

    faltantes = [p for p in problemas if p.startswith("[D007-ART14] Falta la sección")]
    assert len(faltantes) == len(SECCIONES) - 1
    assert "(título «## Sesgos»)" in " ".join(faltantes)


def test_los_titulos_no_distinguen_mayusculas_ni_tildes():
    texto = "## MEDIDAS DE MITIGACION\n\nTexto.\n\n## revisión humana ##\n\nOtro.\n"

    assert leer_secciones(texto) == {"mitigacion": "Texto.", "revision_humana": "Otro."}


def test_los_titulos_desconocidos_no_son_secciones_y_los_subtitulos_son_contenido():
    texto = (
        "## Otra cosa\n\nIgnorada.\n\n## Riesgos\n\nVisible.\n\n### Detalle\n\nTambién visible.\n"
    )

    assert leer_secciones(texto) == {"riesgos": "Visible.\n\n### Detalle\n\nTambién visible."}


def test_un_titulo_dentro_de_un_comentario_no_cuenta():
    texto = "## Riesgos\n\n<!--\n## Sesgos\n-->\n\nTexto.\n"

    assert leer_secciones(texto) == {"riesgos": "Texto."}


def test_leer_resumen_devuelve_solo_la_seccion_del_resumen():
    resumen = leer_resumen(EJEMPLO)

    assert resumen.startswith("Antes de poner en marcha el sistema")
    assert "Riesgos" not in resumen
    assert "Un funcionario" not in resumen


def test_leer_resumen_sin_archivo_o_con_resumen_vacio_es_none(tmp_path, plantilla):
    assert leer_resumen(tmp_path / "no-existe.md") is None
    assert leer_resumen(plantilla) is None


def test_verificar_un_archivo_inexistente(tmp_path):
    with pytest.raises(ArchivoFichaError, match="No se encontró el archivo"):
        verificar_analisis(tmp_path / "no-existe.md")


def test_verificar_un_archivo_que_no_es_utf8(tmp_path):
    ruta = tmp_path / NOMBRE_ANALISIS
    ruta.write_bytes("## Riesgos\n\nTrámite".encode("latin-1"))

    with pytest.raises(ArchivoFichaError, match="UTF-8"):
        verificar_analisis(ruta)


def test_leer_una_carpeta_como_si_fuera_el_archivo(tmp_path):
    with pytest.raises(ArchivoFichaError, match="No se pudo leer"):
        verificar_analisis(tmp_path)
