import pytest

from fastreading import config


@pytest.fixture(autouse=True)
def config_temporal(tmp_path, monkeypatch):
    """Cada test usa su propio archivo de ajustes."""
    ruta = tmp_path / "ajustes.json"
    monkeypatch.setattr(config, "CONFIG_FILE", ruta)
    return ruta
