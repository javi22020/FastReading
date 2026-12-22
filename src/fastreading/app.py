from __future__ import annotations

import sys
from collections.abc import Iterable
from pathlib import Path

from PySide6.QtCore import QSize, QStandardPaths, Qt, QTimer
from PySide6.QtGui import (
    QAccessible,
    QColor,
    QFont,
    QFontDatabase,
    QFontMetricsF,
    QGuiApplication,
    QIcon,
    QKeyEvent,
    QKeySequence,
    QPainter,
    QShortcut,
)
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLayout,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QSlider,
    QSpinBox,
    QStyle,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from fastreading import __version__
from fastreading.config import ESP_MAX, ESP_MIN, VEL_MAX, VEL_MIN, Ajustes
from fastreading.lector import Lector, decodificar
from fastreading.temas import COLORES, NOMBRES_TEMA, hoja_de_estilo, paleta

try:  # Qt >= 6.8
    from PySide6.QtGui import QAccessibleAnnouncementEvent
except ImportError:  # pragma: no cover
    QAccessibleAnnouncementEvent = None

RESOURCES = Path(__file__).resolve().parent / "resources"
FUENTES_INCLUIDAS = RESOURCES / "fonts"
EXTENSIONES_FUENTE = {".ttf", ".otf"}
FUENTE_PREFERIDA = "OpenDyslexic"
DESKTOP_ID = "io.github.javi22020.fastreading"  # bundle + nombre de la app en Briefcase
RETARDO_GUARDADO_MS = 500
MARGEN = 24
ANCHO_CONTROLES = 720  # En ventanas anchas los controles no se estiran de lado a lado


# Fuentes
def cargar_fuentes(carpeta: Path) -> set[str]:
    """Registra en Qt las fuentes de una carpeta y devuelve sus familias."""
    familias: set[str] = set()
    try:
        rutas = sorted(carpeta.iterdir())
    except OSError:  # La carpeta ya no existe o no se puede leer
        return familias
    for ruta in rutas:
        if ruta.suffix.lower() not in EXTENSIONES_FUENTE:
            continue
        ident = QFontDatabase.addApplicationFont(str(ruta))
        if ident != -1:
            familias.update(QFontDatabase.applicationFontFamilies(ident)[:1])
    return familias


def icono_coloreado(widget: QWidget, icono: QStyle.StandardPixmap, color: QColor) -> QIcon:
    """Icono estándar pintado con el color del texto, para que se vea en cualquier tema."""
    pixmap = widget.style().standardIcon(icono).pixmap(QSize(32, 32), widget.devicePixelRatioF())
    pintor = QPainter(pixmap)
    pintor.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    pintor.fillRect(pixmap.rect(), color)
    pintor.end()
    return QIcon(pixmap)


def centrado(contenido: QLayout, ancho_maximo: int = ANCHO_CONTROLES) -> QLayout:
    """Envuelve un layout para que no pase de un ancho y quede centrado."""
    caja = QWidget()
    caja.setMaximumWidth(ancho_maximo)
    contenido.setContentsMargins(0, 0, 0, 0)
    caja.setLayout(contenido)
    fila = QHBoxLayout()
    fila.addStretch()
    fila.addWidget(caja, 1)
    fila.addStretch()
    return fila


