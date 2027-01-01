"""La acción de GitHub y el workflow de CI: estructura y comportamiento ante fichas rotas."""

import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from transparencia_kit.cli import app

RAIZ = Path(__file__).parents[1]
ACCION = RAIZ / "action.yml"
CI = RAIZ / ".github" / "workflows" / "ci.yml"
runner = CliRunner()


def cargar(ruta: Path) -> dict:
    return yaml.safe_load(ruta.read_text(encoding="utf-8"))


def test_la_accion_es_compuesta_e_instala_desde_su_propio_repositorio():
    accion = cargar(ACCION)

    assert accion["runs"]["using"] == "composite"
    assert set(accion["inputs"]) == {"ruta", "estricto", "python-version"}
    pasos = accion["runs"]["steps"]
    instalar = next(p for p in pasos if p["name"] == "Instalar transparencia-kit")
    assert "github.action_path" in instalar["env"]["RUTA_DE_LA_ACCION"]


def test_la_accion_no_interpola_entradas_dentro_de_los_scripts():
    # Una entrada interpolada en `run:` permitiría inyectar comandos desde un pull request.
    for paso in cargar(ACCION)["runs"]["steps"]:
        assert "${{" not in paso.get("run", ""), paso["name"]


def test_el_workflow_de_ci_prueba_la_accion_con_una_ficha_correcta_y_una_rota():
    ci = cargar(CI)

    assert ci["permissions"] == {"contents": "read"}
    pasos = ci["jobs"]["ejemplos"]["steps"]
    rutas = [p["with"]["ruta"] for p in pasos if p.get("uses") == "./"]
    assert rutas == ["examples/chatbot", "examples/beneficios"]
    assert any("examples/ficha-rota" in p.get("run", "") for p in pasos)


def test_una_ficha_correcta_pasa_y_una_rota_falla():
    correcta = runner.invoke(app, ["validate", str(RAIZ / "examples" / "chatbot")])
    rota = runner.invoke(app, ["validate", str(RAIZ / "examples" / "ficha-rota")])

    assert correcta.exit_code == 0
    assert rota.exit_code == 1
    assert "[D007-ART9] El campo «objetivo» es obligatorio." in rota.output


@pytest.mark.parametrize(("estricto", "codigo"), [("false", 0), ("true", 1)])
def test_el_script_de_la_accion_respeta_el_modo_estricto(estricto, codigo):
    # Ejecuta el mismo script del paso «Validar la ficha»; el chatbot de ejemplo no está
    # clasificado, así que solo en modo estricto el aviso lo hace fallar.
    paso = next(p for p in cargar(ACCION)["runs"]["steps"] if p["name"] == "Validar la ficha")
    tk = Path(sys.executable).parent / "tk"
    resultado = subprocess.run(
        ["bash", "-c", paso["run"].replace("tk validate", f"{tk} validate")],
        env={
            "RUTA_DE_LA_FICHA": str(RAIZ / "examples" / "chatbot"),
            "MODO_ESTRICTO": estricto,
            "PATH": "/usr/bin:/bin",
        },
        capture_output=True,
        text=True,
        check=False,
    )

    assert resultado.returncode == codigo, resultado.stdout + resultado.stderr
