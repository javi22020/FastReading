"""Texto y estado de la lectura palabra a palabra, independientes de la interfaz."""

from __future__ import annotations

import codecs

PUNTUACION = (".", ",", ";", ":", "!", "?", "…")
CIERRES = "\"'»”’)]}—"  # Pueden ir detrás del signo: «¿Vienes?», (sí.)


def decodificar(datos: bytes) -> str:
    """Convierte el contenido de un archivo en texto. Lanza ValueError si no es texto."""
    if datos.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return datos.decode("utf-16", errors="replace")
    if b"\0" in datos:  # PDF, Word, imágenes…
        raise ValueError("El archivo no es de texto")
    try:
        return datos.decode("utf-8-sig")
    except UnicodeDecodeError:
        return datos.decode("cp1252", errors="replace")


class Lector:
    def __init__(self) -> None:
        self.palabras: list[str] = []
        self.indice = 0
        self.terminado = False

    def cargar(self, texto: str, indice: int = 0) -> None:
        self.palabras = texto.split()
        self.indice = min(max(indice, 0), max(self.total - 1, 0))
        self.terminado = False

    @property
    def total(self) -> int:
        return len(self.palabras)

    @property
    def palabra(self) -> str | None:
        return self.palabras[self.indice] if self.palabras else None

    def reiniciar(self) -> None:
        self.indice = 0
        self.terminado = False

    def preparar_inicio(self) -> None:
        """Si la lectura había terminado, vuelve al principio."""
        if self.terminado:
            self.reiniciar()

    def avanzar(self) -> bool:
        """Pasa a la siguiente palabra. Devuelve False (y marca el final) si no hay más."""
        if self.indice + 1 >= self.total:
            self.terminado = bool(self.palabras)
            return False
        self.indice += 1
        return True

    def mover(self, paso: int) -> None:
        if not self.palabras:
            return
        self.indice = min(max(self.indice + paso, 0), self.total - 1)
        self.terminado = False

    def intervalo_ms(self, palabras_por_minuto: int, pausa_puntuacion: bool) -> int:
        """Tiempo que se muestra la palabra actual."""
        ms = 60_000 // max(palabras_por_minuto, 1)
        palabra = self.palabra
        if pausa_puntuacion and palabra and palabra.rstrip(CIERRES).endswith(PUNTUACION):
            ms *= 2
        return ms