class EtiquetaPalabra(QLabel):
    """Muestra palabras a un tamaño único: el mayor con el que cabe la más ancha del texto.

    Así el tamaño no salta de una palabra a otra. Solo se reduce una «palabra» suelta cuando es
    excepcionalmente larga (una dirección web, por ejemplo), para no empequeñecer todo el texto.
    """

    BORDE = 16
    TAMANO_MEDIDA = 100.0  # Puntos a los que se mide; el resultado se escala al hueco
    TAMANO_MINIMO = 8.0
    LONGITUD_MAXIMA = 25  # Caracteres; lo que sea más largo no decide el tamaño común

    def __init__(self, texto: str = ""):
        super().__init__(texto)
        self.fuente = self.font()
        self.fuente.setPointSizeF(self.TAMANO_MEDIDA)
        self.palabras: set[str] = set()
        self.mas_ancha = ""
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # El texto se adapta al hueco: la etiqueta nunca fuerza el tamaño de la ventana.
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)

    def setText(self, texto: str) -> None:
        super().setText(texto)
        self.ajustar()

    def cambiar_fuente(self, fuente: QFont) -> None:
        self.fuente = QFont(fuente)
        self.fuente.setPointSizeF(self.TAMANO_MEDIDA)
        self.medir()

    def cambiar_palabras(self, palabras: Iterable[str]) -> None:
        """Palabras que se van a mostrar: la más ancha fija el tamaño de todas."""
        self.palabras = {p for p in palabras if len(p) <= self.LONGITUD_MAXIMA}
        self.medir()

    def resizeEvent(self, evento) -> None:
        super().resizeEvent(evento)
        self.ajustar()

    def medir(self) -> None:
        # Depende de la fuente: «mamá» puede ser más ancha que «billete».
        self.mas_ancha = max(self.palabras, key=QFontMetricsF(self.fuente).horizontalAdvance, default="")
        self.ajustar()

    def ajustar(self) -> None:
        ancho, alto = self.width() - self.BORDE, self.height() - self.BORDE
        fuente = QFont(self.fuente)
        # Dos pasadas: las medidas no crecen de forma exactamente proporcional al tamaño.
        for _ in range(2):
            metricas = QFontMetricsF(fuente)
            ocupado = max(metricas.horizontalAdvance(t) for t in (self.mas_ancha, self.text()))
            escala = min(ancho / max(ocupado, 1), alto / metricas.height())
            fuente.setPointSizeF(max(fuente.pointSizeF() * escala, self.TAMANO_MINIMO))
        self.setFont(fuente)


