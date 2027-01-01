import shutil
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

import transparencia_kit
from transparencia_kit import cli
from transparencia_kit.archivo import ArchivoFichaError, cargar_ficha
from transparencia_kit.cli import app

EJEMPLO_CHATBOT = Path(__file__).parents[1] / "examples" / "chatbot" / "algorithm-card.yaml"

runner = CliRunner()

MENSAJE_FALTA_ART13 = "le falta información que el art. 13 exige a los sistemas de mayor exigencia"


def respuestas(*lineas: str) -> str:
    return "\n".join(lineas) + "\n"


# Orden de preguntas de `tk init`: nombre, objetivo, función, estado, [fecha estimada de
# implementación | motivo y fecha de suspensión], ¿datos personales?, tipos de datos,
# desarrollador, ¿reutiliza código? [detalle por sistema de origen], contacto objeciones, plazo
# de presentación, área responsable, plazo de respuesta, contacto información, versión, fecha.
ENTRADA_COMPLETA = respuestas(
    "Asistente de trámites",
    "Orientar a la ciudadanía",
    "Responde preguntas frecuentes",
    "implementacion",
    "y",
    "nombre, correo electrónico",
    "Entidad Ejemplo",
    "n",
    "objeciones@example.org",
    "5 días hábiles",
    "Oficina de Atención al Ciudadano",
    "15 días hábiles",
    "info@example.org",
    "",  # versión por defecto
    "",  # fecha por defecto
)


def test_sin_argumentos_muestra_la_ayuda():
    resultado = runner.invoke(app, [])

    assert "init" in resultado.output
    assert "validate" in resultado.output
    assert "no certifica cumplimiento legal" in resultado.output


def test_version():
    resultado = runner.invoke(app, ["--version"])

    assert resultado.exit_code == 0
    assert resultado.output.strip() == f"transparencia-kit {transparencia_kit.__version__}"


# ---------------------------------------------------------------- validate


def test_validate_ficha_correcta_sale_con_0():
    resultado = runner.invoke(app, ["validate", str(EJEMPLO_CHATBOT)])

    assert resultado.exit_code == 0
    assert "OK" in resultado.output
    assert "D007-ART9" in resultado.output


def test_validate_ficha_incompleta_sale_con_1_y_explica(tmp_path):
    ruta = tmp_path / "algorithm-card.yaml"
    ruta.write_text("nombre: Solo el nombre\n", encoding="utf-8")

    resultado = runner.invoke(app, ["validate", str(ruta)])

    assert resultado.exit_code == 1
    assert "[D007-ART9] El campo «objetivo» es obligatorio." in resultado.output


def test_validate_archivo_inexistente_sale_con_1(tmp_path):
    resultado = runner.invoke(app, ["validate", str(tmp_path / "no-existe.yaml")])

    assert resultado.exit_code == 1
    assert "No se encontró el archivo" in resultado.output


def test_validate_yaml_roto_sale_con_1(tmp_path):
    ruta = tmp_path / "algorithm-card.yaml"
    ruta.write_text("nombre: [sin cerrar\n", encoding="utf-8")

    resultado = runner.invoke(app, ["validate", str(ruta)])

    assert resultado.exit_code == 1
    assert "no es un YAML válido" in resultado.output


def test_validate_acepta_una_carpeta(tmp_path):
    (tmp_path / "algorithm-card.yaml").write_text(
        EJEMPLO_CHATBOT.read_text(encoding="utf-8"), encoding="utf-8"
    )

    resultado = runner.invoke(app, ["validate", str(tmp_path)])

    assert resultado.exit_code == 0


def test_validate_sin_argumentos_usa_el_archivo_del_directorio_actual(tmp_path, monkeypatch):
    (tmp_path / "algorithm-card.yaml").write_text(
        EJEMPLO_CHATBOT.read_text(encoding="utf-8"), encoding="utf-8"
    )
    monkeypatch.chdir(tmp_path)

    assert runner.invoke(app, ["validate"]).exit_code == 0


# -------------------------------------------------------------------- init


def test_init_crea_una_ficha_que_pasa_validate(tmp_path):
    ruta = tmp_path / "algorithm-card.yaml"

    resultado = runner.invoke(app, ["init", str(ruta)], input=ENTRADA_COMPLETA)

    assert resultado.exit_code == 0, resultado.output
    assert "Ficha creada" in resultado.output
    ficha = cargar_ficha(ruta)
    assert ficha.nombre == "Asistente de trámites"
    assert ficha.tipos_de_datos == ["nombre", "correo electrónico"]
    assert ficha.version == "0.1.0"
    assert runner.invoke(app, ["validate", str(ruta)]).exit_code == 0


def test_init_pregunta_los_tipos_de_datos_aunque_no_haya_datos_personales(tmp_path):
    ruta = tmp_path / "algorithm-card.yaml"
    entrada = respuestas(
        "Portal", "Publicar datos", "Muestra tablas", "implementacion", "n",
        "texto, tablas", "interno", "n", "o@example.org", "5 días", "Oficina", "15 días",
        "i@example.org",
        "2.0.0", "2026-02-01",
    )  # fmt: skip

    resultado = runner.invoke(app, ["init", str(ruta)], input=entrada)

    assert resultado.exit_code == 0, resultado.output
    ficha = cargar_ficha(ruta)
    assert ficha.usa_datos_personales is False
    assert ficha.tipos_de_datos == ["texto", "tablas"]
    assert ficha.version == "2.0.0"


def test_init_en_desarrollo_pregunta_la_fecha_estimada_de_implementacion(tmp_path):
    ruta = tmp_path / "algorithm-card.yaml"
    entrada = ENTRADA_COMPLETA.replace("implementacion", "desarrollo\n2027-06-01", 1)

    resultado = runner.invoke(app, ["init", str(ruta)], input=entrada)

    assert resultado.exit_code == 0, resultado.output
    assert "Fecha estimada de paso a implementación" in resultado.output
    assert cargar_ficha(ruta).fecha_estimada_implementacion.isoformat() == "2027-06-01"


