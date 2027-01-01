import copy

from transparencia_kit.migracion import (
    CAMPOS_NUEVOS,
    necesita_migracion,
    planear_migracion,
)

BASE = {"nombre": "X", "contacto_objeciones": "o@example.org"}


def test_una_ficha_sin_los_campos_nuevos_los_pide_en_orden():
    plan = planear_migracion(BASE)

    assert plan.faltantes == list(CAMPOS_NUEVOS)
    assert plan.hay_cambios is True
    assert plan.avisos == []


def test_una_ficha_al_dia_no_tiene_cambios():
    datos = {**BASE, **dict.fromkeys(CAMPOS_NUEVOS, "valor")}

    plan = planear_migracion(datos)

    assert plan.hay_cambios is False
    assert plan.datos == datos


def test_no_modifica_los_datos_de_entrada():
    datos = {**BASE, "informacion_adicional": {"procedimiento_objeciones": {"resultados": "R"}}}
    copia = copy.deepcopy(datos)

    planear_migracion(datos)

    assert datos == copia


def test_el_procedimiento_antiguo_se_convierte_y_sus_datos_se_proponen():
    datos = {
        **BASE,
        "informacion_adicional": {
            "criterios_decision": "C",
            "procedimiento_objeciones": {
                "plazos": "10 días",
                "canales": "Correo",
                "autoridades": "Comité",
                "resultados": "Confirmar o corregir",
            },
        },
    }

    plan = planear_migracion(datos)

    assert plan.datos["informacion_adicional"] == {
        "criterios_decision": "C",
        "resultados_objeciones": "Confirmar o corregir",
    }
    assert plan.sugerencias == {
        "area_responsable_objeciones": "Comité",
        "plazo_respuesta_objeciones": "10 días",
    }
    assert len(plan.avisos) == 2


def test_no_propone_lo_que_la_ficha_ya_tiene():
    datos = {
        **BASE,
        "area_responsable_objeciones": "Oficina",
        "informacion_adicional": {
            "resultados_objeciones": "Ya estaba",
            "procedimiento_objeciones": {
                "autoridades": "Comité",
                "resultados": "Otro",
            },
        },
    }

    plan = planear_migracion(datos)

    assert "area_responsable_objeciones" not in plan.sugerencias
    assert plan.datos["informacion_adicional"] == {"resultados_objeciones": "Ya estaba"}
    assert "area_responsable_objeciones" not in plan.faltantes


def test_un_procedimiento_antiguo_que_no_es_un_conjunto_de_campos_se_elimina():
    datos = {**BASE, "informacion_adicional": {"procedimiento_objeciones": "texto suelto"}}

    plan = planear_migracion(datos)

    assert plan.datos["informacion_adicional"] == {}
    assert plan.sugerencias == {}
    assert len(plan.avisos) == 1


def test_datos_que_no_son_un_conjunto_de_campos_no_generan_un_plan():
    plan = planear_migracion(["no", "es", "un", "mapa"])

    assert plan.hay_cambios is False
    assert plan.datos == {}


def test_necesita_migracion_segun_los_errores_de_validacion():
    assert necesita_migracion(["area_responsable_objeciones"], []) is True
    assert necesita_migracion(["usa_codigo_reutilizado"], []) is True
    assert necesita_migracion(
        ["informacion_adicional"],
        ["[D007-ART13] El campo «informacion_adicional.procedimiento_objeciones» no es un "
         "campo reconocido de la ficha."],
    ) is True
    assert necesita_migracion(["nombre"], ["[D007-ART9] «nombre» es obligatorio."]) is False