# Pestañas
class PestanaLeer(QWidget):
    def __init__(self, ventana: VentanaPrincipal):
        super().__init__()
        self.ventana = ventana
        self.lector = Lector()
        self.texto = ""  # Texto cargado en el lector
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)  # Ritmo regular
        self.timer.timeout.connect(self.avanzar)

        self.etiqueta = EtiquetaPalabra()
        self.etiqueta.setMinimumHeight(120)
        self.etiqueta.setAccessibleName("Palabra actual")

        self.progreso = QProgressBar()
        self.progreso.setTextVisible(False)
        self.progreso.setAccessibleName("Progreso de la lectura")
        self.contador = QLabel()
        self.contador.setObjectName("secundario")
        self.contador.setAlignment(Qt.AlignmentFlag.AlignCenter)

        SP = QStyle.StandardPixmap
        self.btn_anterior = self.boton("Anterior", "Palabra anterior (←)")
        self.btn_play = self.boton("Iniciar", "Iniciar o pausar la lectura (Espacio)")
        self.btn_siguiente = self.boton("Siguiente", "Palabra siguiente (→)")
        self.btn_reiniciar = self.boton("Reiniciar", "Volver al principio (Inicio)")
        self.botones = (self.btn_anterior, self.btn_play, self.btn_siguiente, self.btn_reiniciar)
        self.iconos_fijos = {
            self.btn_anterior: SP.SP_MediaSkipBackward,
            self.btn_siguiente: SP.SP_MediaSkipForward,
            self.btn_reiniciar: SP.SP_BrowserReload,
        }
        self.icono_play = self.icono_pausa = QIcon()
        self.btn_play.setObjectName("primario")
        self.btn_play.setMinimumWidth(150)

        self.btn_anterior.clicked.connect(lambda: self.mover(-1))
        self.btn_siguiente.clicked.connect(lambda: self.mover(1))
        self.btn_play.clicked.connect(self.alternar)
        self.btn_reiniciar.clicked.connect(self.reiniciar)

        self.slider_vel = QSlider(Qt.Orientation.Horizontal)
        self.slider_vel.setRange(VEL_MIN, VEL_MAX)
        self.slider_vel.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.slider_vel.setAccessibleName("Velocidad")
        self.slider_vel.setToolTip("Más o menos velocidad (↑ / ↓)")
        self.spin_vel = QSpinBox()
        self.spin_vel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.spin_vel.setRange(VEL_MIN, VEL_MAX)
        self.spin_vel.setSuffix(" palabras/min")
        self.spin_vel.setValue(ventana.ajustes.velocidad)
        self.slider_vel.setValue(ventana.ajustes.velocidad)
        self.slider_vel.valueChanged.connect(self.spin_vel.setValue)
        self.spin_vel.valueChanged.connect(self.slider_vel.setValue)
        self.spin_vel.valueChanged.connect(self.cambiar_velocidad)
        # Tras escribir una velocidad, Intro devuelve el foco a la lectura y sus atajos.
        self.spin_vel.lineEdit().returnPressed.connect(self.setFocus)
        etiqueta_vel = QLabel("&Velocidad")
        etiqueta_vel.setBuddy(self.spin_vel)

        K = Qt.Key
        self.atajos = {
            K.Key_Space.value: self.alternar,
            K.Key_Left.value: lambda: self.mover(-1),
            K.Key_Right.value: lambda: self.mover(1),
            K.Key_Home.value: self.reiniciar,
            K.Key_Up.value: lambda: self.spin_vel.stepBy(5),
            K.Key_Down.value: lambda: self.spin_vel.stepBy(-5),
        }

        controles = QHBoxLayout()
        controles.setSpacing(8)
        controles.addStretch()
        for b in self.botones:
            controles.addWidget(b)
        controles.addStretch()

        velocidad = QHBoxLayout()
        velocidad.setSpacing(12)
        velocidad.addWidget(etiqueta_vel)
        velocidad.addWidget(self.slider_vel, 1)
        velocidad.addWidget(self.spin_vel)

        panel = QVBoxLayout()
        panel.setSpacing(14)
        panel.addWidget(self.progreso)
        panel.addWidget(self.contador)
        panel.addLayout(controles)
        panel.addLayout(velocidad)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(MARGEN, MARGEN, MARGEN, MARGEN)
        layout.setSpacing(12)
        layout.addWidget(self.etiqueta, 1)
        layout.addLayout(centrado(panel))

    @staticmethod
    def boton(texto: str, ayuda: str) -> QPushButton:
        b = QPushButton(texto)
        b.setToolTip(ayuda)
        # Accesible con Tab, pero un clic no le quita el foco a la pestaña (atajos de teclado).
        b.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        return b

    # Teclado: solo actúa con el foco en esta pestaña, así no interfiere con otros controles.
    def keyPressEvent(self, evento: QKeyEvent) -> None:
        accion = self.atajos.get(evento.key())
        M = Qt.KeyboardModifier
        # En macOS las flechas llevan KeypadModifier; solo se descartan Ctrl/Alt/Mayús/Cmd.
        con_modificador = evento.modifiers() & (
            M.ControlModifier | M.AltModifier | M.ShiftModifier | M.MetaModifier
        )
        if not accion or con_modificador:
            super().keyPressEvent(evento)
        # Mantener pulsado Espacio no debe alternar sin parar entre iniciar y pausar.
        elif not (evento.isAutoRepeat() and accion == self.alternar):
            accion()

    # Presentación
    def colorear_iconos(self, color: QColor, color_principal: QColor) -> None:
        SP = QStyle.StandardPixmap
        for b, icono in self.iconos_fijos.items():
            b.setIcon(icono_coloreado(self, icono, color))
        self.icono_play = icono_coloreado(self, SP.SP_MediaPlay, color_principal)
        self.icono_pausa = icono_coloreado(self, SP.SP_MediaPause, color_principal)
        self.actualizar_boton()

    def cargar_texto(self, texto: str, posicion: int = 0) -> None:
        self.timer.stop()
        self.texto = texto
        self.lector.cargar(texto, posicion)
        self.etiqueta.cambiar_palabras(self.lector.palabras)
        self.progreso.setRange(0, max(self.lector.total, 1))
        for b in self.botones:
            b.setEnabled(self.lector.total > 0)
        self.mostrar()
        self.actualizar_boton()

    def mostrar(self) -> None:
        palabra = self.lector.palabra
        if palabra is None:
            self.etiqueta.setText("Escribe o abre un texto en la pestaña «Texto»")
            self.progreso.setValue(0)
            self.contador.setText("")
        else:
            self.etiqueta.setText(palabra)
            self.progreso.setValue(self.lector.indice + 1)
            self.contador.setText(f"Palabra {self.lector.indice + 1} de {self.lector.total}")
            self.anunciar(palabra)

    def anunciar(self, palabra: str) -> None:
        """Comunica la palabra a los lectores de pantalla."""
        if QAccessibleAnnouncementEvent is not None and QAccessible.isActive():
            QAccessible.updateAccessibility(QAccessibleAnnouncementEvent(self.etiqueta, palabra))

    def actualizar_boton(self) -> None:
        if self.leyendo:
            self.btn_play.setText("Pausar")
            self.btn_play.setIcon(self.icono_pausa)
        else:
            continuar = self.lector.indice > 0 and not self.lector.terminado
            self.btn_play.setText("Continuar" if continuar else "Iniciar")
            self.btn_play.setIcon(self.icono_play)

    def programar(self) -> None:
        a = self.ventana.ajustes
        self.timer.start(self.lector.intervalo_ms(a.velocidad, a.pausa_puntuacion))

    @property
    def leyendo(self) -> bool:
        return self.timer.isActive()

    # Acciones
    def alternar(self) -> None:
        if self.leyendo:
            self.pausar()
        else:
            self.iniciar()

    def iniciar(self) -> None:
        if not self.lector.total:
            return
        self.lector.preparar_inicio()
        self.mostrar()
        self.programar()
        self.actualizar_boton()

    def pausar(self) -> None:
        self.timer.stop()
        self.actualizar_boton()

    def avanzar(self) -> None:
        if self.lector.avanzar():
            self.mostrar()
            self.programar()
        self.actualizar_boton()

    def mover(self, paso: int) -> None:
        self.lector.mover(paso)
        self.mostrar()
        if self.leyendo:
            self.programar()
        self.actualizar_boton()

    def reiniciar(self) -> None:
        self.timer.stop()
        self.lector.reiniciar()
        self.mostrar()
        self.actualizar_boton()

    def cambiar_velocidad(self, valor: int) -> None:
        self.ventana.ajustes.velocidad = valor
        self.ventana.guardar_pronto()


