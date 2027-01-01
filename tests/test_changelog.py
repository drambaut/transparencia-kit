from datetime import date
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from transparencia_kit import changelog
from transparencia_kit.archivo import ArchivoFichaError, cargar_ficha
from transparencia_kit.changelog import (
    Cambio,
    TipoCambio,
    cargar_historial,
    ficha_desactualizada,
    meses_completos,
    registrar_cambio,
    ruta_historial,
)
from transparencia_kit.cli import app
from transparencia_kit.validacion import validar_proyecto

EJEMPLO = Path(__file__).parents[1] / "examples" / "chatbot" / "algorithm-card.yaml"
runner = CliRunner()


def respuestas(*lineas: str) -> str:
    return "\n".join(lineas) + "\n"


@pytest.fixture
def proyecto(tmp_path) -> Path:
    destino = tmp_path / "algorithm-card.yaml"
    destino.write_text(EJEMPLO.read_text(encoding="utf-8"), encoding="utf-8")
    return destino


def cambio(**cambios) -> Cambio:
    datos = {
        "fecha": date(2026, 3, 1),
        "version": "1.1.0",
        "tipo": TipoCambio.PROVEEDORES,
        "descripcion": "Se cambió el proveedor del modelo de lenguaje.",
    }
    return Cambio(**(datos | cambios))


# ------------------------------------------------------------ módulo


def test_los_tipos_de_cambio_son_los_siete_del_art_22():
    assert changelog.TIPOS_DE_CAMBIO == (
        "objetivos",
        "criterios_decision",
        "tipo_de_datos",
        "proveedores",
        "metodologias_entrenamiento",
        "analisis_impacto",
        "medidas_mitigacion",
    )


def test_sin_archivo_el_historial_esta_vacio(tmp_path):
    assert cargar_historial(tmp_path / "changelog.yaml") == []


def test_archivo_vacio_es_un_historial_vacio(tmp_path):
    ruta = tmp_path / "changelog.yaml"
    ruta.write_text("", encoding="utf-8")

    assert cargar_historial(ruta) == []


def test_registrar_y_cargar_conserva_el_orden_y_el_contenido(tmp_path):
    ruta = tmp_path / "carpeta" / "changelog.yaml"
    registrar_cambio(ruta, cambio())
    registrar_cambio(
        ruta, cambio(fecha=date(2026, 4, 1), tipo=TipoCambio.OBJETIVOS, descripcion="Ñandú: «x»")
    )

    cambios = cargar_historial(ruta)

    assert [c.tipo for c in cambios] == [TipoCambio.PROVEEDORES, TipoCambio.OBJETIVOS]
    assert cambios[1].descripcion == "Ñandú: «x»"
    assert "fecha: 2026-03-01" in ruta.read_text(encoding="utf-8")


def test_registrar_informa_si_no_puede_escribir(tmp_path):
    ruta = tmp_path / "es-un-archivo"
    ruta.write_text("x", encoding="utf-8")

    with pytest.raises(ArchivoFichaError, match="No se pudo escribir"):
        registrar_cambio(ruta / "changelog.yaml", cambio())


def test_un_cambio_no_puede_tener_fecha_futura():
    with pytest.raises(ValueError, match="fecha futura"):
        cambio(fecha=date(2030, 1, 1))


