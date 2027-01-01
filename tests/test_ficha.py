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
    "plazo_objeciones",
    "area_responsable_objeciones",
    "plazo_respuesta_objeciones",
    "usa_codigo_reutilizado",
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
        "estado": "implementacion",
        "usa_datos_personales": True,
        "tipos_de_datos": ["nombre", "correo electrónico"],
        "desarrollador": "Entidad Ejemplo",
        "contacto_objeciones": "objeciones@entidad.gov.co",
        "plazo_objeciones": "5 días hábiles",
        "area_responsable_objeciones": "Oficina de Atención al Ciudadano",
        "plazo_respuesta_objeciones": "15 días hábiles",
        "usa_codigo_reutilizado": False,
        "contacto_informacion": "info@entidad.gov.co",
        "version": "1.0.0",
        "fecha_actualizacion": "2026-01-15",
    }


_REQUISITO_ESPERADO = {
    "area_responsable_objeciones": "D007-ART12",
    "plazo_respuesta_objeciones": "D007-ART12",
    "usa_codigo_reutilizado": "D007-ART11",
}


def errores_de(datos: object) -> list[str]:
    with pytest.raises(FichaInvalidaError) as info:
        Ficha.desde_diccionario(datos)
    return info.value.errores


def test_ficha_valida(datos_validos):
    ficha = Ficha.desde_diccionario(datos_validos)

    assert ficha.nombre == "Asistente virtual de trámites"
    assert ficha.estado is EstadoSistema.IMPLEMENTACION
    assert ficha.fecha_actualizacion == date(2026, 1, 15)
    assert ficha.tipos_de_datos == ["nombre", "correo electrónico"]
    assert ficha.plazo_objeciones == "5 días hábiles"


def test_ficha_valida_sin_datos_personales(datos_validos):
    datos_validos.update(usa_datos_personales=False, tipos_de_datos=["texto", "imágenes"])

    assert Ficha.desde_diccionario(datos_validos).tipos_de_datos == ["texto", "imágenes"]


@pytest.mark.parametrize("usa_datos_personales", [True, False])
def test_los_tipos_de_datos_son_obligatorios_aunque_no_haya_datos_personales(
    datos_validos, usa_datos_personales
):
    # Art. 9, literal f): se identifican las categorías de datos que procesa el sistema.
    datos_validos.update(usa_datos_personales=usa_datos_personales, tipos_de_datos=[])

    (error,) = errores_de(datos_validos)

    assert error.startswith(
        f"[{REQUISITO_FICHA}] El campo «tipos_de_datos» debe indicar al menos un tipo de dato"
    )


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

    requisito = _REQUISITO_ESPERADO.get(campo, REQUISITO_FICHA)
    assert errores_de(datos_validos) == [f"[{requisito}] El campo «{campo}» es obligatorio."]


@pytest.mark.parametrize(
    "campo",
    [
        "nombre",
        "objetivo",
        "funcion",
        "desarrollador",
        "plazo_objeciones",
        "area_responsable_objeciones",
        "plazo_respuesta_objeciones",
    ],
)
@pytest.mark.parametrize("vacio", ["", "   "])
def test_texto_vacio(datos_validos, campo, vacio):
    datos_validos[campo] = vacio

    requisito = _REQUISITO_ESPERADO.get(campo, REQUISITO_FICHA)
    assert errores_de(datos_validos) == [f"[{requisito}] El campo «{campo}» no puede estar vacío."]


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
@pytest.mark.parametrize("correo", ["a@", "@dominio.co", "dos@@dominio.co", "nombre@"])
def test_correo_mal_formado(datos_validos, campo, correo):
    datos_validos[campo] = correo

    assert errores_de(datos_validos) == [
        f"[{REQUISITO_FICHA}] El campo «{campo}» parece un correo electrónico pero no es "
        "válido (ejemplo: nombre@entidad.gov.co)."
    ]


@pytest.mark.parametrize("campo", ["contacto_objeciones", "contacto_informacion"])
@pytest.mark.parametrize(
    "medio",
    [
        "Ventanilla de atención al ciudadano, sede central",
        "https://entidad.example.org/objeciones",
        "Línea 018000 123456",
    ],
)
def test_el_contacto_puede_ser_otro_medio_institucional(datos_validos, campo, medio):
    # Art. 9, literales h) e i): «correo electrónico y/o medio de contacto institucional».
    datos_validos[campo] = medio

    assert getattr(Ficha.desde_diccionario(datos_validos), campo) == medio