class PestanaTexto(QWidget):
    """Editor del texto. Lo que contiene se lee al pasar a la pestaña «Leer»."""

    def __init__(self, ventana: VentanaPrincipal):
        super().__init__()
        Lugar = QStandardPaths.StandardLocation
        self.carpeta = QStandardPaths.writableLocation(Lugar.DocumentsLocation)

        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText("Escribe o pega aquí el texto que quieres leer…")
        self.editor.setAccessibleName("Texto para leer")
        fuente = self.editor.font()
        fuente.setPointSize(max(fuente.pointSize(), 13))
        self.editor.setFont(fuente)

        btn_abrir = QPushButton("Abrir archivo de texto…")
        btn_abrir.clicked.connect(self.elegir_archivo)
        btn_leer = QPushButton("Leer este texto")
        btn_leer.setObjectName("primario")
        btn_leer.clicked.connect(lambda: ventana.pestanas.setCurrentWidget(ventana.leer))

        botones = QHBoxLayout()
        botones.addWidget(btn_abrir)
        botones.addStretch()
        botones.addWidget(btn_leer)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(MARGEN, MARGEN, MARGEN, MARGEN)
        layout.addWidget(self.editor, 1)
        layout.addLayout(botones)

    def elegir_archivo(self) -> None:
        ruta, _ = QFileDialog.getOpenFileName(
            self, "Abrir texto", self.carpeta, "Texto (*.txt *.md);;Todos los archivos (*)"
        )
        if ruta:
            self.abrir(Path(ruta))

    def abrir(self, ruta: Path) -> None:
        try:
            texto = decodificar(ruta.read_bytes())
        except OSError as e:
            QMessageBox.warning(
                self, "No se pudo abrir", f"No se pudo abrir «{ruta.name}»:\n{e.strerror or e}"
            )
            return
        except ValueError:
            QMessageBox.warning(
                self,
                "No se pudo abrir",
                f"«{ruta.name}» no es un archivo de texto.\n\n"
                "Si es un documento (PDF, Word…), copia su contenido y pégalo aquí.",
            )
            return
        self.carpeta = str(ruta.parent)
        self.editor.setPlainText(texto)


