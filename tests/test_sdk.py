import asyncio
import contextvars
from datetime import date

import pytest

from transparencia_kit.sdk import (
    AVISO_POR_DEFECTO,
    AvisoChatbot,
    Bitacora,
    EstadoObjecion,
    GestorObjeciones,
    RepositorioObjeciones,
    ResultadoRevision,
    con_aviso,
    decision_actual,
    log_decision,
)
from transparencia_kit.sdk.aviso import ErrorAviso
from transparencia_kit.sdk.bitacora import OCULTO, ErrorBitacora
from transparencia_kit.sdk.objeciones import (
    DatoInvalido,
    DecisionNoEncontrada,
    ErrorObjecion,
    ObjecionNoEncontrada,
    TransicionInvalida,
    sumar_dias_habiles,
)

# ---------------------------------------------------------------- art. 15: aviso


def test_la_primera_respuesta_de_una_conversacion_siempre_lleva_el_aviso():
    aviso = AvisoChatbot()

    respuesta = aviso.aplicar("c1", "Hola, ¿en qué puedo ayudarle?")

    assert respuesta.startswith(AVISO_POR_DEFECTO)
    assert respuesta.endswith("Hola, ¿en qué puedo ayudarle?")


def test_las_respuestas_siguientes_no_repiten_el_aviso():
    aviso = AvisoChatbot()
    aviso.aplicar("c1", "primera")

    assert aviso.aplicar("c1", "segunda") == "segunda"


def test_cada_conversacion_recibe_su_propio_aviso():
    aviso = AvisoChatbot()
    aviso.aplicar("c1", "a")

    assert aviso.aplicar("c2", "b").startswith(AVISO_POR_DEFECTO)


@pytest.mark.parametrize("conversacion", [None, ""])
def test_sin_identificador_de_conversacion_el_aviso_se_antepone_siempre(conversacion):
    aviso = AvisoChatbot()

    assert aviso.aplicar(conversacion, "a").startswith(AVISO_POR_DEFECTO)
    assert aviso.aplicar(conversacion, "b").startswith(AVISO_POR_DEFECTO)


def test_si_se_olvida_una_conversacion_antigua_se_vuelve_a_informar():
    aviso = AvisoChatbot(max_conversaciones=2)
    for conversacion in ("c1", "c2", "c3"):  # c1 se descarta
        aviso.aplicar(conversacion, "x")

    assert aviso.aplicar("c1", "y").startswith(AVISO_POR_DEFECTO)
    assert aviso.aplicar("c3", "z") == "z"


def test_una_conversacion_activa_no_se_descarta_antes_que_las_inactivas():
    aviso = AvisoChatbot(max_conversaciones=2)
    aviso.aplicar("c1", "x")
    aviso.aplicar("c2", "x")
    aviso.aplicar("c1", "x")  # c1 vuelve a ser la más reciente
    aviso.aplicar("c3", "x")  # se descarta c2

    assert aviso.aplicar("c1", "y") == "y"
    assert aviso.aplicar("c2", "y").startswith(AVISO_POR_DEFECTO)


def test_el_texto_del_aviso_se_puede_personalizar():
    assert AvisoChatbot("  Soy un robot.  ").aplicar("c", "Hola") == "Soy un robot.\n\nHola"


@pytest.mark.parametrize("texto", ["", "   ", None])
def test_el_aviso_no_puede_estar_vacio(texto):
    with pytest.raises(ErrorAviso, match=r"\[D007-ART15\].*no puede estar vacío"):
        AvisoChatbot(texto)


def test_el_maximo_de_conversaciones_debe_ser_positivo():
    with pytest.raises(ErrorAviso, match="max_conversaciones"):
        AvisoChatbot(max_conversaciones=0)


def test_el_decorador_con_aviso_en_una_funcion_sincrona():
    aviso = AvisoChatbot()

    @con_aviso(aviso)
    def responder(conversacion_id: str, mensaje: str) -> str:
        return f"eco: {mensaje}"

    assert responder("c1", "hola").startswith(AVISO_POR_DEFECTO)
    assert responder(conversacion_id="c1", mensaje="otra") == "eco: otra"
    assert responder.__name__ == "responder"