def test_init_suspendido_pregunta_motivo_y_fecha_de_la_decision(tmp_path):
    ruta = tmp_path / "algorithm-card.yaml"
    entrada = ENTRADA_COMPLETA.replace(
        "implementacion", "suspension\nSe detectaron sesgos\n2026-03-01", 1
    )

    resultado = runner.invoke(app, ["init", str(ruta)], input=entrada)

    assert resultado.exit_code == 0, resultado.output
    ficha = cargar_ficha(ruta)
    assert ficha.motivo_estado == "Se detectaron sesgos"
    assert ficha.fecha_decision_estado.isoformat() == "2026-03-01"


def test_init_en_implementacion_no_pregunta_por_la_fecha_estimada(tmp_path):
    resultado = runner.invoke(
        app, ["init", str(tmp_path / "f.yaml")], input=ENTRADA_COMPLETA
    )

    assert "Fecha estimada" not in resultado.output
    assert "Motivo de la suspensión" not in resultado.output


def test_init_repregunta_solo_los_campos_incorrectos(tmp_path):
    ruta = tmp_path / "algorithm-card.yaml"
    entrada = respuestas(
        "Asistente", "Orientar", "Responder", "implementacion", "y", "nombre",
        "Entidad", "n", "correo-malo@", "5 días", "Oficina", "15 días", "info@example.org",
        "", "",
        "objeciones@example.org",  # corrección del único campo inválido
    )  # fmt: skip

    resultado = runner.invoke(app, ["init", str(ruta)], input=entrada)

    assert resultado.exit_code == 0, resultado.output
    assert "Hay datos por corregir" in resultado.output
    assert "«contacto_objeciones» parece un correo electrónico pero no es válido" in (
        resultado.output
    )
    assert cargar_ficha(ruta).contacto_objeciones == "objeciones@example.org"


def test_init_reintenta_varias_veces(tmp_path):
    ruta = tmp_path / "algorithm-card.yaml"
    entrada = respuestas(
        "Asistente", "Orientar", "Responder", "implementacion", "y", "nombre",
        "Entidad", "n", "malo-1@", "5 días", "Oficina", "15 días", "info@example.org",
        "", "",
        "malo-2@",
        "objeciones@example.org",
    )  # fmt: skip

    resultado = runner.invoke(app, ["init", str(ruta)], input=entrada)

    assert resultado.exit_code == 0, resultado.output
    assert resultado.output.count("Hay datos por corregir") == 2


def test_init_estado_invalido_se_vuelve_a_pedir(tmp_path):
    ruta = tmp_path / "algorithm-card.yaml"
    entrada = ENTRADA_COMPLETA.replace("implementacion", "experimental\nimplementacion", 1)

    resultado = runner.invoke(app, ["init", str(ruta)], input=entrada)

    assert resultado.exit_code == 0, resultado.output
    assert "elija uno de: desarrollo, implementacion, suspension, descontinuacion" in (
        resultado.output
    )
    assert cargar_ficha(ruta).estado.value == "implementacion"


def test_init_no_sobrescribe_sin_forzar(tmp_path):
    ruta = tmp_path / "algorithm-card.yaml"
    ruta.write_text("original", encoding="utf-8")

    resultado = runner.invoke(app, ["init", str(ruta)], input=ENTRADA_COMPLETA)

    assert resultado.exit_code == 1
    assert "--forzar" in resultado.output
    assert ruta.read_text(encoding="utf-8") == "original"


def test_init_con_forzar_sobrescribe(tmp_path):
    ruta = tmp_path / "algorithm-card.yaml"
    ruta.write_text("original", encoding="utf-8")

    resultado = runner.invoke(app, ["init", str(ruta), "--forzar"], input=ENTRADA_COMPLETA)

    assert resultado.exit_code == 0, resultado.output
    assert cargar_ficha(ruta).nombre == "Asistente de trámites"


def test_init_en_una_carpeta_crea_el_archivo_estandar(tmp_path):
    resultado = runner.invoke(app, ["init", str(tmp_path)], input=ENTRADA_COMPLETA)

    assert resultado.exit_code == 0, resultado.output
    assert (tmp_path / "algorithm-card.yaml").is_file()


def test_init_cancelado_a_mitad_no_crea_archivo(tmp_path):
    ruta = tmp_path / "algorithm-card.yaml"

    resultado = runner.invoke(app, ["init", str(ruta)], input=respuestas("Solo el nombre"))

    assert resultado.exit_code != 0
    assert not ruta.exists()


def test_init_informa_si_no_puede_escribir(tmp_path, monkeypatch):
    def falla(*_args):
        raise ArchivoFichaError("No se pudo escribir «x».")

    monkeypatch.setattr(cli, "guardar_ficha", falla)

    resultado = runner.invoke(app, ["init", str(tmp_path / "f.yaml")], input=ENTRADA_COMPLETA)

    assert resultado.exit_code == 1
    assert "No se pudo escribir" in resultado.output


def test_init_sin_codigo_reutilizado_no_pregunta_el_detalle(tmp_path):
    ruta = tmp_path / "algorithm-card.yaml"

    resultado = runner.invoke(app, ["init", str(ruta)], input=ENTRADA_COMPLETA)

    assert resultado.exit_code == 0, resultado.output
    assert "Sistema de origen" not in resultado.output
    ficha = cargar_ficha(ruta)
    assert ficha.usa_codigo_reutilizado is False
    assert ficha.codigo_reutilizado is None
    assert ficha.area_responsable_objeciones == "Oficina de Atención al Ciudadano"
    assert ficha.plazo_respuesta_objeciones == "15 días hábiles"