class PestanaAjustes(QWidget):
    def __init__(self, ventana: VentanaPrincipal):
        super().__init__()
        self.ventana = ventana
        a = ventana.ajustes

        self.vista_previa = EtiquetaPalabra("Palabra")
        self.vista_previa.setObjectName("tarjeta")
        self.vista_previa.setMinimumHeight(100)
        self.vista_previa.setAccessibleName("Vista previa")

        self.combo_fuente = QComboBox()
        self.rellenar_fuentes()
        btn_carpeta = QPushButton("Añadir carpeta de fuentes…")
        btn_carpeta.clicked.connect(self.elegir_carpeta)

        self.slider_esp = QSlider(Qt.Orientation.Horizontal)
        self.slider_esp.setRange(ESP_MIN, ESP_MAX)
        self.slider_esp.setValue(a.espaciado)
        valor_esp = QLabel(f"{a.espaciado} %")
        valor_esp.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        # Ancho fijo: el slider no se mueve cuando el número cambia de cifras.
        valor_esp.setMinimumWidth(valor_esp.fontMetrics().horizontalAdvance(f"{ESP_MAX} %"))
        self.slider_esp.valueChanged.connect(lambda v: valor_esp.setText(f"{v} %"))

        self.combo_tema = QComboBox()
        for tema, nombre in NOMBRES_TEMA.items():
            self.combo_tema.addItem(nombre, tema)
        self.combo_tema.setCurrentIndex(self.combo_tema.findData(a.tema))

        self.check_puntuacion = QCheckBox("Pausa más larga tras signos de puntuación")
        self.check_puntuacion.setChecked(a.pausa_puntuacion)

        form = QFormLayout()
        form.setHorizontalSpacing(16)
        form.setVerticalSpacing(14)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.fila(form, "&Fuente", self.combo_fuente, btn_carpeta)
        self.fila(form, "&Espaciado", self.slider_esp, valor_esp)
        self.fila(form, "Te&ma", self.combo_tema)
        form.addRow("", self.check_puntuacion)

        acerca = QLabel(f"FastReading {__version__}")
        acerca.setObjectName("secundario")
        acerca.setAlignment(Qt.AlignmentFlag.AlignCenter)

        columna = QVBoxLayout()
        columna.setSpacing(20)
        columna.addWidget(self.vista_previa, 1)
        columna.addLayout(form)
        columna.addWidget(acerca)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(MARGEN, MARGEN, MARGEN, MARGEN)
        layout.addLayout(centrado(columna))

        self.combo_fuente.currentTextChanged.connect(lambda v: self.cambiar("fuente", v))
        self.slider_esp.valueChanged.connect(lambda v: self.cambiar("espaciado", v))
        self.combo_tema.currentIndexChanged.connect(
            lambda: self.cambiar("tema", self.combo_tema.currentData())
        )
        self.check_puntuacion.toggled.connect(lambda v: self.cambiar("pausa_puntuacion", v))

    @staticmethod
    def fila(form: QFormLayout, texto: str, campo: QWidget, extra: QWidget | None = None) -> None:
        etiqueta = QLabel(texto)
        etiqueta.setBuddy(campo)
        fila = QHBoxLayout()
        fila.setSpacing(8)
        fila.addWidget(campo, 1)
        if extra:
            fila.addWidget(extra)
        form.addRow(etiqueta, fila)

    def rellenar_fuentes(self) -> None:
        self.combo_fuente.blockSignals(True)
        self.combo_fuente.clear()
        self.combo_fuente.addItems(sorted(self.ventana.fuentes, key=str.casefold))
        self.combo_fuente.setCurrentText(self.ventana.ajustes.fuente)
        self.combo_fuente.blockSignals(False)

    def elegir_carpeta(self) -> None:
        carpeta = QFileDialog.getExistingDirectory(self, "Carpeta de fuentes", str(Path.home()))
        if not carpeta:
            return
        nuevas = cargar_fuentes(Path(carpeta))
        if not nuevas:
            QMessageBox.information(self, "Sin fuentes", "No hay fuentes .ttf ni .otf en esa carpeta.")
            return
        self.ventana.fuentes |= nuevas
        if carpeta not in self.ventana.ajustes.carpetas_fuentes:
            self.ventana.ajustes.carpetas_fuentes.append(carpeta)
        self.ventana.guardar_pronto()
        self.rellenar_fuentes()

    def cambiar(self, ajuste: str, valor: object) -> None:
        setattr(self.ventana.ajustes, ajuste, valor)
        if ajuste == "tema":
            self.ventana.aplicar_tema()
        else:
            self.ventana.aplicar_fuente()
        self.ventana.guardar_pronto()