@pytest.mark.parametrize(
    "estado", ["desarrollo", "implementacion", "suspension", "descontinuacion"]
)
def test_estados_permitidos_segun_el_art_9(datos_validos, estado):
    datos_validos.update(
        estado=estado,
        fecha_estimada_implementacion="2027-06-01",
        motivo_estado="Motivo",
        fecha_decision_estado="2026-03-01",
    )

    assert Ficha.desde_diccionario(datos_validos).estado.value == estado


def test_en_desarrollo_exige_la_fecha_estimada_de_implementacion(datos_validos):
    datos_validos["estado"] = "desarrollo"

    assert errores_de(datos_validos) == [
        f"[{REQUISITO_FICHA}] El campo «fecha_estimada_implementacion» es obligatorio cuando "
        "el sistema está en desarrollo (fecha estimada de paso a implementación)."
    ]


def test_en_implementacion_no_se_exige_fecha_estimada(datos_validos):
    assert Ficha.desde_diccionario(datos_validos).fecha_estimada_implementacion is None


@pytest.mark.parametrize("estado", ["suspension", "descontinuacion"])
def test_suspendido_o_descontinuado_exige_motivo_y_fecha_segun_el_art_10(datos_validos, estado):
    datos_validos["estado"] = estado

    assert errores_de(datos_validos) == [
        "[D007-ART10] El campo «motivo_estado» es obligatorio cuando el sistema está "
        "suspendido o descontinuado.",
        "[D007-ART10] El campo «fecha_decision_estado» es obligatorio cuando el sistema está "
        "suspendido o descontinuado.",
    ]


def test_suspendido_con_motivo_y_fecha_es_valido(datos_validos):
    datos_validos.update(
        estado="suspension",
        motivo_estado="Se detectaron sesgos en las pruebas de seguimiento.",
        fecha_decision_estado="2026-03-01",
    )

    ficha = Ficha.desde_diccionario(datos_validos)

    assert ficha.motivo_estado.startswith("Se detectaron")
    assert ficha.fecha_decision_estado == date(2026, 3, 1)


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
    datos_validos["contacto_informacion"] = "malo@"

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


def test_clasificacion_valida_y_propiedades_derivadas(datos_validos):
    datos_validos["clasificacion"] = {
        "criterios_alcance": ["usa_ia", "es_sda"],
        "categorias_mayor_exigencia": ["beneficios"],
    }

    clasificacion = Ficha.desde_diccionario(datos_validos).clasificacion

    assert clasificacion.esta_cubierto is True
    assert clasificacion.es_mayor_exigencia is True


def test_clasificacion_vacia_es_no_cubierta(datos_validos):
    datos_validos["clasificacion"] = {"criterios_alcance": [], "categorias_mayor_exigencia": []}

    clasificacion = Ficha.desde_diccionario(datos_validos).clasificacion

    assert clasificacion.esta_cubierto is False
    assert clasificacion.es_mayor_exigencia is False


def test_ficha_sin_clasificar_es_valida(datos_validos):
    ficha = Ficha.desde_diccionario(datos_validos)

    assert ficha.clasificacion is None
    assert ficha.informacion_adicional is None


def test_clasificacion_con_valor_no_permitido_lista_las_opciones(datos_validos):
    datos_validos["clasificacion"] = {
        "criterios_alcance": ["magia"],
        "categorias_mayor_exigencia": [],
    }

    (error,) = errores_de(datos_validos)

    assert error.startswith("[D007-ART6, D007-ART13] El campo «clasificacion.criterios_alcance.0»")
    assert "usa_ia, es_sda, rastrea_individuos" in error


def test_clasificacion_incompleta(datos_validos):
    datos_validos["clasificacion"] = {"criterios_alcance": ["usa_ia"]}

    assert errores_de(datos_validos) == [
        "[D007-ART6, D007-ART13] El campo «clasificacion.categorias_mayor_exigencia» "
        "es obligatorio."
    ]


