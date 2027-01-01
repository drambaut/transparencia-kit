from datetime import date

import pytest

from transparencia_kit import changelog

# Los ejemplos están fechados en enero de 2026: se fija «hoy» para que las pruebas no dependan
# del reloj (y no empiecen a fallar cuando los ejemplos cumplan 12 meses).
HOY = date(2026, 6, 30)


@pytest.fixture(autouse=True)
def hoy_fijo(monkeypatch):
    monkeypatch.setattr(changelog, "hoy", lambda: HOY)
    return HOY