def test_init_con_codigo_reutilizado_pregunta_cada_sistema_de_origen(tmp_path):
    ruta = tmp_path / "algorithm-card.yaml"
    detalle = respuestas(
        "y",
        "Sistema A", "Módulo de autenticación", "Ahorrar tiempo", "y",
        "Sistema B", "Motor de reglas", "Coherencia con decisiones previas", "n",
    )  # fmt: skip
    entrada = ENTRADA_COMPLETA.replace("Entidad Ejemplo\nn\n", f"Entidad Ejemplo\n{detalle}", 1)

    resultado = runner.invoke(app, ["init", str(ruta)], input=entrada)

    assert resultado.exit_code == 0, resultado.output
    ficha = cargar_ficha(ruta)
    assert ficha.usa_codigo_reutilizado is True
    assert [o.sistema_origen for o in ficha.codigo_reutilizado] == ["Sistema A", "Sistema B"]
    assert ficha.codigo_reutilizado[1].razones == "Coherencia con decisiones previas"
    assert runner.invoke(app, ["validate", str(ruta)]).exit_code == 0


def test_init_acepta_si_en_espanol(tmp_path):
    ruta = tmp_path / "algorithm-card.yaml"
    entrada = ENTRADA_COMPLETA.replace("\ny\n", "\nSí\n", 1)

    resultado = runner.invoke(app, ["init", str(ruta)], input=entrada)

    assert resultado.exit_code == 0, resultado.output
    assert cargar_ficha(ruta).usa_datos_personales is True


# ---------------------------------------------------------------- classify

CARPETA_BENEFICIOS = Path(__file__).parents[1] / "examples" / "beneficios"
EJEMPLO_BENEFICIOS = CARPETA_BENEFICIOS / "algorithm-card.yaml"

# Art. 6 (3 preguntas) y art. 13 (7 preguntas). Todas "no" salvo las que se indiquen.
NO3 = ["n"] * 3
NO7 = ["n"] * 7


def copiar(tmp_path: Path, origen: Path) -> Path:
    destino = tmp_path / "algorithm-card.yaml"
    destino.write_text(origen.read_text(encoding="utf-8"), encoding="utf-8")
    return destino


def copiar_beneficios(tmp_path: Path) -> Path:
    """Copia el ejemplo completo: la ficha y su análisis de impacto (que trae el resumen)."""
    ficha = copiar(tmp_path, EJEMPLO_BENEFICIOS)
    analisis = CARPETA_BENEFICIOS / "impact-assessment.md"
    (tmp_path / "impact-assessment.md").write_text(
        analisis.read_text(encoding="utf-8"), encoding="utf-8"
    )
    return ficha


@pytest.fixture
def ficha_sin_clasificar(tmp_path) -> Path:
    return copiar(tmp_path, EJEMPLO_CHATBOT)


def test_classify_cubierto_pero_sin_mayor_exigencia(ficha_sin_clasificar):
    entrada = respuestas("s", "n", "n", *NO7)

    resultado = runner.invoke(app, ["classify", str(ficha_sin_clasificar)], input=entrada)

    assert resultado.exit_code == 0, resultado.output
    assert "está cubierto por la directiva" in resultado.output
    assert "no es de mayor exigencia" in resultado.output
    assert "Documentos requeridos: la ficha algorítmica (art. 9)." in resultado.output
    clasificacion = cargar_ficha(ficha_sin_clasificar).clasificacion
    assert [c.value for c in clasificacion.criterios_alcance] == ["usa_ia"]
    assert clasificacion.categorias_mayor_exigencia == []
    assert runner.invoke(app, ["validate", str(ficha_sin_clasificar)]).exit_code == 0


def test_classify_no_cubierto_no_pregunta_por_mayor_exigencia(ficha_sin_clasificar):
    resultado = runner.invoke(
        app, ["classify", str(ficha_sin_clasificar)], input=respuestas(*NO3)
    )

    assert resultado.exit_code == 0, resultado.output
    assert "no cumple ninguno de los tres criterios" in resultado.output
    assert "Paso 2 de 2" not in resultado.output
    assert "Documentos requeridos" not in resultado.output
    clasificacion = cargar_ficha(ficha_sin_clasificar).clasificacion
    assert clasificacion.esta_cubierto is False


def test_classify_mayor_exigencia_lista_los_documentos_requeridos(ficha_sin_clasificar):
    entrada = respuestas("s", "n", "n", "sí", *["n"] * 6)  # IA + beneficios

    resultado = runner.invoke(app, ["classify", str(ficha_sin_clasificar)], input=entrada)

    assert resultado.exit_code == 0, resultado.output
    assert "es de mayor exigencia (art. 13)" in resultado.output
    assert "D007-ART13-I" in resultado.output
    for letra in "ABCDEF":
        assert f"[ ] D007-ART13-{letra}:" in resultado.output
    assert "falta: informacion_adicional.criterios_decision" in resultado.output
    assert "D007-ART13-P2" in resultado.output
    clasificacion = cargar_ficha(ficha_sin_clasificar).clasificacion
    assert [c.value for c in clasificacion.categorias_mayor_exigencia] == ["beneficios"]


def test_classify_cambia_lo_que_valida_validate(ficha_sin_clasificar):
    # Antes de clasificar, validate no exige la información adicional (solo avisa).
    antes = runner.invoke(app, ["validate", str(ficha_sin_clasificar)])
    assert antes.exit_code == 0
    assert "aún no está clasificado" in antes.output

    runner.invoke(
        app,
        ["classify", str(ficha_sin_clasificar)],
        input=respuestas("s", "n", "n", "s", *["n"] * 6),
    )
    despues = runner.invoke(app, ["validate", str(ficha_sin_clasificar)])

    assert despues.exit_code == 1
    assert MENSAJE_FALTA_ART13 in despues.output
    for letra in "ABCDEF":
        assert f"[D007-ART13-{letra}]" in despues.output