def test_el_decorador_con_aviso_en_una_funcion_async():
    aviso = AvisoChatbot()

    @con_aviso(aviso, conversacion="sesion")
    async def responder(sesion: str) -> str:
        return "hola"

    assert asyncio.run(responder("s1")).startswith(AVISO_POR_DEFECTO)
    assert asyncio.run(responder("s1")) == "hola"


def test_el_decorador_con_aviso_exige_el_parametro_de_la_conversacion():
    with pytest.raises(ErrorAviso, match="no tiene un parámetro «conversacion_id»"):

        @con_aviso(AvisoChatbot())
        def responder(mensaje: str) -> str:
            return mensaje


# ------------------------------------------------------------------- bitácora


def test_registrar_y_obtener_una_decision():
    bitacora = Bitacora()

    decision = bitacora.registrar("calcular", "2.0.0", {"ingresos": 100}, {"puntaje": 0.7})
    leida = bitacora.obtener(decision.id)

    assert leida == decision
    assert leida.version_modelo == "2.0.0"
    assert leida.entrada == {"ingresos": 100}
    assert leida.salida == {"puntaje": 0.7}
    assert leida.fecha.tzinfo is not None


def test_obtener_una_decision_inexistente_devuelve_none():
    assert Bitacora().obtener("no-existe") is None


def test_la_bitacora_en_archivo_sobrevive_a_un_reinicio(tmp_path):
    ruta = tmp_path / "bitacora.sqlite"
    primera = Bitacora(ruta)
    decision = primera.registrar("f", "1.0.0", {"a": "ñ"}, "ok")
    primera.cerrar()

    assert Bitacora(ruta).obtener(decision.id).entrada == {"a": "ñ"}


def test_los_valores_no_serializables_se_guardan_como_texto():
    decision = Bitacora().registrar("f", "1", {"dia": date(2026, 1, 15)}, None)

    assert decision.entrada == {"dia": "2026-01-15"}


def test_log_decision_registra_entrada_salida_version_y_fecha():
    bitacora = Bitacora()

    @log_decision(bitacora, version_modelo="3.1.0")
    def calcular(ingresos: float, personas: int = 1) -> float:
        return ingresos / personas

    assert calcular(900.0, personas=3) == 300.0  # el valor devuelto no cambia
    decision = bitacora.obtener(decision_actual())

    assert decision.version_modelo == "3.1.0"
    assert decision.entrada == {"ingresos": 900.0, "personas": 3}
    assert decision.salida == 300.0
    assert decision.funcion.endswith("calcular")


def test_log_decision_registra_los_valores_por_defecto_de_la_entrada():
    bitacora = Bitacora()

    @log_decision(bitacora, version_modelo="1", nombre="mi-decision")
    def f(a: int, b: int = 5) -> int:
        return a + b

    f(1)
    decision = bitacora.obtener(decision_actual())

    assert decision.entrada == {"a": 1, "b": 5}
    assert decision.funcion == "mi-decision"


def test_cada_llamada_genera_un_registro_distinto():
    bitacora = Bitacora()

    @log_decision(bitacora, version_modelo="1")
    def f(x: int) -> int:
        return x

    f(1)
    primero = decision_actual()
    f(2)
    segundo = decision_actual()

    assert primero != segundo
    assert bitacora.obtener(primero).entrada == {"x": 1}
    assert bitacora.obtener(segundo).entrada == {"x": 2}


def test_ocultar_reemplaza_los_parametros_sensibles():
    bitacora = Bitacora()

    @log_decision(bitacora, version_modelo="1", ocultar=("cedula",))
    def f(cedula: str, ingresos: int) -> int:
        return ingresos

    f("123456", 10)
    decision = bitacora.obtener(decision_actual())

    assert decision.entrada == {"cedula": OCULTO, "ingresos": 10}
    assert "123456" not in str(decision)


def test_ocultar_un_parametro_que_no_existe_es_un_error():
    with pytest.raises(ErrorBitacora, match="no tiene los parámetros.*cedula"):

        @log_decision(Bitacora(), version_modelo="1", ocultar=("cedula",))
        def f(ingresos: int) -> int:
            return ingresos


