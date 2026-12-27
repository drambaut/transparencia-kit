import transparencia_kit


def test_version_es_semver():
    partes = transparencia_kit.__version__.split(".")
    assert len(partes) == 3
    assert all(p.isdigit() for p in partes)
