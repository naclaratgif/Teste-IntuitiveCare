from pathlib import Path


def test_sql_files_exist():
    assert Path("sql/ddl.sql").exists()
    assert Path("sql/import.sql").exists()
    assert Path("sql/queries.sql").exists()


def test_sql_has_queries():
    text = Path("sql/queries.sql").read_text(encoding="utf-8")
    assert "Query 1" in text
    assert "Query 2" in text
    assert "Query 3" in text