def test_classify_sobre_una_ficha_completa_marca_todo_cumplido(tmp_path):
    ruta = copiar_beneficios(tmp_path)
    entrada = respuestas("s", "s", "n", "s", "s", *["n"] * 5)

    resultado = runner.invoke(app, ["classify", str(ruta)], input=entrada)

    assert resultado.exit_code == 0, resultado.output
    assert "[x] D007-ART13-C:" in resultado.output
    assert "falta:" not in resultado.output
    assert runner.invoke(app, ["validate", str(ruta)]).exit_code == 0


def test_classify_vuelve_a_clasificar_y_sobrescribe(ficha_sin_clasificar):
    runner.invoke(
        app, ["classify", str(ficha_sin_clasificar)], input=respuestas("s", "n", "n", *NO7)
    )
    runner.invoke(app, ["classify", str(ficha_sin_clasificar)], input=respuestas(*NO3))

    assert cargar_ficha(ficha_sin_clasificar).clasificacion.esta_cubierto is False


def test_classify_repregunta_si_la_respuesta_no_es_si_o_no(ficha_sin_clasificar):
    entrada = respuestas("quizás", "s", "n", "n", *NO7)

    resultado = runner.invoke(app, ["classify", str(ficha_sin_clasificar)], input=entrada)

    assert resultado.exit_code == 0, resultado.output
    assert "responda «s» (sí) o «n» (no)" in resultado.output
    assert cargar_ficha(ficha_sin_clasificar).clasificacion.esta_cubierto is True


def test_classify_sin_ficha_sale_con_1(tmp_path):
    resultado = runner.invoke(app, ["classify", str(tmp_path / "no-existe.yaml")])

    assert resultado.exit_code == 1
    assert "No se encontró el archivo" in resultado.output


def test_classify_con_ficha_invalida_sale_con_1_y_no_la_modifica(tmp_path):
    ruta = tmp_path / "algorithm-card.yaml"
    ruta.write_text("nombre: Solo el nombre\n", encoding="utf-8")

    resultado = runner.invoke(app, ["classify", str(ruta)])

    assert resultado.exit_code == 1
    assert "[D007-ART9] El campo «objetivo» es obligatorio." in resultado.output
    assert ruta.read_text(encoding="utf-8") == "nombre: Solo el nombre\n"


def test_classify_cancelado_a_mitad_no_modifica_la_ficha(ficha_sin_clasificar):
    original = ficha_sin_clasificar.read_bytes()

    resultado = runner.invoke(
        app, ["classify", str(ficha_sin_clasificar)], input=respuestas("s", "n")
    )

    assert resultado.exit_code != 0
    assert ficha_sin_clasificar.read_bytes() == original


def test_classify_acepta_una_carpeta(ficha_sin_clasificar):
    resultado = runner.invoke(
        app, ["classify", str(ficha_sin_clasificar.parent)], input=respuestas(*NO3)
    )

    assert resultado.exit_code == 0, resultado.output


def test_classify_informa_si_no_puede_escribir(ficha_sin_clasificar, monkeypatch):
    def falla(*_args):
        raise ArchivoFichaError("No se pudo escribir «x».")

    monkeypatch.setattr(cli, "guardar_ficha", falla)

    resultado = runner.invoke(
        app, ["classify", str(ficha_sin_clasificar)], input=respuestas(*NO3)
    )

    assert resultado.exit_code == 1
    assert "No se pudo escribir" in resultado.output


# ------------------------------------------------- validate según el nivel


def test_validate_mayor_exigencia_completa_sale_con_0(tmp_path):
    ruta = copiar_beneficios(tmp_path)

    resultado = runner.invoke(app, ["validate", str(ruta)])

    assert resultado.exit_code == 0
    assert "D007-ART13: información adicional de mayor exigencia" in resultado.output
    assert "Aviso" not in resultado.output


def test_validate_mayor_exigencia_sin_analisis_de_impacto_sale_con_1(tmp_path):
    # Sin impact-assessment.md y sin resumen en la ficha, falta el literal c) del art. 13.
    ruta = copiar(tmp_path, EJEMPLO_BENEFICIOS)

    resultado = runner.invoke(app, ["validate", str(ruta)])

    assert resultado.exit_code == 1
    assert (
        "[D007-ART13-C] Falta información sobre el análisis de impacto algorítmico"
        in resultado.output
    )
    assert "D007-ART13-A" not in resultado.output


def test_validate_acepta_el_resumen_de_impacto_escrito_en_la_ficha(tmp_path):
    ruta = copiar(tmp_path, EJEMPLO_BENEFICIOS)
    texto = ruta.read_text(encoding="utf-8").replace(
        "informacion_adicional:\n",
        "informacion_adicional:\n  resumen_analisis_impacto: Resumen escrito en la ficha.\n",
    )
    ruta.write_text(texto, encoding="utf-8")

    assert runner.invoke(app, ["validate", str(ruta)]).exit_code == 0


# ------------------------------------------------------------- impact init


def test_impact_init_crea_la_plantilla_junto_a_la_ficha(ficha_sin_clasificar):
    resultado = runner.invoke(app, ["impact", "init", str(ficha_sin_clasificar)])

    assert resultado.exit_code == 0, resultado.output
    analisis = ficha_sin_clasificar.parent / "impact-assessment.md"
    texto = analisis.read_text(encoding="utf-8")
    assert "Análisis de impacto algorítmico: Asistente virtual de trámites" in texto
    for titulo in ("Riesgos", "Sesgos", "Afectaciones diferenciadas", "Revisión humana"):
        assert f"## {titulo}" in texto
    assert "Plantilla creada" in resultado.output
    assert "Resumen publicable" in resultado.output


