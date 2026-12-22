"""Temas de color y aspecto de los controles.

Qt no tiene un estilo nativo para todos los escritorios (en GNOME, por ejemplo, usa Fusion),
así que la app define un aspecto propio, plano y redondeado, igual en los tres sistemas.
Todos los textos cumplen WCAG AA (contraste >= 4,5:1) sobre su fondo.
"""

from __future__ import annotations

from pathlib import Path
from string import Template

from PySide6.QtGui import QColor, QPalette

ICONOS = Path(__file__).resolve().parent / "resources" / "icons"

NOMBRES_TEMA = {
    "sistema": "Según el sistema",
    "claro": "Claro",
    "oscuro": "Oscuro",
    "crema": "Crema (bajo contraste)",
}

COLORES = {
    "claro": dict(
        ventana="#f7f7f5",
        base="#ffffff",
        texto="#1a1a1a",
        boton="#e6e6e3",
        acento="#2f6fdf",
        texto_acento="#ffffff",
        apagado="#6b6b6b",
    ),
    "oscuro": dict(
        ventana="#121212",
        base="#1e1e1e",
        texto="#f2f2f2",
        boton="#2b2b2b",
        acento="#7aa7ff",
        texto_acento="#000000",
        apagado="#8f8f8f",
    ),
    "crema": dict(
        ventana="#f8f1e3",
        base="#fdf8ee",
        texto="#3b3226",
        boton="#ece2cf",
        acento="#8a5a00",
        texto_acento="#ffffff",
        apagado="#6b6355",
    ),
}


def mezcla(color: str, fondo: str, parte: float) -> str:
    """Color intermedio: `parte` = 0 devuelve el fondo y 1 el color."""
    a, b = QColor(color), QColor(fondo)
    canales = (
        round(x * parte + y * (1 - parte)) for x, y in zip(a.getRgb()[:3], b.getRgb()[:3], strict=True)
    )
    return QColor(*canales).name()


def paleta(tema: str) -> QPalette:
    """Colores para lo que dibuja Qt por su cuenta (casillas, diálogos, selección de texto)."""
    c = COLORES[tema]
    p = QPalette()
    R = QPalette.ColorRole
    roles = {
        R.Window: c["ventana"],
        R.WindowText: c["texto"],
        R.Base: c["base"],
        R.AlternateBase: c["boton"],
        R.Text: c["texto"],
        R.Button: c["boton"],
        R.ButtonText: c["texto"],
        R.ToolTipBase: c["base"],
        R.ToolTipText: c["texto"],
        R.PlaceholderText: c["apagado"],
        R.Highlight: c["acento"],
        R.HighlightedText: c["texto_acento"],
        R.Link: c["acento"],
    }
    for rol, color in roles.items():
        p.setColor(rol, QColor(color))
    for rol in (R.Text, R.ButtonText, R.WindowText):
        p.setColor(QPalette.ColorGroup.Disabled, rol, QColor(c["apagado"]))
    return p


# Los bordes miden siempre 2 px (transparentes sin foco) para que el foco no mueva nada.
ESTILO = Template("""
QToolTip { color: $texto; background: $base; border: 1px solid $borde; padding: 4px 6px; }

/* Pestañas: selector centrado, sin marco */
QTabWidget::pane { border: none; }
QTabWidget::tab-bar { alignment: center; }
QTabBar { qproperty-drawBase: 0; }
QTabBar::tab {
    color: $texto; background: transparent;
    border: 2px solid transparent; border-radius: 9px;
    padding: 6px 22px; margin: 12px 3px 0 3px;
}
QTabBar::tab:hover { background: $realce; }
QTabBar::tab:selected { background: $boton; }
QTabBar::tab:selected:focus { border-color: $acento; }

QPushButton {
    color: $texto; background: $boton;
    border: 2px solid transparent; border-radius: 9px;
    padding: 7px 16px; min-height: 22px;
}
QPushButton:hover { background: $boton_realce; }
QPushButton:pressed { background: $boton_pulsado; }
QPushButton:focus, QPushButton:default { border-color: $acento; }
QPushButton:disabled { color: $apagado; background: $realce; }
QPushButton#primario { color: $texto_acento; background: $acento; font-weight: 600; }
QPushButton#primario:hover { background: $acento_realce; }
QPushButton#primario:focus { border-color: $texto; }
QPushButton#primario:disabled { color: $apagado; background: $realce; }

QProgressBar { background: $pista; border: none; border-radius: 3px; min-height: 6px; max-height: 6px; }
QProgressBar::chunk { background: $acento; border-radius: 3px; }

QSlider { min-height: 26px; }
QSlider::groove:horizontal { height: 6px; background: $pista; border-radius: 3px; }
QSlider::sub-page:horizontal { background: $acento; border-radius: 3px; }
QSlider::handle:horizontal {
    width: 16px; height: 16px; margin: -7px 0;
    background: $acento; border: 2px solid $ventana; border-radius: 10px;
}
QSlider::handle:horizontal:hover { background: $acento_realce; }
QSlider:focus::handle:horizontal { border-color: $texto; }

QSpinBox, QComboBox, QPlainTextEdit {
    color: $texto; background: $base;
    border: 2px solid $borde; border-radius: 9px;
    selection-color: $texto_acento; selection-background-color: $acento;
}
QSpinBox, QComboBox { padding: 5px 10px; min-height: 22px; }
QPlainTextEdit { padding: 8px; }
QSpinBox:focus, QComboBox:focus, QPlainTextEdit:focus { border-color: $acento; }
QComboBox::drop-down { border: none; width: 30px; }
QComboBox::down-arrow { image: url("$flecha"); width: 12px; height: 12px; }
/* Sin flechas en el campo de velocidad: ya está el slider */
QSpinBox::up-button, QSpinBox::down-button { width: 0; border: none; }
QComboBox QAbstractItemView {
    color: $texto; background: $base; border: 1px solid $borde; outline: none;
    selection-color: $texto_acento; selection-background-color: $acento;
}

QScrollBar:vertical { background: transparent; width: 12px; margin: 2px; }
QScrollBar::handle:vertical { background: $borde; border-radius: 4px; min-height: 32px; }
QScrollBar::handle:vertical:hover { background: $apagado; }
QScrollBar:horizontal { background: transparent; height: 12px; margin: 2px; }
QScrollBar::handle:horizontal { background: $borde; border-radius: 4px; min-width: 32px; }
QScrollBar::handle:horizontal:hover { background: $apagado; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }

QLabel#secundario { color: $apagado; }
QLabel#tarjeta { background: $base; border-radius: 14px; }
""")


def hoja_de_estilo(tema: str) -> str:
    c = COLORES[tema]
    return ESTILO.substitute(
        c,
        flecha=(ICONOS / f"flecha-{tema}.svg").as_posix(),  # Mismo color que el texto del tema
        borde=mezcla(c["texto"], c["ventana"], 0.22),
        pista=mezcla(c["texto"], c["ventana"], 0.14),
        realce=mezcla(c["texto"], c["ventana"], 0.07),
        boton_realce=mezcla(c["texto"], c["boton"], 0.08),
        boton_pulsado=mezcla(c["texto"], c["boton"], 0.16),
        acento_realce=mezcla(c["texto"], c["acento"], 0.15),
    )
