from pathlib import Path
import csv


def test_raw_zips_exist():
    raw = Path("data/raw/ans")
    assert raw.exists()
    assert any(raw.rglob("*.zip"))


def test_extracted_files_exist():
    extracted = Path("data/interim/extracted")
    assert extracted.exists()
    assert any(extracted.rglob("*.csv"))


def test_consolidated_schema():
    path = Path("data/output/consolidado_despesas.csv")
    assert path.exists()
    with path.open("r", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
    assert header == ["CNPJ", "RazaoSocial", "Trimestre", "Ano", "ValorDespesas"]