def test_impact_init_acepta_una_carpeta(ficha_sin_clasificar):
    resultado = runner.invoke(app, ["impact", "init", str(ficha_sin_clasificar.parent)])

    assert resultado.exit_code == 0, resultado.output
    assert (ficha_sin_clasificar.parent / "impact-assessment.md").is_file()


def test_impact_init_no_sobrescribe_sin_forzar(ficha_sin_clasificar):
    analisis = ficha_sin_clasificar.parent / "impact-assessment.md"
    analisis.write_text("mi trabajo", encoding="utf-8")

    resultado = runner.invoke(app, ["impact", "init", str(ficha_sin_clasificar)])

    assert resultado.exit_code == 1
    assert "--forzar" in resultado.output
    assert analisis.read_text(encoding="utf-8") == "mi trabajo"


def test_impact_init_con_forzar_sobrescribe(ficha_sin_clasificar):
    analisis = ficha_sin_clasificar.parent / "impact-assessment.md"
    analisis.write_text("mi trabajo", encoding="utf-8")

    resultado = runner.invoke(app, ["impact", "init", str(ficha_sin_clasificar), "--forzar"])

    assert resultado.exit_code == 0, resultado.output
    assert "## Riesgos" in analisis.read_text(encoding="utf-8")


def test_impact_init_sin_ficha_valida_no_crea_nada(tmp_path):
    resultado = runner.invoke(app, ["impact", "init", str(tmp_path / "no-existe.yaml")])

    assert resultado.exit_code == 1
    assert "No se encontró el archivo" in resultado.output
    assert not (tmp_path / "impact-assessment.md").exists()


def test_impact_init_informa_si_no_puede_escribir(ficha_sin_clasificar, monkeypatch):
    def falla(*_args):
        raise ArchivoFichaError("No se pudo escribir «x».")

    monkeypatch.setattr(cli, "crear_plantilla", falla)

    resultado = runner.invoke(app, ["impact", "init", str(ficha_sin_clasificar)])

    assert resultado.exit_code == 1
    assert "No se pudo escribir" in resultado.output


def test_impact_sin_subcomando_muestra_la_ayuda():
    resultado = runner.invoke(app, ["impact"])

    assert "init" in resultado.output
    assert "Análisis de impacto" in resultado.output


def test_validate_detecta_las_secciones_vacias_de_la_plantilla(ficha_sin_clasificar):
    # Prueba del paso 3.2: «validate detecta secciones vacías».
    runner.invoke(app, ["impact", "init", str(ficha_sin_clasificar)])

    resultado = runner.invoke(app, ["validate", str(ficha_sin_clasificar)])

    assert resultado.exit_code == 1
    assert "análisis de impacto" in resultado.output
    assert "(art. 14)" in resultado.output
    for titulo in ("Resumen publicable", "Riesgos", "Sesgos", "Revisión humana"):
        assert f"La sección «{titulo}» de «impact-assessment.md» está vacía" in resultado.output


def test_validate_de_un_sistema_de_mayor_exigencia_con_plantilla_sin_editar_lista_ambos_problemas(
    ficha_sin_clasificar,
):
    runner.invoke(
        app,
        ["classify", str(ficha_sin_clasificar)],
        input=respuestas("s", "n", "n", "s", *["n"] * 6),
    )
    runner.invoke(app, ["impact", "init", str(ficha_sin_clasificar)])

    resultado = runner.invoke(app, ["validate", str(ficha_sin_clasificar)])

    assert resultado.exit_code == 1
    assert MENSAJE_FALTA_ART13 in resultado.output
    assert "[D007-ART13-C]" in resultado.output
    assert "está incompleto (art. 14)" in resultado.output


def test_completar_la_plantilla_deja_el_sistema_validable(tmp_path):
    # Se parte del ejemplo completo y se vuelve a generar la plantilla en blanco.
    ruta = copiar_beneficios(tmp_path)
    assert runner.invoke(app, ["validate", str(ruta)]).exit_code == 0

    runner.invoke(app, ["impact", "init", str(ruta), "--forzar"])

    assert runner.invoke(app, ["validate", str(ruta)]).exit_code == 1


def test_classify_sugiere_la_plantilla_si_falta_el_analisis_de_impacto(ficha_sin_clasificar):
    entrada = respuestas("s", "n", "n", "s", *["n"] * 6)

    resultado = runner.invoke(app, ["classify", str(ficha_sin_clasificar)], input=entrada)

    assert "tk impact init" in resultado.output


def test_classify_reconoce_el_resumen_del_archivo_de_impacto(tmp_path):
    ruta = copiar_beneficios(tmp_path)

    resultado = runner.invoke(
        app, ["classify", str(ruta)], input=respuestas("s", "s", "n", "s", "s", *["n"] * 5)
    )

    assert "[x] D007-ART13-C:" in resultado.output
    assert "tk impact init" not in resultado.output


def test_classify_no_falla_si_el_archivo_de_impacto_no_se_puede_leer(ficha_sin_clasificar):
    (ficha_sin_clasificar.parent / "impact-assessment.md").write_bytes(
        "Trámite".encode("latin-1")
    )

    resultado = runner.invoke(
        app,
        ["classify", str(ficha_sin_clasificar)],
        input=respuestas("s", "n", "n", "s", *["n"] * 6),
    )

    assert resultado.exit_code == 0, resultado.output
    assert "[ ] D007-ART13-C:" in resultado.output


def test_validate_informa_si_el_archivo_de_impacto_no_se_puede_leer(ficha_sin_clasificar):
    (ficha_sin_clasificar.parent / "impact-assessment.md").write_bytes(
        "Trámite".encode("latin-1")
    )

    resultado = runner.invoke(app, ["validate", str(ficha_sin_clasificar)])

    assert resultado.exit_code == 1
    assert "UTF-8" in resultado.output


# ----------------------------------------------------------------- publish