@pytest.mark.parametrize("version", ["", "  "])
def test_la_version_del_modelo_es_obligatoria(version):
    with pytest.raises(ErrorBitacora, match="versión del modelo"):
        log_decision(Bitacora(), version_modelo=version)


def test_log_decision_en_una_funcion_async():
    bitacora = Bitacora()

    @log_decision(bitacora, version_modelo="1")
    async def f(x: int) -> int:
        return x * 2

    async def flujo() -> tuple[int, str]:
        resultado = await f(4)
        return resultado, decision_actual()

    resultado, decision_id = asyncio.run(flujo())

    assert resultado == 8
    assert bitacora.obtener(decision_id).salida == 8


def test_si_la_funcion_falla_no_se_registra_nada_y_la_excepcion_se_propaga():
    bitacora = Bitacora()

    @log_decision(bitacora, version_modelo="1")
    def f() -> int:
        raise ZeroDivisionError("boom")

    contexto = contextvars.Context()  # vacío: sin IDs de otras pruebas
    with pytest.raises(ZeroDivisionError):
        contexto.run(f)
    assert contexto.run(decision_actual) is None


def test_decision_actual_es_none_si_no_hubo_decisiones_en_el_contexto():
    assert contextvars.Context().run(decision_actual) is None


def test_si_la_bitacora_falla_la_decision_no_se_entrega_sin_registro():
    bitacora = Bitacora()

    @log_decision(bitacora, version_modelo="1")
    def f() -> int:
        return 1

    bitacora.cerrar()

    with pytest.raises(ErrorBitacora, match=r"\[D007-ART12\] No se pudo registrar la decisión"):
        f()
    with pytest.raises(ErrorBitacora, match="No se pudo consultar la bitácora"):
        bitacora.obtener("x")


def test_no_se_puede_abrir_una_bitacora_en_una_ruta_inexistente(tmp_path):
    with pytest.raises(ErrorBitacora, match="No se pudo abrir la bitácora"):
        Bitacora(tmp_path / "no" / "existe" / "b.sqlite")


# ------------------------------------------------------------------ objeciones

LUNES = date(2026, 6, 1)  # 2026-06-01 es lunes


@pytest.mark.parametrize(
    ("desde", "dias", "festivos", "esperado"),
    [
        (LUNES, 1, (), date(2026, 6, 2)),
        (LUNES, 5, (), date(2026, 6, 8)),  # salta el fin de semana
        (date(2026, 6, 5), 1, (), date(2026, 6, 8)),  # viernes → lunes
        (date(2026, 6, 6), 1, (), date(2026, 6, 8)),  # sábado → lunes
        (LUNES, 2, {date(2026, 6, 2)}, date(2026, 6, 4)),  # un festivo no cuenta
        (LUNES, 0, (), LUNES),
    ],
)
def test_sumar_dias_habiles(desde, dias, festivos, esperado):
    assert sumar_dias_habiles(desde, dias, festivos) == esperado


class Reloj:
    def __init__(self, hoy: date) -> None:
        self.hoy = hoy

    def __call__(self) -> date:
        return self.hoy


@pytest.fixture
def reloj() -> Reloj:
    return Reloj(LUNES)


@pytest.fixture
def bitacora() -> Bitacora:
    return Bitacora()


@pytest.fixture
def decision_id(bitacora) -> str:
    return bitacora.registrar("calcular", "1.0.0", {"x": 1}, {"puntaje": 0.2}).id


@pytest.fixture
def gestor(bitacora, reloj) -> GestorObjeciones:
    return GestorObjeciones(bitacora, plazo_respuesta_dias_habiles=10, reloj=reloj)


