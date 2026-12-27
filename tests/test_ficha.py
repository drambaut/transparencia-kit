from datetime import date, timedelta

import pytest

from transparencia_kit.ficha import (
    REQUISITO_FICHA,
    EstadoSistema,
    Ficha,
    FichaInvalidaError,
    _traducir_error,
)

CAMPOS_OBLIGATORIOS = [
    "nombre",
    "objetivo",
    "funcion",
    "estado",
    "usa_datos_personales",
    "tipos_de_datos",
    "desarrollador",
    "contacto_objeciones",
    "contacto_informacion",
    "version",
    "fecha_actualizacion",
]


@pytest.fixture
def datos_validos() -> dict:
    return {
        "nombre": "Asistente virtual de trámites",
        "objetivo": "Orientar a la ciudadanía sobre trámites.",
        "funcion": "Responde preguntas frecuentes en lenguaje natural.",
        "estado": "en_produccion",
        "usa_datos_personales": True,
        "tipos_de_datos": ["nombre", "correo electrónico"],
        "desarrollador": "Entidad Ejemplo",
        "contacto_objeciones": "objeciones@entidad.gov.co",
        "contacto_informacion": "info@entidad.gov.co",
        "version": "1.0.0",
        "fecha_actualizacion": "2026-01-15",
    }


def errores_de(datos: object) -> list[str]:
    with pytest.raises(FichaInvalidaError) as info:
        Ficha.desde_diccionario(datos)
    return info.value.errores


def test_ficha_valida(datos_validos):
    ficha = Ficha.desde_diccionario(datos_validos)

    assert ficha.nombre == "Asistente virtual de trámites"
    assert ficha.estado is EstadoSistema.EN_PRODUCCION
    assert ficha.fecha_actualizacion == date(2026, 1, 15)
    assert ficha.tipos_de_datos == ["nombre", "correo electrónico"]


def test_ficha_valida_sin_datos_personales(datos_validos):
    datos_validos.update(usa_datos_personales=False, tipos_de_datos=[])

    assert Ficha.desde_diccionario(datos_validos).tipos_de_datos == []


def test_acepta_fecha_como_objeto_date(datos_validos):
    datos_validos["fecha_actualizacion"] = date.today()

    assert Ficha.desde_diccionario(datos_validos).fecha_actualizacion == date.today()


def test_limpia_espacios_y_normaliza_correo(datos_validos):
    datos_validos["nombre"] = "  Asistente  "
    datos_validos["contacto_informacion"] = "Info@Entidad.GOV.co"

    ficha = Ficha.desde_diccionario(datos_validos)

    assert ficha.nombre == "Asistente"
    assert ficha.contacto_informacion.endswith("@entidad.gov.co")


@pytest.mark.parametrize("campo", CAMPOS_OBLIGATORIOS)
def test_campo_faltante(datos_validos, campo):
    del datos_validos[campo]

    assert errores_de(datos_validos) == [
        f"[{REQUISITO_FICHA}] El campo «{campo}» es obligatorio."
    ]


@pytest.mark.parametrize("campo", ["nombre", "objetivo", "funcion", "desarrollador"])
@pytest.mark.parametrize("vacio", ["", "   "])
def test_texto_vacio(datos_validos, campo, vacio):
    datos_validos[campo] = vacio

    assert errores_de(datos_validos) == [
        f"[{REQUISITO_FICHA}] El campo «{campo}» no puede estar vacío."
    ]


def test_texto_con_tipo_incorrecto(datos_validos):
    datos_validos["nombre"] = 123

    assert errores_de(datos_validos) == [f"[{REQUISITO_FICHA}] El campo «nombre» debe ser texto."]


def test_estado_no_permitido(datos_validos):
    datos_validos["estado"] = "experimental"

    (error,) = errores_de(datos_validos)

    assert error.startswith(f"[{REQUISITO_FICHA}] El campo «estado» no es un valor permitido")
    for estado in EstadoSistema:
        assert estado.value in error


@pytest.mark.parametrize("campo", ["contacto_objeciones", "contacto_informacion"])
@pytest.mark.parametrize("correo", ["sin-arroba", "a@", "@dominio.co", "dos@@dominio.co"])
def test_correo_mal_formado(datos_validos, campo, correo):
    datos_validos[campo] = correo

    assert errores_de(datos_validos) == [
        f"[{REQUISITO_FICHA}] El campo «{campo}» no es un correo electrónico válido "
        "(ejemplo: nombre@entidad.gov.co)."
    ]


