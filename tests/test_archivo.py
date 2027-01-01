from pathlib import Path

import pytest
import yaml

from transparencia_kit.archivo import ArchivoFichaError, cargar_ficha, guardar_ficha
from transparencia_kit.ficha import Ficha, FichaInvalidaError

EJEMPLOS = Path(__file__).parents[1] / "examples"
EJEMPLO_CHATBOT = EJEMPLOS / "chatbot" / "algorithm-card.yaml"
EJEMPLO_BENEFICIOS = EJEMPLOS / "beneficios" / "algorithm-card.yaml"


@pytest.fixture
def ficha() -> Ficha:
    return Ficha.desde_diccionario(
        {
            "nombre": "Asignación de subsidios: ñandú & cía",
            "objetivo": "Priorizar solicitudes: «sí» o \"no\".",
            "funcion": "Ordena solicitudes por criterios públicos.",
            "estado": "implementacion",
            "usa_datos_personales": True,
            "tipos_de_datos": ["nombre", "no", "1.0"],
            "desarrollador": "Proveedor S.A.S.",
            "contacto_objeciones": "objeciones@example.org",
            "plazo_objeciones": "5 días hábiles",
            "area_responsable_objeciones": "Oficina de Atención",
            "plazo_respuesta_objeciones": "15 días hábiles",
            "usa_codigo_reutilizado": False,
            "contacto_informacion": "Ventanilla de atención, sede central",
            "version": "2.1.0",
            "fecha_actualizacion": "2026-03-01",
        }
    )


def test_el_ejemplo_del_chatbot_carga_sin_errores():
    ficha = cargar_ficha(EJEMPLO_CHATBOT)

    assert ficha.nombre == "Asistente virtual de trámites"


def test_el_ejemplo_de_beneficios_carga_con_clasificacion_e_informacion_adicional():
    ficha = cargar_ficha(EJEMPLO_BENEFICIOS)

    assert ficha.clasificacion.es_mayor_exigencia is True
    assert ficha.informacion_adicional.resultados_objeciones.startswith("Confirmación")


def test_ida_y_vuelta_del_ejemplo_de_beneficios(tmp_path):
    original = cargar_ficha(EJEMPLO_BENEFICIOS)
    destino = tmp_path / "algorithm-card.yaml"

    guardar_ficha(original, destino)

    assert cargar_ficha(destino) == original


def test_todas_las_fechas_se_escriben_sin_comillas_y_sobreviven_a_la_ida_y_vuelta(tmp_path):
    datos = cargar_ficha(EJEMPLO_CHATBOT).model_dump()
    datos.update(
        estado="suspension",
        motivo_estado="Sesgos detectados",
        fecha_decision_estado="2026-03-01",
        fecha_estimada_implementacion="2027-06-01",
    )
    ficha = Ficha.desde_diccionario(datos)
    destino = tmp_path / "algorithm-card.yaml"

    guardar_ficha(ficha, destino)

    texto = destino.read_text(encoding="utf-8")
    assert "fecha_decision_estado: 2026-03-01\n" in texto
    assert "fecha_estimada_implementacion: 2027-06-01\n" in texto
    assert cargar_ficha(destino) == ficha


def test_guardar_no_escribe_campos_vacios(tmp_path):
    destino = tmp_path / "algorithm-card.yaml"

    guardar_ficha(cargar_ficha(EJEMPLO_CHATBOT), destino)

    texto = destino.read_text(encoding="utf-8")
    assert "null" not in texto
    assert "clasificacion" not in texto
    assert "informacion_adicional" not in texto


def test_cargar_guardar_cargar_devuelve_el_mismo_contenido(tmp_path):
    original = cargar_ficha(EJEMPLO_CHATBOT)
    destino = tmp_path / "algorithm-card.yaml"

    guardar_ficha(original, destino)

    assert cargar_ficha(destino) == original


def test_ida_y_vuelta_conserva_tildes_comillas_y_valores_ambiguos_de_yaml(ficha, tmp_path):
    destino = tmp_path / "ficha.yaml"

    guardar_ficha(ficha, destino)

    recargada = cargar_ficha(destino)
    assert recargada == ficha
    assert recargada.tipos_de_datos == ["nombre", "no", "1.0"]


def test_guardar_es_estable(ficha, tmp_path):
    primero, segundo = tmp_path / "a.yaml", tmp_path / "b.yaml"

    guardar_ficha(ficha, primero)
    guardar_ficha(cargar_ficha(primero), segundo)

    assert primero.read_bytes() == segundo.read_bytes()


