"""FastReading: lectura palabra a palabra."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("fastreading")
except PackageNotFoundError:  # Ejecutado desde el código fuente sin instalar
    __version__ = "dev"