def test_flujo_completo_decision_objecion_revision_respuesta(gestor, decision_id, reloj):
    objecion = gestor.presentar(decision_id, "El puntaje no refleja mi ingreso", "ana@example.org")

    assert objecion.estado is EstadoObjecion.RECIBIDA
    assert objecion.decision_id == decision_id
    assert objecion.fecha_presentacion == LUNES
    assert objecion.fecha_limite == date(2026, 6, 15)  # 10 días hábiles después

    en_revision = gestor.iniciar_revision(objecion.id, "Carlos Ruiz")
    assert en_revision.estado is EstadoObjecion.EN_REVISION
    assert en_revision.revisor == "Carlos Ruiz"

    reloj.hoy = date(2026, 6, 9)
    resuelta = gestor.responder(
        objecion.id, "Carlos Ruiz", ResultadoRevision.CORREGIDA, "Se corrigió su ingreso."
    )

    assert resuelta.estado is EstadoObjecion.RESUELTA
    assert resuelta.resultado is ResultadoRevision.CORREGIDA
    assert resuelta.respuesta == "Se corrigió su ingreso."
    assert resuelta.fecha_respuesta == date(2026, 6, 9)
    assert gestor.consultar(objecion.id) == resuelta


def test_se_puede_responder_directamente_sin_iniciar_la_revision(gestor, decision_id):
    objecion = gestor.presentar(decision_id, "Motivo", "ana@example.org")

    resuelta = gestor.responder(objecion.id, "Carlos", "confirmada", "Se confirma la decisión.")

    assert resuelta.resultado is ResultadoRevision.CONFIRMADA


def test_el_contacto_puede_ser_otro_medio_que_no_sea_correo(gestor, decision_id):
    assert gestor.presentar(decision_id, "Motivo", "Celular 300 000 0000").contacto == (
        "Celular 300 000 0000"
    )


def test_objetar_una_decision_inexistente_falla_citando_el_art_12(gestor):
    with pytest.raises(DecisionNoEncontrada, match=r"\[D007-ART12\] No existe una decisión"):
        gestor.presentar("no-existe", "Motivo", "ana@example.org")


@pytest.mark.parametrize(
    ("campo", "argumentos"),
    [
        ("decision_id", ("", "Motivo", "a@b.co")),
        ("motivo", ("D", "   ", "a@b.co")),
        ("contacto", ("D", "Motivo", "")),
        ("motivo", ("D", None, "a@b.co")),
    ],
)
def test_presentar_exige_los_tres_datos(gestor, campo, argumentos):
    with pytest.raises(DatoInvalido, match=f"«{campo}» es obligatorio"):
        gestor.presentar(*argumentos)


def test_un_correo_mal_escrito_se_rechaza(gestor, decision_id):
    with pytest.raises(DatoInvalido, match="parece un correo electrónico pero no es válido"):
        gestor.presentar(decision_id, "Motivo", "ana@")


def test_consultar_una_objecion_inexistente(gestor):
    with pytest.raises(ObjecionNoEncontrada, match="No existe una objeción"):
        gestor.consultar("no-existe")


def test_una_objecion_resuelta_no_puede_modificarse(gestor, decision_id):
    objecion = gestor.presentar(decision_id, "Motivo", "ana@example.org")
    gestor.responder(objecion.id, "Carlos", "confirmada", "Se confirma.")

    with pytest.raises(TransicionInvalida, match="ya fue resuelta"):
        gestor.responder(objecion.id, "Carlos", "corregida", "Otra respuesta")
    with pytest.raises(TransicionInvalida, match="solo puede iniciarse sobre una objeción"):
        gestor.iniciar_revision(objecion.id, "Carlos")


def test_no_se_puede_iniciar_la_revision_dos_veces(gestor, decision_id):
    objecion = gestor.presentar(decision_id, "Motivo", "ana@example.org")
    gestor.iniciar_revision(objecion.id, "Carlos")

    with pytest.raises(TransicionInvalida, match="«en_revision»"):
        gestor.iniciar_revision(objecion.id, "Otro revisor")


def test_la_respuesta_exige_un_revisor_y_una_explicacion(gestor, decision_id):
    objecion = gestor.presentar(decision_id, "Motivo", "ana@example.org")

    with pytest.raises(DatoInvalido, match="«revisor» es obligatorio"):
        gestor.responder(objecion.id, "", "confirmada", "Respuesta")
    with pytest.raises(DatoInvalido, match="«respuesta» es obligatorio"):
        gestor.responder(objecion.id, "Carlos", "confirmada", " ")
    with pytest.raises(DatoInvalido, match="«revisor» es obligatorio"):
        gestor.iniciar_revision(objecion.id, "")


