import json
import re
from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QApplication, QMessageBox

from fastreading.app import VentanaPrincipal
from fastreading.config import TEMAS, Ajustes
from fastreading.temas import COLORES, NOMBRES_TEMA, hoja_de_estilo


def crear_ventana(qtbot):
    v = VentanaPrincipal()
    qtbot.addWidget(v)
    v.show()
    qtbot.waitExposed(v)
    return v


@pytest.fixture
def ventana(qtbot):
    return crear_ventana(qtbot)


def cabe(etiqueta, texto):
    m = etiqueta.fontMetrics()
    return m.horizontalAdvance(texto) <= etiqueta.width() and m.height() <= etiqueta.height()


def test_fuentes_incluidas(ventana):
    assert ventana.fuentes == {"Andika", "Atkinson Hyperlegible", "Lexend", "OpenDyslexic", "Roboto"}
    assert ventana.leer.etiqueta.font().family() == "OpenDyslexic"


def test_todos_los_temas_tienen_nombre_y_estilo():
    assert set(NOMBRES_TEMA) == set(TEMAS) == set(COLORES) | {"sistema"}
    for tema in COLORES:
        estilo = hoja_de_estilo(tema)  # Falla si queda algún color sin definir
        flecha = re.search(r'url\("(.+?)"\)', estilo).group(1)
        assert Path(flecha).is_file()


def test_el_tema_elegido_se_aplica(ventana):
    combo = ventana.ajustes_tab.combo_tema
    combo.setCurrentIndex(combo.findData("crema"))
    assert QApplication.palette().color(QPalette.ColorRole.Window).name() == COLORES["crema"]["ventana"]
    assert COLORES["crema"]["acento"] in QApplication.instance().styleSheet()


def test_contador_de_palabras(ventana):
    leer = ventana.leer
    leer.cargar_texto("uno dos tres")
    leer.mover(1)
    assert leer.contador.text() == "Palabra 2 de 3" and leer.progreso.value() == 2


def test_espacio_inicia_y_pausa(ventana, qtbot):
    leer = ventana.leer
    leer.cargar_texto("a b c")
    qtbot.keyClick(leer, Qt.Key.Key_Space)
    assert leer.leyendo and leer.btn_play.text() == "Pausar"
    qtbot.keyClick(leer, Qt.Key.Key_Space)
    assert not leer.leyendo
    qtbot.keyClick(leer, Qt.Key.Key_Right)
    assert leer.lector.indice == 1 and leer.btn_play.text() == "Continuar"


def test_atajos_no_interfieren_en_ajustes(ventana, qtbot):
    """Espacio debe marcar la casilla, no iniciar la lectura."""
    ventana.pestanas.setCurrentWidget(ventana.ajustes_tab)
    casilla = ventana.ajustes_tab.check_puntuacion
    antes = casilla.isChecked()
    casilla.setFocus()
    qtbot.keyClick(casilla, Qt.Key.Key_Space)
    assert casilla.isChecked() != antes
    assert not ventana.leer.leyendo


def test_intro_en_la_velocidad_devuelve_el_foco_a_la_lectura(ventana, qtbot):
    leer = ventana.leer
    leer.spin_vel.setFocus()
    qtbot.keyClick(leer.spin_vel, Qt.Key.Key_Return)
    assert leer.hasFocus()


def test_lee_hasta_el_final(ventana, qtbot):
    leer = ventana.leer
    leer.spin_vel.setValue(600)
    leer.cargar_texto("uno dos")
    leer.iniciar()
    qtbot.waitUntil(lambda: leer.lector.terminado, timeout=2000)
    assert leer.etiqueta.text() == "dos" and leer.btn_play.text() == "Iniciar"


def tamanos(leer):
    """Tamaño de letra con el que se muestra cada palabra del texto cargado."""
    resultado = []
    leer.reiniciar()
    for _ in range(leer.lector.total):
        assert cabe(leer.etiqueta, leer.etiqueta.text())
        resultado.append(leer.etiqueta.font().pointSizeF())
        leer.mover(1)
    return resultado


TEXTO = "El sol, desafortunadamente, se escondió. ¡Qué mmmmmm tan iiiiiiiii!"


def test_todas_las_palabras_tienen_el_mismo_tamano(ventana):
    ventana.leer.cargar_texto(TEXTO)
    assert len(set(tamanos(ventana.leer))) == 1
    assert ventana.width() <= 900


def test_el_tamano_aprovecha_el_espacio(ventana):
    leer = ventana.leer
    leer.cargar_texto(TEXTO)
    metricas = leer.etiqueta.fontMetrics()
    assert metricas.horizontalAdvance("desafortunadamente,") > leer.etiqueta.width() * 0.9
    leer.cargar_texto("a de la")  # Palabras cortas: limita la altura
    assert leer.etiqueta.fontMetrics().height() > leer.etiqueta.height() * 0.9