def test_publish_genera_la_pagina_y_los_datos_junto_a_la_ficha(tmp_path):
    ruta = copiar_beneficios(tmp_path)

    resultado = runner.invoke(app, ["publish", str(ruta)])

    assert resultado.exit_code == 0, resultado.output
    publico = tmp_path / "public"
    assert (publico / "index.html").is_file()
    assert (publico / "ficha.json").is_file()
    assert (publico / "ficha.schema.json").is_file()
    assert "Publicación generada" in resultado.output
    assert "sitio web oficial" in resultado.output


def test_publish_incluye_el_resumen_del_analisis_de_impacto_en_la_pagina(tmp_path):
    ruta = copiar_beneficios(tmp_path)

    runner.invoke(app, ["publish", str(ruta)])

    html = (tmp_path / "public" / "index.html").read_text(encoding="utf-8")
    assert "Se encontró que los hogares sin ingresos formales" in html


def test_publish_en_una_carpeta_de_salida_elegida(tmp_path):
    ruta = copiar_beneficios(tmp_path)
    salida = tmp_path / "sitio" / "transparencia"

    resultado = runner.invoke(app, ["publish", str(ruta), "--salida", str(salida)])

    assert resultado.exit_code == 0, resultado.output
    assert (salida / "index.html").is_file()
    assert not (tmp_path / "public").exists()


def test_publish_acepta_una_carpeta_y_usa_el_directorio_actual_por_defecto(tmp_path, monkeypatch):
    copiar_beneficios(tmp_path)
    monkeypatch.chdir(tmp_path)

    resultado = runner.invoke(app, ["publish"])

    assert resultado.exit_code == 0, resultado.output
    assert (tmp_path / "public" / "index.html").is_file()


def test_publish_de_un_sistema_sin_clasificar_publica_y_avisa(ficha_sin_clasificar):
    resultado = runner.invoke(app, ["publish", str(ficha_sin_clasificar)])

    assert resultado.exit_code == 0, resultado.output
    assert (ficha_sin_clasificar.parent / "public" / "index.html").is_file()
    assert "aún no está clasificado" in resultado.output


def test_publish_no_publica_una_ficha_invalida(tmp_path):
    ruta = tmp_path / "algorithm-card.yaml"
    ruta.write_text("nombre: Solo el nombre\n", encoding="utf-8")

    resultado = runner.invoke(app, ["publish", str(ruta)])

    assert resultado.exit_code == 1
    assert "[D007-ART9] El campo «objetivo» es obligatorio." in resultado.output
    assert not (tmp_path / "public").exists()


def test_publish_no_publica_un_sistema_de_mayor_exigencia_incompleto(tmp_path):
    ruta = copiar(tmp_path, EJEMPLO_BENEFICIOS)  # sin el resumen del análisis de impacto

    resultado = runner.invoke(app, ["publish", str(ruta)])

    assert resultado.exit_code == 1
    assert "[D007-ART13-C]" in resultado.output
    assert not (tmp_path / "public").exists()


def test_publish_no_publica_si_el_analisis_de_impacto_tiene_secciones_vacias(tmp_path):
    ruta = copiar_beneficios(tmp_path)
    analisis = tmp_path / "impact-assessment.md"
    antes_de_la_seccion = analisis.read_text(encoding="utf-8").split("## Revisión humana")[0]
    analisis.write_text(antes_de_la_seccion + "## Revisión humana\n", encoding="utf-8")

    resultado = runner.invoke(app, ["publish", str(ruta)])

    assert resultado.exit_code == 1
    assert "«Revisión humana»" in resultado.output
    assert not (tmp_path / "public").exists()


def test_publish_informa_si_no_puede_escribir(tmp_path, monkeypatch):
    ruta = copiar_beneficios(tmp_path)

    def falla(*_args):
        raise ArchivoFichaError("No se pudo escribir en «x».")

    monkeypatch.setattr(cli, "publicar", falla)

    resultado = runner.invoke(app, ["publish", str(ruta)])

    assert resultado.exit_code == 1
    assert "No se pudo escribir" in resultado.output


def test_el_recorrido_completo_init_classify_impact_validate_publish(tmp_path):
    ruta = tmp_path / "algorithm-card.yaml"
    assert runner.invoke(app, ["init", str(ruta)], input=ENTRADA_COMPLETA).exit_code == 0
    runner.invoke(
        app, ["classify", str(ruta)], input=respuestas("s", "n", "n", "s", *["n"] * 6)
    )
    assert runner.invoke(app, ["validate", str(ruta)]).exit_code == 1

    runner.invoke(app, ["impact", "init", str(ruta)])
    assert runner.invoke(app, ["publish", str(ruta)]).exit_code == 1  # todo vacío: no publica


def test_validate_clasificada_sin_mayor_exigencia_no_avisa(ficha_sin_clasificar):
    runner.invoke(
        app, ["classify", str(ficha_sin_clasificar)], input=respuestas("s", "n", "n", *NO7)
    )

    resultado = runner.invoke(app, ["validate", str(ficha_sin_clasificar)])

    assert resultado.exit_code == 0
    assert "Aviso" not in resultado.output


@pytest.mark.parametrize(
    ("comando", "texto"),
    [("init", "Crea una ficha algorítmica"), ("validate", "Valida la ficha")],
)
def test_los_comandos_tienen_ayuda_en_espanol(comando, texto):
    resultado = runner.invoke(app, [comando, "--help"])

    assert resultado.exit_code == 0
    assert texto in resultado.output


# ------------------------------------------- validate: salida explícita