@pytest.mark.parametrize(
    ("contenido", "esperado"),
    [
        ("cambios: [{fecha: 2026-01-01, version: 1.0.0, tipo: otro, descripcion: x}]",
         "no es un tipo de cambio permitido; use uno de: objetivos"),
        ("cambios: [{version: 1.0.0, tipo: objetivos, descripcion: x}]",
         "«cambios.0.fecha» es obligatorio"),
        ("cambios: [{fecha: ayer, version: 1.0.0, tipo: objetivos, descripcion: x}]",
         "debe ser una fecha con formato AAAA-MM-DD"),
        ("cambios: [{fecha: 2026-01-01, version: uno, tipo: objetivos, descripcion: x}]",
         "debe tener formato MAYOR.MENOR.PARCHE"),
        ("cambios: [{fecha: 2026-01-01, version: 1.0.0, tipo: objetivos, descripcion: ''}]",
         "debe ser un texto que no esté vacío"),
        ("cambios: [{fecha: 2030-01-01, version: 1.0.0, tipo: objetivos, descripcion: x}]",
         "no puede ser una fecha futura"),
        ("cambios: [{fecha: 2026-01-01, version: 1.0.0, tipo: objetivos, descripcion: x, z: 1}]",
         "«cambios.0.z» no es un campo reconocido"),
        ("cambios: [{fecha: 2026-01-01, version: 1.0.0, tipo: objetivos, descripcion: [a]}]",
         "debe ser un texto que no esté vacío"),
        ("cambios: 5", "«cambios» no es válido"),
    ],
)
def test_historial_invalido_explica_el_problema_citando_el_art_22(tmp_path, contenido, esperado):
    ruta = tmp_path / "changelog.yaml"
    ruta.write_text(contenido, encoding="utf-8")

    with pytest.raises(ArchivoFichaError) as info:
        cargar_historial(ruta)

    assert "[D007-ART22]" in str(info.value)
    assert esperado in str(info.value)


def test_historial_con_yaml_roto(tmp_path):
    ruta = tmp_path / "changelog.yaml"
    ruta.write_text("cambios: [sin cerrar", encoding="utf-8")

    with pytest.raises(ArchivoFichaError, match="no es un YAML válido"):
        cargar_historial(ruta)


def test_historial_ilegible(tmp_path):
    ruta = tmp_path / "changelog.yaml"
    ruta.write_bytes(b"\xff\xfe\x00")

    with pytest.raises(ArchivoFichaError, match="No se pudo leer"):
        cargar_historial(ruta)


@pytest.mark.parametrize(
    ("desde", "hasta", "meses"),
    [
        (date(2026, 1, 15), date(2026, 1, 14), 0),
        (date(2026, 1, 15), date(2026, 2, 14), 0),
        (date(2026, 1, 15), date(2026, 2, 15), 1),
        (date(2026, 1, 15), date(2027, 1, 15), 12),
        (date(2026, 1, 15), date(2027, 2, 10), 12),
        (date(2026, 1, 15), date(2027, 2, 16), 13),
    ],
)
def test_meses_completos(desde, hasta, meses):
    assert meses_completos(desde, hasta) == meses


@pytest.mark.parametrize(
    ("hasta", "avisa"),
    [
        (date(2026, 6, 30), False),
        (date(2027, 1, 14), False),
        (date(2027, 1, 15), False),  # exactamente 12 meses: aún está al día
        (date(2027, 1, 16), True),  # más de 12 meses
        (date(2027, 2, 10), True),
        (date(2028, 1, 15), True),
    ],
)
def test_ficha_desactualizada_solo_despues_de_12_meses(hasta, avisa):
    ficha = cargar_ficha(EJEMPLO)  # actualizada el 2026-01-15

    aviso = ficha_desactualizada(ficha, hasta)

    assert (aviso is not None) is avisa


def test_el_aviso_de_ficha_desactualizada_es_claro():
    aviso = ficha_desactualizada(cargar_ficha(EJEMPLO), date(2027, 3, 20))

    assert aviso.startswith("[D007-ART22]")
    assert "2026-01-15" in aviso
    assert "hace 14 meses" in aviso
    assert "tk changelog add" in aviso


def test_sin_fecha_usa_hoy(hoy_fijo):
    assert ficha_desactualizada(cargar_ficha(EJEMPLO)) is None


# -------------------------------------------------- validate y avisos


def test_validate_avisa_cuando_la_ficha_tiene_mas_de_12_meses(proyecto, monkeypatch):
    monkeypatch.setattr(changelog, "hoy", lambda: date(2027, 3, 1))

    resultado = runner.invoke(app, ["validate", str(proyecto)])

    assert resultado.exit_code == 0
    assert "Aviso: [D007-ART22] La ficha se actualizó por última vez el 2026-01-15" in (
        resultado.output
    )


