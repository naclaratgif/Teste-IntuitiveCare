import csv
import re
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, Iterator, List, Optional

from openpyxl import load_workbook

RAW_DIR = Path("data/raw/ans")
EXTRACT_DIR = Path("data/interim/extracted")
OUT_DIR = Path("data/output")
CADASTRO = Path("data/raw/ans/Relatorio_cadop.csv")

TARGET_COLUMNS = ["CNPJ", "RazaoSocial", "Trimestre", "Ano", "ValorDespesas"]


@dataclass
class SourceRef:
    year: int
    quarter: int
    path: Path


def iter_zip_files() -> Iterable[SourceRef]:
    for quarter_dir in RAW_DIR.glob("*Q*"):
        m = re.match(r"(\d{4})-Q([1-4])", quarter_dir.name)
        if not m:
            continue
        year = int(m.group(1))
        quarter = int(m.group(2))
        for z in quarter_dir.glob("*.zip"):
            yield SourceRef(year=year, quarter=quarter, path=z)


def unzip_all() -> list[SourceRef]:
    EXTRACT_DIR.mkdir(parents=True, exist_ok=True)
    sources = []
    for src in iter_zip_files():
        out_dir = EXTRACT_DIR / f"{src.year}-Q{src.quarter}" / src.path.stem
        if out_dir.exists():
            sources.append(src)
            continue
        out_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(src.path, "r") as zf:
            zf.extractall(out_dir)
        sources.append(src)
    return sources


def detect_files(root: Path) -> list[Path]:
    files = []
    for p in root.rglob("*"):
        if p.is_file() and p.suffix.lower() in {".csv", ".txt", ".xlsx", ".xls"}:
            files.append(p)
    return files


def only_digits(value: str) -> str:
    return re.sub(r"\D", "", value or "")


def load_registro_map() -> Dict[str, Dict[str, str]]:
    if not CADASTRO.exists():
        return {}
    mapping: Dict[str, Dict[str, str]] = {}
    with open(CADASTRO, "r", encoding="utf-8", errors="ignore", newline="") as f:
        reader = csv.DictReader(f, delimiter=";")
        for row in reader:
            reg = (row.get("REGISTRO_OPERADORA") or row.get("Registro_ANS") or "").strip()
            cnpj = only_digits(row.get("CNPJ", ""))
            razao = (row.get("Razao_Social") or row.get("RazaoSocial") or "").strip()
            if reg and cnpj:
                mapping[reg] = {"CNPJ": cnpj, "RazaoSocial": razao}
    return mapping


def normalize_header(headers: List[str]) -> Dict[str, str] | None:
    normalized = [re.sub(r"\s+", " ", h.strip()) for h in headers]

    def find_col(patterns: list[str]) -> str | None:
        for original, h in zip(headers, normalized):
            h_low = h.lower()
            for p in patterns:
                if p in h_low:
                    return original
        return None

    cnpj = find_col(["cnpj"])
    razao = find_col(["razao", "razão", "empresa", "operadora"])
    valor = find_col(["despesa", "sinistro", "evento", "valor", "vl_saldo_final"])
    reg_ans = find_col(["reg_ans", "registro", "registro_operadora"])
    descricao = find_col(["descricao", "descrição"])

    return {
        "cnpj": cnpj or "",
        "razao": razao or "",
        "valor": valor or "",
        "reg_ans": reg_ans or "",
        "descricao": descricao or "",
    }


def parse_valor(value: str) -> float | None:
    if value is None:
        return None
    s = str(value).strip()
    if s == "":
        return None
    s = s.replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def read_csv_rows(path: Path) -> Iterator[Dict[str, str]]:
    for enc in ["utf-8", "latin-1"]:
        try:
            with open(path, "r", encoding=enc, errors="ignore", newline="") as f:
                sample = f.read(4096)
                f.seek(0)
                try:
                    dialect = csv.Sniffer().sniff(sample)
                except Exception:
                    dialect = csv.excel
                reader = csv.DictReader(f, dialect=dialect)
                for row in reader:
                    yield row
            return
        except Exception:
            continue


def read_xlsx_rows(path: Path) -> Iterator[Dict[str, str]]:
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb.active
    rows = ws.iter_rows(values_only=True)
    try:
        headers = [str(h).strip() if h is not None else "" for h in next(rows)]
    except StopIteration:
        return
    for row in rows:
        data = {headers[i]: ("" if row[i] is None else str(row[i])) for i in range(len(headers))}
        yield data


