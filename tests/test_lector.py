import pytest

from fastreading.lector import Lector, decodificar


def lector(texto="uno dos tres"):
    lec = Lector()
    lec.cargar(texto)
    return lec


def test_cargar_separa_palabras():
    lec = lector("  hola\n mundo  ")
    assert lec.palabras == ["hola", "mundo"]
    assert lec.palabra == "hola"


def test_texto_vacio():
    lec = lector("   ")
    assert lec.palabra is None
    assert not lec.avanzar()
    assert not lec.terminado


def test_avanzar_hasta_el_final():
    lec = lector()
    assert lec.avanzar() and lec.avanzar()
    assert lec.palabra == "tres"
    assert not lec.avanzar()
    assert lec.terminado


def test_iniciar_tras_terminar_vuelve_al_principio():
    lec = lector()
    while lec.avanzar():
        pass
    lec.preparar_inicio()
    assert lec.indice == 0 and not lec.terminado


def test_mover_respeta_los_limites():
    lec = lector()
    lec.mover(-5)
    assert lec.indice == 0
    lec.mover(10)
    assert lec.indice == 2
    assert not lec.terminado


def test_intervalo_y_pausa_por_puntuacion():
    lec = lector("hola, mundo")
    assert lec.intervalo_ms(60, pausa_puntuacion=False) == 1000
    assert lec.intervalo_ms(60, pausa_puntuacion=True) == 2000
    lec.avanzar()
    assert lec.intervalo_ms(60, pausa_puntuacion=True) == 1000
    assert lec.intervalo_ms(0, pausa_puntuacion=False) == 60_000


def test_puntuacion_seguida_de_comillas_o_parentesis():
    for palabra in ("«¿Vienes?»", "(sí.)", 'fin."', "abuelo—."):
        assert lector(palabra).intervalo_ms(60, pausa_puntuacion=True) == 2000
    for palabra in ("«hola»", "(sí)", "3.5"):
        assert lector(palabra).intervalo_ms(60, pausa_puntuacion=True) == 1000


def test_cargar_con_posicion():
    lec = Lector()
    lec.cargar("uno dos tres", 1)
    assert lec.palabra == "dos"
    lec.cargar("uno dos tres", 99)
    assert lec.palabra == "tres"
    lec.cargar("", 5)
    assert lec.indice == 0 and lec.palabra is None


def test_decodificar():
    assert decodificar("niño".encode()) == "niño"
    assert decodificar(b"\xef\xbb\xbfni\xc3\xb1o") == "niño"  # UTF-8 con BOM
    assert decodificar("niño".encode("utf-16")) == "niño"  # «Unicode» del Bloc de notas
    assert decodificar("niño".encode("cp1252")) == "niño"
    with pytest.raises(ValueError):
        decodificar(b"%PDF-1.7\x00\x01")