def test_validate_lista_los_requisitos_verificados_y_aclara_sus_limites():
    resultado = runner.invoke(app, ["validate", str(EJEMPLO_CHATBOT)])

    assert resultado.exit_code == 0
    assert "está completa" in resultado.output
    assert "Requisitos verificados:" in resultado.output
    assert "D007-ART9: ficha algorítmica completa" in resultado.output
    assert "D007-ART11: declaración sobre código reutilizado: no lo reutiliza" in resultado.output
    assert "D007-ART12: canal de objeciones" in resultado.output
    assert "D007-ART13" not in resultado.output
    assert "no evalúa si es correcta ni certifica el cumplimiento legal" in resultado.output


def test_validate_de_mayor_exigencia_lista_art_13_y_art_14_e_indica_la_clasificacion(tmp_path):
    carpeta = tmp_path / "proyecto"
    shutil.copytree(CARPETA_BENEFICIOS, carpeta)

    resultado = runner.invoke(app, ["validate", str(carpeta)])

    assert resultado.exit_code == 0, resultado.output
    assert "D007-ART11: código reutilizado: se informaron 1 sistema de origen" in resultado.output
    assert "D007-ART13: información adicional de mayor exigencia" in resultado.output
    assert "D007-ART14: análisis de impacto" in resultado.output
    assert "Clasificación: el sistema es de mayor exigencia (art. 13)" in resultado.output


def test_validate_cuenta_varios_sistemas_de_origen_y_el_art_10(tmp_path):
    ruta = tmp_path / "algorithm-card.yaml"
    datos = yaml.safe_load(EJEMPLO_CHATBOT.read_text(encoding="utf-8"))
    origen = {"sistema_origen": "A", "funcionalidades": "B", "razones": "C"}
    datos.update(
        usa_codigo_reutilizado=True,
        codigo_reutilizado=[origen, origen],
        estado="suspension",
        motivo_estado="Se detectaron sesgos",
        fecha_decision_estado="2026-03-01",
    )
    ruta.write_text(yaml.safe_dump(datos, allow_unicode=True), encoding="utf-8")

    resultado = runner.invoke(app, ["validate", str(ruta)])

    assert resultado.exit_code == 0, resultado.output
    assert "se informaron 2 sistemas de origen" in resultado.output
    assert "D007-ART10: motivo y fecha" in resultado.output


def test_validate_describe_la_clasificacion_de_un_sistema_no_exigente(tmp_path):
    ruta = copiar(tmp_path, EJEMPLO_CHATBOT)
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    datos["clasificacion"] = {
        "criterios_alcance": ["usa_ia"],
        "categorias_mayor_exigencia": [],
    }
    ruta.write_text(yaml.safe_dump(datos, allow_unicode=True), encoding="utf-8")

    resultado = runner.invoke(app, ["validate", str(ruta)])

    assert "Clasificación: el sistema está cubierto y no es de mayor exigencia" in (
        resultado.output
    )


def test_validate_describe_un_sistema_fuera_del_alcance(tmp_path):
    ruta = copiar(tmp_path, EJEMPLO_CHATBOT)
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    datos["clasificacion"] = {"criterios_alcance": [], "categorias_mayor_exigencia": []}
    ruta.write_text(yaml.safe_dump(datos, allow_unicode=True), encoding="utf-8")

    resultado = runner.invoke(app, ["validate", str(ruta)])

    assert "Clasificación: el sistema no está cubierto por la directiva (art. 6)." in (
        resultado.output
    )


# ------------------------------------------------------------------ migrate

FICHA_ANTIGUA = """\
nombre: Asistente antiguo
objetivo: Orientar
funcion: Responder
estado: implementacion
usa_datos_personales: false
tipos_de_datos: [texto]
desarrollador: interno
contacto_objeciones: objeciones@example.org
plazo_objeciones: 5 días hábiles
contacto_informacion: info@example.org
version: 1.0.0
fecha_actualizacion: 2026-01-15
"""

FICHA_ANTIGUA_MAYOR_EXIGENCIA = FICHA_ANTIGUA + """\
clasificacion:
  criterios_alcance: [usa_ia]
  categorias_mayor_exigencia: [beneficios]
informacion_adicional:
  procedimiento_objeciones:
    plazos: Diez días hábiles
    canales: Correo
    autoridades: Comité de revisión
    resultados: Confirmar o corregir la decisión
"""


def escribir(tmp_path: Path, texto: str) -> Path:
    ruta = tmp_path / "algorithm-card.yaml"
    ruta.write_text(texto, encoding="utf-8")
    return ruta


def test_validate_de_una_ficha_antigua_explica_que_falta_y_sugiere_migrate(tmp_path):
    ruta = escribir(tmp_path, FICHA_ANTIGUA)

    resultado = runner.invoke(app, ["validate", str(ruta)])

    assert resultado.exit_code == 1
    assert "[D007-ART12] El campo «area_responsable_objeciones» es obligatorio." in (
        resultado.output
    )
    assert "[D007-ART11] El campo «usa_codigo_reutilizado» es obligatorio." in resultado.output
    assert f"tk migrate {ruta}" in resultado.output


def test_un_error_que_no_es_de_una_ficha_antigua_no_sugiere_migrate(tmp_path):
    texto = EJEMPLO_CHATBOT.read_text(encoding="utf-8").replace("nombre:", "x:", 1)
    ruta = escribir(tmp_path, texto)

    resultado = runner.invoke(app, ["validate", str(ruta)])

    assert resultado.exit_code == 1
    assert "tk migrate" not in resultado.output


def test_migrate_pregunta_solo_lo_nuevo_y_deja_la_ficha_valida(tmp_path):
    ruta = escribir(tmp_path, FICHA_ANTIGUA)
    entrada = respuestas("n", "Oficina de Atención", "15 días hábiles")

    resultado = runner.invoke(app, ["migrate", str(ruta)], input=entrada)

    assert resultado.exit_code == 0, resultado.output
    assert "Nombre del sistema" not in resultado.output
    ficha = cargar_ficha(ruta)
    assert ficha.usa_codigo_reutilizado is False
    assert ficha.area_responsable_objeciones == "Oficina de Atención"
    assert ficha.plazo_respuesta_objeciones == "15 días hábiles"
    assert ficha.nombre == "Asistente antiguo"
    assert runner.invoke(app, ["validate", str(ruta)]).exit_code == 0