def iter_rows(path: Path) -> Iterator[Dict[str, str]]:
    if path.suffix.lower() in {".csv", ".txt"}:
        yield from read_csv_rows(path)
    elif path.suffix.lower() in {".xlsx", ".xls"}:
        yield from read_xlsx_rows(path)


def is_despesa_descricao(texto: str) -> bool:
    if not texto:
        return False
    t = texto.upper()
    return "EVENTO" in t or "SINISTRO" in t


def consolidate() -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_csv = OUT_DIR / "consolidado_despesas.csv"
    incons_csv = OUT_DIR / "relatorio_inconsistencias.csv"

    registro_map = load_registro_map()

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=TARGET_COLUMNS)
        writer.writeheader()

    inconsist_rows: List[Dict[str, str]] = []

    for src in unzip_all():
        root = EXTRACT_DIR / f"{src.year}-Q{src.quarter}" / src.path.stem
        files = detect_files(root)
        for file in files:
            row_iter = iter_rows(file)
            try:
                first = next(row_iter)
            except StopIteration:
                continue

            headers = list(first.keys())
            col_map = normalize_header(headers)
            if not col_map:
                continue

            def normalize_row(row: Dict[str, str]) -> Optional[Dict[str, str]]:
                descricao = row.get(col_map["descricao"], "") if col_map["descricao"] else ""
                if col_map["descricao"] and not is_despesa_descricao(descricao):
                    return None

                cnpj = row.get(col_map["cnpj"], "") if col_map["cnpj"] else ""
                razao = row.get(col_map["razao"], "") if col_map["razao"] else ""
                valor_raw = row.get(col_map["valor"], "") if col_map["valor"] else ""
                valor_num = parse_valor(valor_raw)

                if (not cnpj or not razao) and col_map["reg_ans"]:
                    reg = str(row.get(col_map["reg_ans"], "")).strip()
                    ref = registro_map.get(reg)
                    if ref:
                        cnpj = ref.get("CNPJ", "")
                        razao = ref.get("RazaoSocial", "")

                if not cnpj or not razao or valor_num is None:
                    return None

                return {
                    "CNPJ": str(cnpj).strip(),
                    "RazaoSocial": str(razao).strip(),
                    "Trimestre": f"{src.year}-Q{src.quarter}",
                    "Ano": str(src.year),
                    "ValorDespesas": str(valor_num),
                }

            with open(out_csv, "a", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=TARGET_COLUMNS)

                for row in [first]:
                    norm = normalize_row(row)
                    if not norm:
                        continue
                    if float(norm["ValorDespesas"]) <= 0:
                        inconsist_rows.append({
                            "tipo": "valor_zero_ou_negativo",
                            "cnpj": norm["CNPJ"],
                            "detalhe": norm["ValorDespesas"],
                            "arquivo": str(file)
                        })
                    writer.writerow(norm)

                for row in row_iter:
                    norm = normalize_row(row)
                    if not norm:
                        continue
                    if float(norm["ValorDespesas"]) <= 0:
                        inconsist_rows.append({
                            "tipo": "valor_zero_ou_negativo",
                            "cnpj": norm["CNPJ"],
                            "detalhe": norm["ValorDespesas"],
                            "arquivo": str(file)
                        })
                    writer.writerow(norm)

    cnpj_to_razao: Dict[str, set] = {}
    with open(out_csv, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            cnpj_to_razao.setdefault(r["CNPJ"], set()).add(r["RazaoSocial"])
    for cnpj, razoes in cnpj_to_razao.items():
        if len(razoes) > 1:
            inconsist_rows.append({
                "tipo": "cnpj_razao_social_inconsistente",
                "cnpj": cnpj,
                "detalhe": f"{len(razoes)} razoes sociais",
                "arquivo": "consolidado"
            })

    if inconsist_rows:
        with open(incons_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["tipo", "cnpj", "detalhe", "arquivo"])
            writer.writeheader()
            for r in inconsist_rows:
                writer.writerow(r)

    return out_csv


def zip_output(csv_path: Path) -> Path:
    zip_path = OUT_DIR / "consolidado_despesas.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(csv_path, arcname=csv_path.name)
    return zip_path


def main() -> int:
    if not RAW_DIR.exists():
        print("Nenhum dado encontrado em data/raw/ans. Execute o download primeiro.")
        return 1
    if not CADASTRO.exists():
        print("Arquivo de cadastro nao encontrado. Execute download_operadoras.py antes desta etapa.")
        return 1
    csv_path = consolidate()
    zip_output(csv_path)
    print(f"Gerado: {csv_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