# Ventana
class VentanaPrincipal(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.ajustes = Ajustes.cargar()

        self.fuentes = cargar_fuentes(FUENTES_INCLUIDAS)
        for carpeta in self.ajustes.carpetas_fuentes:
            self.fuentes |= cargar_fuentes(Path(carpeta))
        if self.fuentes and self.ajustes.fuente not in self.fuentes:  # P. ej. se borró su carpeta
            self.ajustes.fuente = (
                FUENTE_PREFERIDA if FUENTE_PREFERIDA in self.fuentes else min(self.fuentes, key=str.casefold)
            )

        self.temporizador_guardado = QTimer(self)
        self.temporizador_guardado.setSingleShot(True)
        self.temporizador_guardado.setInterval(RETARDO_GUARDADO_MS)
        self.temporizador_guardado.timeout.connect(self.ajustes.guardar)

        self.setWindowTitle("FastReading")
        icono = QIcon()
        for png in sorted((RESOURCES / "icons").glob("fastreading-*.png")):
            icono.addFile(str(png))
        self.setWindowIcon(icono)
        self.resize(900, 620)

        self.pestanas = QTabWidget()
        self.leer = PestanaLeer(self)
        self.texto = PestanaTexto(self)
        self.ajustes_tab = PestanaAjustes(self)
        self.pestanas.addTab(self.leer, "&Leer")
        self.pestanas.addTab(self.texto, "Te&xto")
        self.pestanas.addTab(self.ajustes_tab, "&Ajustes")
        self.pestanas.currentChanged.connect(self.al_cambiar_pestana)
        self.setCentralWidget(self.pestanas)

        ejemplo = (RESOURCES / "ejemplo.txt").read_text(encoding="utf-8")
        self.texto.editor.setPlainText(self.ajustes.texto if self.ajustes.texto.strip() else ejemplo)
        # Se lee siempre lo que devuelve el editor, que normaliza los saltos de línea.
        self.leer.cargar_texto(self.texto.editor.toPlainText(), self.ajustes.posicion)

        # Un único atajo con todas las combinaciones: si F11 se registrara dos veces
        # (StandardKey.FullScreen ya la incluye en Windows/KDE), Qt lo trataría como ambiguo.
        teclas = QKeySequence.keyBindings(QKeySequence.StandardKey.FullScreen)
        if QKeySequence(Qt.Key.Key_F11) not in teclas:
            teclas.append(QKeySequence(Qt.Key.Key_F11))
        pantalla_completa = QShortcut(self)
        pantalla_completa.setKeys(teclas)
        pantalla_completa.activated.connect(self.alternar_pantalla_completa)

        QGuiApplication.styleHints().colorSchemeChanged.connect(lambda _: self.aplicar_tema())
        self.aplicar_tema()
        self.aplicar_fuente()
        self.leer.setFocus()

    def al_cambiar_pestana(self, _indice: int) -> None:
        if self.pestanas.currentWidget() is self.leer:
            self.aplicar_texto()
            self.leer.setFocus()

    def aplicar_texto(self) -> None:
        """Pasa a «Leer» el texto del editor, solo si ha cambiado (así no se pierde la posición)."""
        texto = self.texto.editor.toPlainText()
        if texto != self.leer.texto:
            self.leer.cargar_texto(texto)
            self.ajustes.texto = texto
            self.guardar_pronto()

    def alternar_pantalla_completa(self) -> None:
        # Conmuta solo ese estado: al salir, la ventana vuelve a estar maximizada si lo estaba.
        self.setWindowState(self.windowState() ^ Qt.WindowState.WindowFullScreen)

    def keyPressEvent(self, evento: QKeyEvent) -> None:
        if evento.key() == Qt.Key.Key_Escape.value and self.isFullScreen():
            self.alternar_pantalla_completa()
        else:
            super().keyPressEvent(evento)

    def aplicar_tema(self) -> None:
        tema = self.ajustes.tema
        if tema == "sistema":
            oscuro = QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
            tema = "oscuro" if oscuro else "claro"
        QApplication.setPalette(paleta(tema))
        QApplication.instance().setStyleSheet(hoja_de_estilo(tema))
        self.leer.colorear_iconos(QColor(COLORES[tema]["texto"]), QColor(COLORES[tema]["texto_acento"]))

    def aplicar_fuente(self) -> None:
        a = self.ajustes
        fuente = QFont(a.fuente)
        fuente.setLetterSpacing(QFont.SpacingType.PercentageSpacing, a.espaciado)
        self.leer.etiqueta.cambiar_fuente(fuente)
        self.ajustes_tab.vista_previa.cambiar_fuente(fuente)

    def guardar_pronto(self) -> None:
        """Agrupa cambios seguidos (p. ej. al arrastrar un slider) en una sola escritura."""
        self.temporizador_guardado.start()

    def closeEvent(self, evento) -> None:
        self.leer.pausar()
        self.aplicar_texto()  # Por si se editó el texto sin volver a «Leer»
        lector = self.leer.lector
        self.ajustes.posicion = 0 if lector.terminado else lector.indice
        self.temporizador_guardado.stop()
        self.ajustes.guardar()
        super().closeEvent(evento)


def main() -> None:
    app = QApplication(sys.argv)
    app.setApplicationName("FastReading")
    app.setApplicationDisplayName("FastReading")
    app.setApplicationVersion(__version__)
    app.setDesktopFileName(DESKTOP_ID)  # Icono correcto en Wayland
    app.setStyle("Fusion")  # Aspecto coherente y temas fiables en los tres sistemas
    ventana = VentanaPrincipal()
    ventana.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
