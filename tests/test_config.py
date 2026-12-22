import json

from fastreading.config import ESP_MAX, VEL_MIN, Ajustes


def test_sin_archivo_usa_valores_por_defecto(config_temporal):
    assert Ajustes.cargar() == Ajustes()


def test_guardar_y_cargar(config_temporal):
    a = Ajustes(fuente="Roboto", velocidad=120, carpetas_fuentes=["/tmp/f"], texto="hola", posicion=3)
    a.guardar()
    assert Ajustes.cargar() == a
    assert not config_temporal.with_suffix(".tmp").exists()


def test_json_corrupto(config_temporal):
    config_temporal.write_text("{no es json", encoding="utf-8")
    assert Ajustes.cargar() == Ajustes()
    config_temporal.write_text("[1, 2]", encoding="utf-8")
    assert Ajustes.cargar() == Ajustes()


def test_tipos_incorrectos_se_ignoran(config_temporal):
    datos = {
        "velocidad": "60",
        "tamano_fuente": 72,  # Ajuste de versiones anteriores: el tamaño ahora es automático
        "voz": True,
        "pausa_puntuacion": 1,
        "carpetas_fuentes": [3],
        "texto": None,
        "posicion": 2.5,
        "fuente": "Lexend",
    }
    config_temporal.write_text(json.dumps(datos), encoding="utf-8")
    a = Ajustes.cargar()
    assert a == Ajustes(fuente="Lexend")


def test_valores_fuera_de_rango_se_recortan(config_temporal):
    datos = {"velocidad": 0, "espaciado": 500, "tema": "neón", "posicion": -4}
    config_temporal.write_text(json.dumps(datos), encoding="utf-8")
    a = Ajustes.cargar()
    assert (a.velocidad, a.espaciado, a.tema, a.posicion) == (VEL_MIN, ESP_MAX, "sistema", 0)
