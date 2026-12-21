"""Pruebas mínimas de la fundación del proyecto."""

import jarvis


def test_package_exposes_version() -> None:
    """El paquete debe poder importarse y exponer su versión inicial."""

    assert jarvis.__version__ == "0.1.0"