def test_guardar_escribe_utf8_legible_y_con_el_orden_de_los_campos(ficha, tmp_path):
    destino = tmp_path / "ficha.yaml"

    guardar_ficha(ficha, destino)

    texto = destino.read_text(encoding="utf-8")
    assert "ñandú" in texto
    assert "estado: implementacion" in texto
    assert "fecha_actualizacion: 2026-03-01" in texto
    assert texto.index("nombre:") < texto.index("objetivo:") < texto.index("version:")


def test_guardar_crea_las_carpetas_que_faltan(ficha, tmp_path):
    destino = tmp_path / "a" / "b" / "algorithm-card.yaml"

    guardar_ficha(ficha, destino)

    assert destino.is_file()


def test_acepta_ruta_como_texto(ficha, tmp_path):
    destino = str(tmp_path / "ficha.yaml")

    guardar_ficha(ficha, destino)

    assert cargar_ficha(destino) == ficha


def test_cargar_archivo_inexistente(tmp_path):
    with pytest.raises(ArchivoFichaError, match="No se encontró el archivo"):
        cargar_ficha(tmp_path / "no-existe.yaml")


def test_cargar_una_carpeta(tmp_path):
    with pytest.raises(ArchivoFichaError, match="No se pudo leer"):
        cargar_ficha(tmp_path)


def test_cargar_archivo_que_no_es_utf8(tmp_path):
    ruta = tmp_path / "ficha.yaml"
    ruta.write_bytes("nombre: Trámite".encode("latin-1"))

    with pytest.raises(ArchivoFichaError, match="UTF-8"):
        cargar_ficha(ruta)


def test_cargar_yaml_mal_formado_indica_la_linea(tmp_path):
    ruta = tmp_path / "ficha.yaml"
    ruta.write_text("nombre: Trámite\nobjetivo: [sin cerrar\n", encoding="utf-8")

    with pytest.raises(ArchivoFichaError, match=r"no es un YAML válido \(línea \d+, columna \d+\)"):
        cargar_ficha(ruta)


def test_cargar_yaml_mal_formado_sin_posicion(tmp_path, monkeypatch):
    ruta = tmp_path / "ficha.yaml"
    ruta.write_text("nombre: x\n", encoding="utf-8")

    def falla_sin_posicion(_texto):
        raise yaml.YAMLError("error sin posición")

    monkeypatch.setattr(yaml, "safe_load", falla_sin_posicion)

    with pytest.raises(ArchivoFichaError) as info:
        cargar_ficha(ruta)

    assert str(info.value) == f"«{ruta}» no es un YAML válido."


def test_cargar_yaml_con_varios_documentos(tmp_path):
    ruta = tmp_path / "ficha.yaml"
    ruta.write_text("a: 1\n---\nb: 2\n", encoding="utf-8")

    with pytest.raises(ArchivoFichaError, match=r"línea 2, columna 1"):
        cargar_ficha(ruta)


@pytest.mark.parametrize("contenido", ["", "- uno\n- dos\n", "solo texto\n"])
def test_cargar_contenido_que_no_es_un_conjunto_de_campos(tmp_path, contenido):
    ruta = tmp_path / "ficha.yaml"
    ruta.write_text(contenido, encoding="utf-8")

    with pytest.raises(FichaInvalidaError, match="conjunto de campos"):
        cargar_ficha(ruta)


def test_cargar_ficha_incompleta_reporta_errores_en_espanol(tmp_path):
    ruta = tmp_path / "ficha.yaml"
    ruta.write_text("nombre: Solo el nombre\n", encoding="utf-8")

    with pytest.raises(FichaInvalidaError) as info:
        cargar_ficha(ruta)

    assert "[D007-ART9] El campo «objetivo» es obligatorio." in info.value.errores


def test_el_yaml_no_ejecuta_etiquetas_python(tmp_path):
    ruta = tmp_path / "ficha.yaml"
    ruta.write_text("nombre: !!python/object/apply:os.getcwd []\n", encoding="utf-8")

    with pytest.raises(ArchivoFichaError, match="no es un YAML válido"):
        cargar_ficha(ruta)


def test_guardar_en_una_ruta_imposible(ficha, tmp_path):
    archivo = tmp_path / "es-un-archivo"
    archivo.write_text("x", encoding="utf-8")

    with pytest.raises(ArchivoFichaError, match="No se pudo escribir"):
        guardar_ficha(ficha, archivo / "algorithm-card.yaml")