def test_el_resultado_debe_ser_uno_de_los_permitidos(gestor, decision_id):
    objecion = gestor.presentar(decision_id, "Motivo", "ana@example.org")

    with pytest.raises(DatoInvalido, match="uno de: confirmada, corregida, nueva_evaluacion"):
        gestor.responder(objecion.id, "Carlos", "ignorada", "Respuesta")


def test_responder_una_objecion_inexistente(gestor):
    with pytest.raises(ObjecionNoEncontrada):
        gestor.responder("no-existe", "Carlos", "confirmada", "Respuesta")


def test_objeciones_sin_resolver_y_vencidas(gestor, decision_id, reloj):
    a = gestor.presentar(decision_id, "A", "a@example.org")
    b = gestor.presentar(decision_id, "B", "b@example.org")
    gestor.responder(b.id, "Carlos", "confirmada", "Respuesta")

    assert [o.id for o in gestor.sin_resolver()] == [a.id]
    assert gestor.vencidas() == []

    reloj.hoy = date(2026, 6, 15)  # el último día del plazo todavía no está vencido
    assert gestor.vencidas() == []

    reloj.hoy = date(2026, 6, 16)
    assert [o.id for o in gestor.vencidas()] == [a.id]
    assert not gestor.consultar(b.id).vencida(reloj.hoy)  # ya resuelta


def test_los_festivos_se_descuentan_del_plazo(bitacora, decision_id, reloj):
    gestor = GestorObjeciones(
        bitacora, 1, festivos={date(2026, 6, 2)}, reloj=reloj
    )

    assert gestor.presentar(decision_id, "Motivo", "a@example.org").fecha_limite == date(
        2026, 6, 3
    )


@pytest.mark.parametrize("plazo", [0, -3, True, "10", 2.5])
def test_el_plazo_debe_ser_un_entero_positivo_de_dias_habiles(bitacora, plazo):
    with pytest.raises(DatoInvalido, match="plazo_respuesta_dias_habiles"):
        GestorObjeciones(bitacora, plazo)


def test_las_objeciones_persisten_en_un_archivo(tmp_path, bitacora, decision_id, reloj):
    ruta = tmp_path / "objeciones.sqlite"
    repositorio = RepositorioObjeciones(ruta)
    gestor = GestorObjeciones(bitacora, 10, repositorio=repositorio, reloj=reloj)
    objecion = gestor.presentar(decision_id, "Motivo", "ana@example.org")
    repositorio.cerrar()

    reabierto = GestorObjeciones(
        bitacora, 10, repositorio=RepositorioObjeciones(ruta), reloj=reloj
    )

    assert reabierto.consultar(objecion.id) == objecion


def test_errores_del_almacen_de_objeciones(tmp_path, bitacora, decision_id, reloj):
    with pytest.raises(ErrorObjecion, match="No se pudo abrir el almacén"):
        RepositorioObjeciones(tmp_path / "no" / "existe" / "o.sqlite")

    repositorio = RepositorioObjeciones()
    gestor = GestorObjeciones(bitacora, 10, repositorio=repositorio, reloj=reloj)
    repositorio.cerrar()
    with pytest.raises(ErrorObjecion, match="No se pudo guardar la objeción"):
        gestor.presentar(decision_id, "Motivo", "ana@example.org")


def test_el_repositorio_lista_todas_las_objeciones_o_solo_las_pendientes(
    bitacora, decision_id, reloj
):
    repositorio = RepositorioObjeciones()
    gestor = GestorObjeciones(bitacora, 10, repositorio=repositorio, reloj=reloj)
    a = gestor.presentar(decision_id, "A", "a@example.org")
    b = gestor.presentar(decision_id, "B", "b@example.org")
    gestor.responder(b.id, "Carlos", "confirmada", "Respuesta")

    assert {o.id for o in repositorio.listar()} == {a.id, b.id}
    assert [o.id for o in repositorio.listar(sin_resolver=True)] == [a.id]