def test_validate_no_avisa_si_la_ficha_esta_al_dia(proyecto):
    resultado = runner.invoke(app, ["validate", str(proyecto)])

    assert "D007-ART22" not in resultado.output


def test_validate_estricto_falla_con_avisos(proyecto, monkeypatch):
    monkeypatch.setattr(changelog, "hoy", lambda: date(2027, 3, 1))

    resultado = runner.invoke(app, ["validate", str(proyecto), "--estricto"])

    assert resultado.exit_code == 1
    assert "Modo estricto" in resultado.output


def test_validate_estricto_falla_si_no_esta_clasificada(proyecto):
    resultado = runner.invoke(app, ["validate", str(proyecto), "--estricto"])

    assert resultado.exit_code == 1
    assert "no está clasificado" in resultado.output


def test_validate_estricto_pasa_sin_avisos(proyecto):
    datos = yaml.safe_load(proyecto.read_text(encoding="utf-8"))
    datos["clasificacion"] = {"criterios_alcance": ["usa_ia"], "categorias_mayor_exigencia": []}
    proyecto.write_text(yaml.safe_dump(datos, allow_unicode=True), encoding="utf-8")

    resultado = runner.invoke(app, ["validate", str(proyecto), "--estricto"])

    assert resultado.exit_code == 0, resultado.output


def test_en_github_actions_el_aviso_tambien_es_una_anotacion(proyecto, monkeypatch):
    monkeypatch.setattr(changelog, "hoy", lambda: date(2027, 3, 1))
    monkeypatch.setenv("GITHUB_ACTIONS", "true")

    resultado = runner.invoke(app, ["validate", str(proyecto)])

    assert "::warning title=transparencia-kit::[D007-ART22]" in resultado.output


def test_fuera_de_github_actions_no_hay_anotaciones(proyecto, monkeypatch):
    monkeypatch.setattr(changelog, "hoy", lambda: date(2027, 3, 1))
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)

    resultado = runner.invoke(app, ["validate", str(proyecto)])

    assert "::warning" not in resultado.output


def test_validate_incluye_el_historial_entre_lo_verificado(proyecto):
    registrar_cambio(ruta_historial(proyecto), cambio())

    resultado = validar_proyecto(proyecto)

    assert ("D007-ART22", "historial de cambios (changelog.yaml): 1 cambio registrado") in (
        resultado.requisitos_verificados
    )


def test_validate_cuenta_varios_cambios(proyecto):
    registrar_cambio(ruta_historial(proyecto), cambio())
    registrar_cambio(ruta_historial(proyecto), cambio(tipo=TipoCambio.OBJETIVOS))

    assert "2 cambios registrados" in dict(validar_proyecto(proyecto).requisitos_verificados)[
        "D007-ART22"
    ]


def test_validate_sale_con_1_si_el_historial_es_invalido(proyecto):
    ruta_historial(proyecto).write_text("cambios: [{tipo: otro}]", encoding="utf-8")

    resultado = runner.invoke(app, ["validate", str(proyecto)])

    assert resultado.exit_code == 1
    assert "El historial de cambios" in resultado.output


# ------------------------------------------------------ tk changelog


def test_changelog_add_registra_el_cambio_y_actualiza_la_ficha(proyecto):
    resultado = runner.invoke(
        app,
        ["changelog", "add", str(proyecto), "--tipo", "proveedores",
         "--descripcion", "Nuevo proveedor de IA", "--version", "1.1.0"],
    )  # fmt: skip

    assert resultado.exit_code == 0, resultado.output
    (registro,) = cargar_historial(ruta_historial(proyecto))
    assert registro.tipo is TipoCambio.PROVEEDORES
    assert registro.fecha == date(2026, 6, 30)
    assert registro.version == "1.1.0"
    ficha = cargar_ficha(proyecto)
    assert ficha.version == "1.1.0"
    assert ficha.fecha_actualizacion == date(2026, 6, 30)
    assert "sin dilación" in resultado.output
    assert "tk publish" in resultado.output


