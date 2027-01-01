from datetime import date

import pytest
from fastapi import FastAPI, Header, HTTPException
from fastapi.testclient import TestClient

from transparencia_kit.sdk import AvisoChatbot, Bitacora, GestorObjeciones
from transparencia_kit.sdk.objeciones import ErrorObjecion
from transparencia_kit.sdk.web import _http, crear_router_aviso, crear_router_objeciones

REVISOR = {"x-revisor": "token-valido"}


def revisor_autenticado(x_revisor: str = Header(default="")) -> str:
    if x_revisor != "token-valido":
        raise HTTPException(401, "Credenciales no válidas.")
    return "Carlos Ruiz"


@pytest.fixture
def bitacora() -> Bitacora:
    return Bitacora()


@pytest.fixture
def decision_id(bitacora) -> str:
    return bitacora.registrar("calcular", "1.0.0", {"x": 1}, {"puntaje": 0.2}).id


@pytest.fixture
def gestor(bitacora) -> GestorObjeciones:
    return GestorObjeciones(bitacora, 10, reloj=lambda: date(2026, 6, 1))


def cliente(gestor, *, con_revisor=True) -> TestClient:
    app = FastAPI()
    app.include_router(crear_router_aviso(AvisoChatbot("Soy un sistema automatizado.")))
    dependencia = revisor_autenticado if con_revisor else None
    app.include_router(crear_router_objeciones(gestor, dependencia_revisor=dependencia))
    return TestClient(app)


def presentar(c, decision_id, **cambios):
    datos = {"decision_id": decision_id, "motivo": "No estoy de acuerdo", "contacto": "a@b.co"}
    return c.post("/objeciones", json=datos | cambios)


def test_get_aviso_entrega_el_texto_para_mostrarlo_antes_de_la_interaccion(gestor):
    respuesta = cliente(gestor).get("/aviso")

    assert respuesta.status_code == 200
    assert respuesta.json() == {"aviso": "Soy un sistema automatizado."}


def test_presentar_una_objecion_devuelve_201_con_id_estado_y_plazo(gestor, decision_id):
    respuesta = presentar(cliente(gestor), decision_id)

    assert respuesta.status_code == 201
    cuerpo = respuesta.json()
    assert cuerpo["estado"] == "recibida"
    assert cuerpo["decision_id"] == decision_id
    assert cuerpo["fecha_limite"] == "2026-06-15"
    assert "contacto" not in cuerpo  # la respuesta pública no expone el contacto
    assert "revisor" not in cuerpo


def test_la_persona_consulta_el_estado_con_el_id_de_su_objecion(gestor, decision_id):
    c = cliente(gestor)
    objecion_id = presentar(c, decision_id).json()["id"]

    respuesta = c.get(f"/objeciones/{objecion_id}")

    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "recibida"


def test_objetar_una_decision_que_no_existe_da_404_en_español(gestor):
    respuesta = presentar(cliente(gestor), "no-existe")

    assert respuesta.status_code == 404
    assert "[D007-ART12] No existe una decisión" in respuesta.json()["detail"]


def test_consultar_una_objecion_que_no_existe_da_404(gestor):
    assert cliente(gestor).get("/objeciones/no-existe").status_code == 404


def test_datos_invalidos_dan_422(gestor, decision_id):
    c = cliente(gestor)

    en_blanco = presentar(c, decision_id, motivo="   ")
    faltante = c.post("/objeciones", json={"decision_id": decision_id})

    assert en_blanco.status_code == 422
    assert "«motivo» es obligatorio" in en_blanco.json()["detail"]
    assert faltante.status_code == 422


def test_flujo_completo_por_http(gestor, decision_id):
    c = cliente(gestor)
    objecion_id = presentar(c, decision_id).json()["id"]

    revision = c.post(f"/objeciones/{objecion_id}/revision", headers=REVISOR)
    assert revision.status_code == 200
    assert revision.json()["estado"] == "en_revision"
    assert revision.json()["revisor"] == "Carlos Ruiz"

    pendientes = c.get("/objeciones", headers=REVISOR).json()
    assert [o["id"] for o in pendientes] == [objecion_id]
    assert pendientes[0]["contacto"] == "a@b.co"  # el revisor sí ve el contacto

    respuesta = c.post(
        f"/objeciones/{objecion_id}/respuesta",
        headers=REVISOR,
        json={"resultado": "corregida", "respuesta": "Se corrigió su ingreso."},
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "resuelta"

    final = c.get(f"/objeciones/{objecion_id}").json()
    assert final["estado"] == "resuelta"
    assert final["resultado"] == "corregida"
    assert final["respuesta"] == "Se corrigió su ingreso."
    assert c.get("/objeciones", headers=REVISOR).json() == []


def test_responder_dos_veces_da_409(gestor, decision_id):
    c = cliente(gestor)
    objecion_id = presentar(c, decision_id).json()["id"]
    cuerpo = {"resultado": "confirmada", "respuesta": "Se confirma."}
    c.post(f"/objeciones/{objecion_id}/respuesta", headers=REVISOR, json=cuerpo)

    de_nuevo = c.post(f"/objeciones/{objecion_id}/respuesta", headers=REVISOR, json=cuerpo)

    assert de_nuevo.status_code == 409
    assert "ya fue resuelta" in de_nuevo.json()["detail"]


def test_iniciar_la_revision_de_una_objecion_inexistente_da_404(gestor):
    respuesta = cliente(gestor).post("/objeciones/no-existe/revision", headers=REVISOR)

    assert respuesta.status_code == 404


def test_un_resultado_no_permitido_da_422(gestor, decision_id):
    c = cliente(gestor)
    objecion_id = presentar(c, decision_id).json()["id"]

    respuesta = c.post(
        f"/objeciones/{objecion_id}/respuesta",
        headers=REVISOR,
        json={"resultado": "ignorada", "respuesta": "x"},
    )

    assert respuesta.status_code == 422


@pytest.mark.parametrize(
    ("metodo", "ruta"),
    [
        ("get", "/objeciones"),
        ("post", "/objeciones/x/revision"),
        ("post", "/objeciones/x/respuesta"),
    ],
)
def test_las_rutas_del_revisor_exigen_autenticacion(gestor, metodo, ruta):
    c = cliente(gestor)

    sin = getattr(c, metodo)(ruta, **({"json": {}} if metodo == "post" else {}))
    mala = getattr(c, metodo)(
        ruta, headers={"x-revisor": "malo"}, **({"json": {}} if metodo == "post" else {})
    )

    assert sin.status_code == 401
    assert mala.status_code == 401


@pytest.mark.parametrize(
    ("metodo", "ruta"),
    [
        ("get", "/objeciones"),
        ("post", "/objeciones/x/revision"),
        ("post", "/objeciones/x/respuesta"),
    ],
)
def test_sin_dependencia_de_revisor_las_rutas_del_revisor_no_existen(gestor, metodo, ruta):
    c = cliente(gestor, con_revisor=False)

    respuesta = getattr(c, metodo)(ruta, headers=REVISOR)

    assert respuesta.status_code in {404, 405}


def test_sin_dependencia_de_revisor_siguen_las_rutas_publicas(gestor, decision_id):
    c = cliente(gestor, con_revisor=False)

    assert presentar(c, decision_id).status_code == 201


def test_un_error_de_negocio_sin_codigo_especifico_da_400():
    assert _http(ErrorObjecion("x")).status_code == 400