def test_el_tamano_se_adapta_a_la_ventana_y_a_la_fuente(ventana, qtbot):
    leer = ventana.leer
    leer.cargar_texto(TEXTO)
    grande = tamanos(leer)
    ventana.resize(ventana.minimumSizeHint())
    qtbot.wait(50)
    pequena = tamanos(leer)
    assert len(set(pequena)) == 1 and pequena[0] < grande[0]
    for fuente in sorted(ventana.fuentes):
        ventana.ajustes_tab.combo_fuente.setCurrentText(fuente)
        ventana.ajustes_tab.slider_esp.setValue(150)
        assert leer.etiqueta.font().family() == fuente
        assert len(set(tamanos(leer))) == 1


def test_solo_se_reduce_una_palabra_desmesurada(ventana):
    leer = ventana.leer
    enlace = "https://es.wikipedia.org/wiki/Lectura_rápida"
    leer.cargar_texto(f"Mira {enlace} despacio")
    mira, url, despacio = tamanos(leer)
    assert mira == despacio and url < mira


def test_vista_previa_cabe_y_refleja_los_ajustes(ventana, qtbot):
    pestana = ventana.ajustes_tab
    ventana.pestanas.setCurrentWidget(pestana)
    pestana.combo_fuente.setCurrentText("OpenDyslexic")
    pestana.slider_esp.setValue(140)
    qtbot.wait(50)
    vista = pestana.vista_previa
    assert vista.font().family() == "OpenDyslexic" and vista.font().letterSpacing() == 140
    assert cabe(vista, "Palabra")
    assert ventana.ajustes.fuente == "OpenDyslexic" and ventana.ajustes.espaciado == 140


def test_texto_editado_se_lee_al_volver_a_leer(ventana):
    ventana.pestanas.setCurrentWidget(ventana.texto)
    ventana.texto.editor.setPlainText("hola mundo")
    ventana.pestanas.setCurrentWidget(ventana.leer)
    assert ventana.leer.lector.palabras == ["hola", "mundo"]
    assert ventana.ajustes.texto == "hola mundo"


def test_cambiar_de_pestana_sin_editar_conserva_la_posicion(ventana):
    ventana.leer.mover(5)
    ventana.pestanas.setCurrentWidget(ventana.texto)
    ventana.pestanas.setCurrentWidget(ventana.leer)
    assert ventana.leer.lector.indice == 5


def test_sin_texto_no_se_puede_iniciar(ventana, qtbot):
    ventana.texto.editor.clear()
    ventana.aplicar_texto()
    leer = ventana.leer
    assert not leer.btn_play.isEnabled()
    qtbot.keyClick(leer, Qt.Key.Key_Space)
    assert not leer.leyendo


def test_abrir_archivo(ventana, tmp_path, monkeypatch):
    avisos = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: avisos.append(args))
    archivo = tmp_path / "cuento.txt"
    archivo.write_bytes("Érase una vez\r\n".encode("cp1252"))
    ventana.texto.abrir(archivo)
    assert ventana.texto.editor.toPlainText() == "Érase una vez\n"
    assert ventana.texto.carpeta == str(tmp_path)

    binario = tmp_path / "foto.png"
    binario.write_bytes(b"\x89PNG\0\0")
    ventana.texto.abrir(binario)
    ventana.texto.abrir(tmp_path / "no_existe.txt")
    assert len(avisos) == 2
    assert ventana.texto.editor.toPlainText() == "Érase una vez\n"


def test_escape_solo_sale_de_pantalla_completa(ventana, qtbot):
    qtbot.keyClick(ventana.leer, Qt.Key.Key_Escape)
    assert not ventana.isFullScreen()
    ventana.showMaximized()
    ventana.alternar_pantalla_completa()
    assert ventana.isFullScreen()
    ventana.pestanas.setCurrentWidget(ventana.texto)
    qtbot.keyClick(ventana.texto.editor, Qt.Key.Key_Escape)
    assert not ventana.isFullScreen() and ventana.isMaximized()


def test_ajustes_se_guardan_al_cerrar(ventana):
    ventana.ajustes_tab.combo_tema.setCurrentIndex(ventana.ajustes_tab.combo_tema.findData("crema"))
    ventana.close()
    assert Ajustes.cargar().tema == "crema"


def test_texto_y_posicion_se_recuerdan(qtbot):
    v = crear_ventana(qtbot)
    v.texto.editor.setPlainText("uno dos tres cuatro")  # Editado sin volver a «Leer»
    v.close()
    assert Ajustes.cargar().texto == "uno dos tres cuatro"

    v = crear_ventana(qtbot)
    v.leer.mover(2)
    v.close()

    v = crear_ventana(qtbot)
    assert v.leer.etiqueta.text() == "tres" and v.leer.btn_play.text() == "Continuar"


def test_fuente_desaparecida_vuelve_a_la_preferida(qtbot, config_temporal):
    config_temporal.write_text(json.dumps({"fuente": "NoExiste"}), encoding="utf-8")
    v = crear_ventana(qtbot)
    assert v.ajustes.fuente == "OpenDyslexic"
    assert v.ajustes_tab.combo_fuente.currentText() == "OpenDyslexic"