def test_informacion_adicional_con_texto_vacio_cita_el_art_13(datos_validos):
    datos_validos["informacion_adicional"] = {"criterios_decision": "  "}

    assert errores_de(datos_validos) == [
        "[D007-ART13] El campo «informacion_adicional.criterios_decision» no puede estar vacío."
    ]


def test_informacion_adicional_con_campo_desconocido(datos_validos):
    datos_validos["informacion_adicional"] = {"criterio_decision": "typo"}

    assert errores_de(datos_validos) == [
        "[D007-ART13] El campo «informacion_adicional.criterio_decision» no es un campo "
        "reconocido de la ficha."
    ]


def test_informacion_adicional_con_tipo_incorrecto(datos_validos):
    datos_validos["informacion_adicional"] = "texto suelto"

    assert errores_de(datos_validos) == [
        "[D007-ART13] El campo «informacion_adicional» debe ser un conjunto de campos "
        "(clave: valor)."
    ]


def test_informacion_adicional_anidada_acepta_campos_parciales(datos_validos):
    datos_validos["informacion_adicional"] = {
        "resultados_objeciones": "Confirmación o corrección de la decisión",
        "entrenamiento": {"usa_modelos_entrenados": False},
    }

    info = Ficha.desde_diccionario(datos_validos).informacion_adicional

    assert info.resultados_objeciones == "Confirmación o corrección de la decisión"
    assert info.criterios_decision is None
    assert info.entrenamiento.usa_modelos_entrenados is False


def test_error_desconocido_tiene_mensaje_generico():
    error = {"loc": ("nombre",), "type": "tipo_nuevo", "msg": "algo raro"}

    assert _traducir_error(error) == (
        f"[{REQUISITO_FICHA}] El campo «nombre» no es válido (algo raro)."
    )


# ------------------------------------------- art. 11: código reutilizado

ORIGEN = {
    "sistema_origen": "Sistema de subsidios 2024",
    "funcionalidades": "Módulo de cálculo de puntajes",
    "razones": "Reducir tiempos de desarrollo",
}


def test_codigo_reutilizado_con_detalle_es_valido(datos_validos):
    datos_validos.update(usa_codigo_reutilizado=True, codigo_reutilizado=[ORIGEN])

    ficha = Ficha.desde_diccionario(datos_validos)

    assert ficha.codigo_reutilizado[0].sistema_origen == "Sistema de subsidios 2024"


def test_reutilizar_codigo_sin_detalle_falla_citando_el_art_11(datos_validos):
    datos_validos["usa_codigo_reutilizado"] = True

    assert errores_de(datos_validos) == [
        "[D007-ART11] El campo «codigo_reutilizado» es obligatorio cuando el sistema reutiliza "
        "código: indique al menos un sistema de origen, las funcionalidades heredadas o "
        "adaptadas y las razones."
    ]


def test_reutilizar_codigo_con_lista_vacia_falla(datos_validos):
    datos_validos.update(usa_codigo_reutilizado=True, codigo_reutilizado=[])

    (error,) = errores_de(datos_validos)

    assert error.startswith("[D007-ART11] El campo «codigo_reutilizado» es obligatorio cuando")


@pytest.mark.parametrize("campo", ["sistema_origen", "funcionalidades", "razones"])
def test_cada_sistema_de_origen_exige_sus_tres_datos(datos_validos, campo):
    origen = {k: v for k, v in ORIGEN.items() if k != campo}
    datos_validos.update(usa_codigo_reutilizado=True, codigo_reutilizado=[origen])

    assert errores_de(datos_validos) == [
        f"[D007-ART11] El campo «codigo_reutilizado.0.{campo}» es obligatorio."
    ]


def test_detalle_de_codigo_reutilizado_si_declara_que_no_reutiliza_falla(datos_validos):
    datos_validos.update(usa_codigo_reutilizado=False, codigo_reutilizado=[ORIGEN])

    (error,) = errores_de(datos_validos)

    assert error.startswith("[D007-ART11] El campo «codigo_reutilizado» solo aplica cuando")


def test_usa_codigo_reutilizado_debe_ser_booleano(datos_validos):
    datos_validos["usa_codigo_reutilizado"] = "quizás"

    assert errores_de(datos_validos) == [
        "[D007-ART11] El campo «usa_codigo_reutilizado» debe ser verdadero o falso (true/false)."
    ]