def test_migrate_guarda_una_copia_de_la_version_anterior(tmp_path):
    ruta = escribir(tmp_path, FICHA_ANTIGUA)

    resultado = runner.invoke(
        app, ["migrate", str(ruta)], input=respuestas("n", "Oficina", "15 días")
    )

    respaldo = tmp_path / "algorithm-card.yaml.bak"
    assert respaldo.read_text(encoding="utf-8") == FICHA_ANTIGUA
    assert "algorithm-card.yaml.bak" in resultado.output
    assert "se pierden los comentarios" in resultado.output


def test_migrate_acepta_una_carpeta(tmp_path):
    escribir(tmp_path, FICHA_ANTIGUA)

    resultado = runner.invoke(
        app, ["migrate", str(tmp_path)], input=respuestas("n", "Oficina", "15 días")
    )

    assert resultado.exit_code == 0, resultado.output


def test_migrate_con_codigo_reutilizado_pide_el_detalle(tmp_path):
    ruta = escribir(tmp_path, FICHA_ANTIGUA)
    entrada = respuestas(
        "s", "Sistema A", "Módulo de reglas", "Ahorrar tiempo", "n", "Oficina", "15 días"
    )

    resultado = runner.invoke(app, ["migrate", str(ruta)], input=entrada)

    assert resultado.exit_code == 0, resultado.output
    ficha = cargar_ficha(ruta)
    assert ficha.usa_codigo_reutilizado is True
    assert ficha.codigo_reutilizado[0].sistema_origen == "Sistema A"


def test_migrate_mueve_el_procedimiento_de_objeciones_y_propone_lo_que_ya_decia(tmp_path):
    ruta = escribir(tmp_path, FICHA_ANTIGUA_MAYOR_EXIGENCIA)
    # Se acepta la propuesta (Enter) para el área y el plazo de respuesta.
    entrada = respuestas("n", "", "")

    resultado = runner.invoke(app, ["migrate", str(ruta)], input=entrada)

    assert resultado.exit_code == 0, resultado.output
    assert "resultados_objeciones" in resultado.output
    assert "Se eliminó «informacion_adicional.procedimiento_objeciones»" in resultado.output
    ficha = cargar_ficha(ruta)
    assert ficha.area_responsable_objeciones == "Comité de revisión"
    assert ficha.plazo_respuesta_objeciones == "Diez días hábiles"
    assert ficha.informacion_adicional.resultados_objeciones == "Confirmar o corregir la decisión"


def test_migrate_sin_datos_por_preguntar_solo_mueve_el_procedimiento_antiguo(tmp_path):
    texto = (
        FICHA_ANTIGUA_MAYOR_EXIGENCIA
        + "usa_codigo_reutilizado: false\n"
        + "area_responsable_objeciones: Oficina\n"
        + "plazo_respuesta_objeciones: 15 días\n"
    )
    ruta = escribir(tmp_path, texto)

    resultado = runner.invoke(app, ["migrate", str(ruta)])

    assert resultado.exit_code == 0, resultado.output
    assert "Faltan datos" not in resultado.output
    ficha = cargar_ficha(ruta)
    assert ficha.area_responsable_objeciones == "Oficina"
    assert ficha.informacion_adicional.resultados_objeciones == "Confirmar o corregir la decisión"


def test_migrate_no_toca_una_ficha_que_ya_esta_al_dia(tmp_path):
    ruta = copiar(tmp_path, EJEMPLO_CHATBOT)

    resultado = runner.invoke(app, ["migrate", str(ruta)])

    assert resultado.exit_code == 0
    assert "ya está al día" in resultado.output
    assert not (tmp_path / "algorithm-card.yaml.bak").exists()


def test_migrate_no_modifica_el_archivo_si_quedan_otros_errores(tmp_path):
    texto = FICHA_ANTIGUA.replace("contacto_informacion: info@example.org\n", "")
    ruta = escribir(tmp_path, texto)

    resultado = runner.invoke(
        app, ["migrate", str(ruta)], input=respuestas("n", "Oficina", "15 días")
    )

    assert resultado.exit_code == 1
    assert "«contacto_informacion» es obligatorio" in resultado.output
    assert "No se modificó el archivo" in resultado.output
    assert ruta.read_text(encoding="utf-8") == texto
    assert not (tmp_path / "algorithm-card.yaml.bak").exists()


def test_migrate_archivo_inexistente_sale_con_1(tmp_path):
    resultado = runner.invoke(app, ["migrate", str(tmp_path / "no-existe.yaml")])

    assert resultado.exit_code == 1
    assert "No se encontró el archivo" in resultado.output


def test_migrate_con_una_ficha_que_no_es_un_conjunto_de_campos_sale_con_1(tmp_path):
    ruta = escribir(tmp_path, "- uno\n- dos\n")

    resultado = runner.invoke(app, ["migrate", str(ruta)])

    assert resultado.exit_code == 1
    assert "debe ser un conjunto de campos" in resultado.output


def test_migrate_informa_si_no_puede_escribir(tmp_path, monkeypatch):
    ruta = escribir(tmp_path, FICHA_ANTIGUA)

    def falla(*_args, **_kwargs):
        raise OSError("disco lleno")

    monkeypatch.setattr(cli.shutil, "copyfile", falla)

    resultado = runner.invoke(
        app, ["migrate", str(ruta)], input=respuestas("n", "Oficina", "15 días")
    )

    assert resultado.exit_code == 1
    assert "No se pudo actualizar" in resultado.output
    assert ruta.read_text(encoding="utf-8") == FICHA_ANTIGUA