def test_datos_personales_sin_tipos(datos_validos):
    datos_validos["tipos_de_datos"] = []

    assert errores_de(datos_validos) == [
        f"[{REQUISITO_FICHA}] El campo «tipos_de_datos» debe indicar al menos un tipo de dato "
        "cuando el sistema usa datos personales."
    ]


def test_tipos_de_datos_con_elemento_vacio(datos_validos):
    datos_validos["tipos_de_datos"] = ["nombre", ""]

    assert errores_de(datos_validos) == [
        f"[{REQUISITO_FICHA}] El campo «tipos_de_datos.1» no puede estar vacío."
    ]


def test_tipos_de_datos_no_es_lista(datos_validos):
    datos_validos["tipos_de_datos"] = "nombre"

    assert errores_de(datos_validos) == [
        f"[{REQUISITO_FICHA}] El campo «tipos_de_datos» debe ser una lista."
    ]


def test_usa_datos_personales_no_booleano(datos_validos):
    datos_validos["usa_datos_personales"] = "quizás"

    assert errores_de(datos_validos) == [
        f"[{REQUISITO_FICHA}] El campo «usa_datos_personales» debe ser verdadero o falso "
        "(true/false)."
    ]


@pytest.mark.parametrize("version", ["1.0", "v1.0.0", "uno", "1.0.0-beta"])
def test_version_mal_formada(datos_validos, version):
    datos_validos["version"] = version

    assert errores_de(datos_validos) == [
        f"[{REQUISITO_FICHA}] El campo «version» debe tener formato MAYOR.MENOR.PARCHE "
        "(por ejemplo, 1.0.0)."
    ]


def test_version_con_tipo_incorrecto(datos_validos):
    datos_validos["version"] = 1.0

    assert errores_de(datos_validos) == [f"[{REQUISITO_FICHA}] El campo «version» debe ser texto."]


@pytest.mark.parametrize("fecha", ["15/01/2026", "ayer", "2026-13-40"])
def test_fecha_mal_formada(datos_validos, fecha):
    datos_validos["fecha_actualizacion"] = fecha

    assert errores_de(datos_validos) == [
        f"[{REQUISITO_FICHA}] El campo «fecha_actualizacion» debe ser una fecha con formato "
        "AAAA-MM-DD."
    ]


def test_fecha_con_tipo_incorrecto(datos_validos):
    datos_validos["fecha_actualizacion"] = ["2026-01-15"]

    assert errores_de(datos_validos) == [
        f"[{REQUISITO_FICHA}] El campo «fecha_actualizacion» debe ser una fecha con formato "
        "AAAA-MM-DD."
    ]


def test_fecha_futura(datos_validos):
    datos_validos["fecha_actualizacion"] = (date.today() + timedelta(days=1)).isoformat()

    assert errores_de(datos_validos) == [
        f"[{REQUISITO_FICHA}] El campo «fecha_actualizacion» no puede ser una fecha futura."
    ]


def test_campo_desconocido(datos_validos):
    datos_validos["nombre_"] = "typo"

    assert errores_de(datos_validos) == [
        f"[{REQUISITO_FICHA}] El campo «nombre_» no es un campo reconocido de la ficha."
    ]


def test_reporta_todos_los_errores_juntos(datos_validos):
    del datos_validos["nombre"]
    datos_validos["estado"] = "otro"
    datos_validos["contacto_informacion"] = "malo"

    with pytest.raises(FichaInvalidaError) as info:
        Ficha.desde_diccionario(datos_validos)

    assert len(info.value.errores) == 3
    mensaje = str(info.value)
    assert mensaje.startswith("La ficha algorítmica no es válida:")
    for error in info.value.errores:
        assert f"  - {error}" in mensaje


@pytest.mark.parametrize("entrada", [None, "texto", ["lista"], 42])
def test_entrada_que_no_es_diccionario(entrada):
    assert errores_de(entrada) == [
        f"[{REQUISITO_FICHA}] La ficha debe ser un conjunto de campos (clave: valor)."
    ]


def test_error_desconocido_tiene_mensaje_generico():
    error = {"loc": ("nombre",), "type": "tipo_nuevo", "msg": "algo raro"}

    assert _traducir_error(error) == (
        f"[{REQUISITO_FICHA}] El campo «nombre» no es válido (algo raro)."
    )
