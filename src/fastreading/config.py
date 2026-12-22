"""Ajustes del usuario, guardados en la carpeta de configuración del sistema.

- Linux:   ~/.config/FastReading/ajustes.json
- macOS:   ~/Library/Application Support/FastReading/ajustes.json
- Windows: %LOCALAPPDATA%\\FastReading\\ajustes.json
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from platformdirs import user_config_path

CONFIG_FILE = user_config_path("FastReading", appauthor=False) / "ajustes.json"

VEL_MIN, VEL_MAX = 5, 600  # palabras por minuto
ESP_MIN, ESP_MAX = 100, 150  # espaciado entre letras, en %
TEMAS = ("sistema", "claro", "oscuro", "crema")


def _limitar(valor: int, minimo: int, maximo: int) -> int:
    return min(max(valor, minimo), maximo)


def _tipo_valido(valor: object, por_defecto: object) -> bool:
    if isinstance(por_defecto, list):
        return isinstance(valor, list) and all(isinstance(v, str) for v in valor)
    return type(valor) is type(por_defecto)  # Estricto: True no vale como entero


@dataclass
class Ajustes:
    fuente: str = "OpenDyslexic"
    espaciado: int = 100
    tema: str = "sistema"
    velocidad: int = 60
    pausa_puntuacion: bool = True
    carpetas_fuentes: list[str] = field(default_factory=list)
    texto: str = ""  # Vacío: se muestra el texto de ejemplo
    posicion: int = 0  # Palabra por la que iba la lectura

    def __post_init__(self) -> None:
        self.velocidad = _limitar(self.velocidad, VEL_MIN, VEL_MAX)
        self.espaciado = _limitar(self.espaciado, ESP_MIN, ESP_MAX)
        self.posicion = max(self.posicion, 0)
        if self.tema not in TEMAS:
            self.tema = "sistema"

    @classmethod
    def cargar(cls, ruta: Path | None = None) -> Ajustes:
        ruta = ruta or CONFIG_FILE
        try:
            datos = json.loads(ruta.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cls()
        if not isinstance(datos, dict):
            return cls()
        defecto = cls()
        validos = {
            f.name: datos[f.name]
            for f in fields(cls)
            if f.name in datos and _tipo_valido(datos[f.name], getattr(defecto, f.name))
        }
        return cls(**validos)

    def guardar(self, ruta: Path | None = None) -> None:
        """Escritura atómica: un fallo a mitad no deja el archivo corrupto."""
        ruta = ruta or CONFIG_FILE
        temporal = ruta.with_suffix(".tmp")
        try:
            ruta.parent.mkdir(parents=True, exist_ok=True)
            temporal.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(temporal, ruta)
        except OSError:
            pass  # No impedir el uso de la app si no se puede escribir
