from pathlib import Path


def test_consolidated_has_rows():
    path = Path("data/output/consolidado_despesas.csv")
    assert path.exists()
    assert path.stat().st_size > 0


def test_enriched_has_rows():
    path = Path("data/output/consolidado_enriquecido.csv")
    assert path.exists()
    assert path.stat().st_size > 0