def test_changelog_add_sin_opciones_pregunta_y_conserva_la_version(proyecto):
    entrada = respuestas("inventado", "objetivos", "Ahora el asistente también orienta sobre pagos")

    resultado = runner.invoke(app, ["changelog", "add", str(proyecto)], input=entrada)

    assert resultado.exit_code == 0, resultado.output
    assert "elija uno de: objetivos" in resultado.output
    (registro,) = cargar_historial(ruta_historial(proyecto))
    assert registro.tipo is TipoCambio.OBJETIVOS
    assert registro.version == "1.0.0"


def test_changelog_add_acepta_una_carpeta(proyecto):
    resultado = runner.invoke(
        app,
        ["changelog", "add", str(proyecto.parent), "--tipo", "objetivos", "--descripcion", "x"],
    )

    assert resultado.exit_code == 0, resultado.output


def test_changelog_add_rechaza_una_version_mal_formada_sin_tocar_nada(proyecto):
    antes = proyecto.read_text(encoding="utf-8")

    resultado = runner.invoke(
        app,
        ["changelog", "add", str(proyecto), "--tipo", "objetivos", "--descripcion", "x",
         "--version", "uno"],
    )  # fmt: skip

    assert resultado.exit_code == 1
    assert "[D007-ART22] El campo «version» debe tener formato MAYOR.MENOR.PARCHE" in (
        resultado.output
    )
    assert proyecto.read_text(encoding="utf-8") == antes
    assert not ruta_historial(proyecto).exists()


def test_changelog_add_rechaza_un_tipo_invalido(proyecto):
    resultado = runner.invoke(
        app, ["changelog", "add", str(proyecto), "--tipo", "otro", "--descripcion", "x"]
    )

    assert resultado.exit_code == 1
    assert "no es un tipo de cambio permitido" in resultado.output


def test_changelog_add_con_ficha_invalida_sale_con_1(tmp_path):
    ruta = tmp_path / "algorithm-card.yaml"
    ruta.write_text("nombre: x\n", encoding="utf-8")

    resultado = runner.invoke(
        app, ["changelog", "add", str(ruta), "--tipo", "objetivos", "--descripcion", "x"]
    )

    assert resultado.exit_code == 1
    assert "no es válida" in resultado.output


def test_changelog_add_con_historial_roto_sale_con_1(proyecto):
    ruta_historial(proyecto).write_text("cambios: 5", encoding="utf-8")

    resultado = runner.invoke(
        app, ["changelog", "add", str(proyecto), "--tipo", "objetivos", "--descripcion", "x"]
    )

    assert resultado.exit_code == 1
    assert "El historial de cambios" in resultado.output


def test_changelog_list_sin_cambios(proyecto):
    resultado = runner.invoke(app, ["changelog", "list", str(proyecto)])

    assert resultado.exit_code == 0
    assert "Aún no hay cambios registrados" in resultado.output
    assert "versión 1.0.0" in resultado.output


def test_changelog_list_muestra_los_cambios_y_avisa_si_esta_desactualizada(
    proyecto, monkeypatch
):
    registrar_cambio(ruta_historial(proyecto), cambio())
    monkeypatch.setattr(changelog, "hoy", lambda: date(2027, 6, 1))

    resultado = runner.invoke(app, ["changelog", "list", str(proyecto)])

    assert resultado.exit_code == 0
    assert "2026-03-01 · v1.1.0 · proveedores: Se cambió el proveedor" in resultado.output
    assert "Aviso: [D007-ART22]" in resultado.output


def test_changelog_list_con_ficha_o_historial_invalidos_sale_con_1(proyecto, tmp_path):
    ruta_historial(proyecto).write_text("cambios: 5", encoding="utf-8")
    roto = tmp_path / "otra" / "algorithm-card.yaml"
    roto.parent.mkdir()
    roto.write_text("nombre: x\n", encoding="utf-8")

    assert runner.invoke(app, ["changelog", "list", str(proyecto)]).exit_code == 1
    assert runner.invoke(app, ["changelog", "list", str(roto)]).exit_code == 1


def test_hoy_devuelve_la_fecha_actual(monkeypatch):
    monkeypatch.undo()  # quita el «hoy» fijo de la prueba

    assert changelog.hoy() == date.today()
