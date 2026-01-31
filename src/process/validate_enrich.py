import csv
import sys
from pathlib import Path
from typing import Dict, Iterable, Tuple

sys.path.append(str(Path(__file__).resolve().parents[2]))

from src.process.validators import only_digits, valida_cnpj

CONSOLIDADO = Path("data/output/consolidado_despesas.csv")
CADASTRO = Path("data/raw/ans/Relatorio_cadop.csv")
OUT_DIR = Path("data/output")

VALIDADO = OUT_DIR / "consolidado_validado.csv"
ENRIQUECIDO = OUT_DIR / "consolidado_enriquecido.csv"
VALIDATION_REPORT = OUT_DIR / "relatorio_validacao.csv"
JOIN_REPORT = OUT_DIR / "relatorio_join.csv"


def load_cadastro() -> Tuple[Dict[str, Dict[str, str]], Dict[str, int]]:
    cadastro: Dict[str, Dict[str, str]] = {}
    dup_counter: Dict[str, int] = {}
    if not CADASTRO.exists():
        return cadastro, dup_counter
    for enc in ["utf-8", "latin-1"]:
        try:
            with open(CADASTRO, "r", encoding=enc, errors="ignore", newline="") as f:
                reader = csv.DictReader(f, delimiter=";")
                for row in reader:
                    cnpj = only_digits(row.get("CNPJ", ""))
                    if not cnpj:
                        continue
                    if cnpj in cadastro:
                        dup_counter[cnpj] = dup_counter.get(cnpj, 1) + 1
                        continue
                    cadastro[cnpj] = {
                        "RegistroANS": row.get("Registro_ANS") or row.get("RegistroANS") or "",
                        "Modalidade": row.get("Modalidade") or "",
                        "UF": row.get("UF") or "",
                    }
            return cadastro, dup_counter
        except Exception:
            continue
    return cadastro, dup_counter


def validate_and_write() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONSOLIDADO, "r", encoding="utf-8") as f_in, \
        open(VALIDADO, "w", newline="", encoding="utf-8") as f_out, \
        open(VALIDATION_REPORT, "w", newline="", encoding="utf-8") as f_rep:

        reader = csv.DictReader(f_in)
        writer = csv.DictWriter(f_out, fieldnames=reader.fieldnames)
        writer.writeheader()

        rep_writer = csv.DictWriter(f_rep, fieldnames=["tipo", "cnpj", "detalhe", "linha"])
        rep_writer.writeheader()

        for i, row in enumerate(reader, start=2):
            cnpj_raw = row.get("CNPJ", "")
            razao = (row.get("RazaoSocial") or "").strip()
            valor = row.get("ValorDespesas")
            try:
                valor_num = float(valor)
            except Exception:
                valor_num = None

            if not valida_cnpj(cnpj_raw):
                rep_writer.writerow({
                    "tipo": "cnpj_invalido",
                    "cnpj": cnpj_raw,
                    "detalhe": "descartado",
                    "linha": i
                })
                continue

            if not razao:
                rep_writer.writerow({
                    "tipo": "razao_social_vazia",
                    "cnpj": cnpj_raw,
                    "detalhe": "descartado",
                    "linha": i
                })
                continue

            if valor_num is None or valor_num <= 0:
                rep_writer.writerow({
                    "tipo": "valor_invalido",
                    "cnpj": cnpj_raw,
                    "detalhe": valor,
                    "linha": i
                })
                continue

            row["CNPJ"] = only_digits(cnpj_raw)
            writer.writerow(row)


def enrich() -> None:
    cadastro, dup_counter = load_cadastro()

    with open(VALIDADO, "r", encoding="utf-8") as f_in, \
        open(ENRIQUECIDO, "w", newline="", encoding="utf-8") as f_out, \
        open(JOIN_REPORT, "w", newline="", encoding="utf-8") as f_rep:

        reader = csv.DictReader(f_in)
        fieldnames = reader.fieldnames + ["RegistroANS", "Modalidade", "UF"]
        writer = csv.DictWriter(f_out, fieldnames=fieldnames)
        writer.writeheader()

        rep_writer = csv.DictWriter(f_rep, fieldnames=["tipo", "cnpj", "detalhe"])
        rep_writer.writeheader()

        for row in reader:
            cnpj = only_digits(row.get("CNPJ", ""))
            cadastro_row = cadastro.get(cnpj)
            if not cadastro_row:
                rep_writer.writerow({
                    "tipo": "sem_match_cadastro",
                    "cnpj": cnpj,
                    "detalhe": "mantido_sem_enriquecimento"
                })
                row.update({"RegistroANS": "", "Modalidade": "", "UF": ""})
                writer.writerow(row)
                continue

            row.update(cadastro_row)
            writer.writerow(row)

        for cnpj, count in dup_counter.items():
            rep_writer.writerow({
                "tipo": "duplicidade_cadastro",
                "cnpj": cnpj,
                "detalhe": f"{count} registros (usado o primeiro)"
            })


def main() -> int:
    if not CONSOLIDADO.exists():
        print("Arquivo consolidado nao encontrado. Execute a Etapa 1.")
        return 1
    if not CADASTRO.exists():
        print("Arquivo de cadastro nao encontrado. Execute download_operadoras.py.")
        return 1
    validate_and_write()
    enrich()
    print(f"Gerado: {VALIDADO}")
    print(f"Gerado: {ENRIQUECIDO}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
