import os
import time
from typing import Any, Dict, List

import pg8000
from flask import Flask, jsonify, request

app = Flask(__name__)

# Adiciona headers CORS manualmente
@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,POST,PUT,DELETE,OPTIONS')
    return response

_cache_stats = {"value": None, "expires": 0}


def get_conn():
    return pg8000.connect(
        host=os.getenv("DB_HOST", "db"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME", "intuitivecare"),
        user=os.getenv("DB_USER", "intuitive"),
        password=os.getenv("DB_PASSWORD", "intuitive"),
    )


def fetch_all(cur) -> List[Dict[str, Any]]:
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, row)) for row in cur.fetchall()]


@app.get("/health")
def health():
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                cur.fetchone()
        return jsonify({"status": "ok", "db": "ok"})
    except Exception:
        return jsonify({"status": "degraded", "db": "error"}), 503


@app.get("/api/operadoras")
def list_operadoras():
    page = int(request.args.get("page", 1))
    limit = int(request.args.get("limit", 10))
    q = (request.args.get("q") or "").strip().lower()
    offset = (page - 1) * limit

    where = ""
    params: List[Any] = []
    if q:
        where = "WHERE LOWER(razao_social) LIKE %s OR cnpj LIKE %s"
        like = f"%{q}%"
        params.extend([like, like])

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(f"SELECT COUNT(DISTINCT cnpj) FROM despesas_consolidadas {where}", params)
            total = cur.fetchone()[0]

            cur.execute(
                f"""
                SELECT DISTINCT ON (cnpj) cnpj, razao_social, registro_ans, modalidade, uf
                FROM despesas_consolidadas
                {where}
                ORDER BY cnpj
                LIMIT %s OFFSET %s
                """,
                params + [limit, offset],
            )
            data = fetch_all(cur)

    return jsonify({"data": data, "total": total, "page": page, "limit": limit})


@app.get("/api/operadoras/<cnpj>")
def get_operadora(cnpj: str):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT DISTINCT ON (cnpj) cnpj, razao_social, registro_ans, modalidade, uf
                FROM despesas_consolidadas
                WHERE cnpj = %s
                ORDER BY cnpj
                """,
                (cnpj,),
            )
            row = cur.fetchone()
            if not row:
                return jsonify({"error": "Operadora nao encontrada"}), 404
            cols = [c[0] for c in cur.description]
            return jsonify(dict(zip(cols, row)))


@app.get("/api/operadoras/<cnpj>/despesas")
def get_despesas(cnpj: str):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT trimestre, ano, valor_despesas
                FROM despesas_consolidadas
                WHERE cnpj = %s
                ORDER BY ano, trimestre
                """,
                (cnpj,),
            )
            rows = fetch_all(cur)
            if not rows:
                return jsonify({"error": "Operadora nao encontrada"}), 404
            return jsonify({"cnpj": cnpj, "despesas": rows})


@app.get("/api/estatisticas")
def get_estatisticas():
    now = time.time()
    if _cache_stats["value"] and _cache_stats["expires"] > now:
        return jsonify(_cache_stats["value"])

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COALESCE(SUM(total_despesas),0), COALESCE(AVG(total_despesas),0) FROM despesas_agregadas")
            total, media = cur.fetchone()

            cur.execute(
                """
                SELECT razao_social, uf, total_despesas, media_trimestre, desvio_padrao
                FROM despesas_agregadas
                ORDER BY total_despesas DESC
                LIMIT 5
                """
            )
            top5 = fetch_all(cur)

            cur.execute(
                """
                SELECT uf, SUM(valor_despesas) AS total
                FROM despesas_consolidadas
                WHERE uf IS NOT NULL AND uf <> ''
                GROUP BY uf
                ORDER BY total DESC
                """
            )
            uf_data = fetch_all(cur)

    result = {
        "total_despesas": round(float(total), 2),
        "media_despesas": round(float(media), 2),
        "top5_operadoras": top5,
        "despesas_por_uf": uf_data,
    }

    _cache_stats["value"] = result
    _cache_stats["expires"] = now + 600
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=8000)
