from pathlib import Path
import csv


def test_validated_exists():
    path = Path("data/output/consolidado_validado.csv")
    assert path.exists()
    assert path.stat().st_size > 0


def test_enriched_has_extra_columns():
    path = Path("data/output/consolidado_enriquecido.csv")
    assert path.exists()
    with path.open("r", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
    assert "RegistroANS" in header
    assert "Modalidade" in header
    assert "UF" in header


def test_aggregation_exists():
    path = Path("data/output/despesas_agregadas.csv")
    assert path.exists()
    assert path.stat().st_size > 0
