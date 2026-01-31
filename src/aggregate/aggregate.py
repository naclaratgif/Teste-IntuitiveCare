import csv
import math
import sys
from collections import defaultdict
from pathlib import Path

ENRIQUECIDO = Path("data/output/consolidado_enriquecido.csv")
OUT_FILE = Path("data/output/despesas_agregadas.csv")


def aggregate() -> None:
    if not ENRIQUECIDO.exists():
        print("Arquivo enriquecido nao encontrado. Execute a etapa de validacao/enriquecimento.")
        sys.exit(1)

    # key: (RazaoSocial, UF)
    totals = defaultdict(float)
    counts = defaultdict(int)
    values = defaultdict(list)

    with open(ENRIQUECIDO, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            razao = (row.get("RazaoSocial") or "").strip()
            uf = (row.get("UF") or "").strip()
            try:
                valor = float(row.get("ValorDespesas") or 0)
            except Exception:
                continue
            key = (razao, uf)
            totals[key] += valor
            counts[key] += 1
            values[key].append(valor)

    rows = []
    for key, total in totals.items():
        razao, uf = key
        cnt = counts[key]
        media = total / cnt if cnt else 0
        # desvio padrao simples
        vals = values[key]
        if cnt > 1:
            mean = media
            var = sum((v - mean) ** 2 for v in vals) / cnt
            std = math.sqrt(var)
        else:
            std = 0.0
        rows.append({
            "RazaoSocial": razao,
            "UF": uf,
            "TotalDespesas": round(total, 2),
            "MediaTrimestre": round(media, 2),
            "DesvioPadrao": round(std, 2),
        })

    rows.sort(key=lambda r: r["TotalDespesas"], reverse=True)

    with open(OUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["RazaoSocial", "UF", "TotalDespesas", "MediaTrimestre", "DesvioPadrao"])
        writer.writeheader()
        for r in rows:
            writer.writerow(r)


def main() -> int:
    aggregate()
    print(f"Gerado: {OUT_FILE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
