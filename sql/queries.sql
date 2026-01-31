-- PostgreSQL 10+

-- Query 1: 5 operadoras com maior crescimento percentual entre primeiro e ultimo trimestre analisado
WITH base AS (
    SELECT
        cnpj,
        razao_social,
        (ano * 10 + SUBSTRING(trimestre FROM 7 FOR 1)::INT) AS trimestre_ord,
        valor_despesas
    FROM despesas_consolidadas
), ranked AS (
    SELECT
        cnpj,
        razao_social,
        FIRST_VALUE(valor_despesas) OVER (PARTITION BY cnpj ORDER BY trimestre_ord) AS valor_inicio,
        LAST_VALUE(valor_despesas) OVER (PARTITION BY cnpj ORDER BY trimestre_ord
            ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS valor_fim
    FROM base
), growth AS (
    SELECT DISTINCT
        cnpj,
        razao_social,
        valor_inicio,
        valor_fim,
        CASE
            WHEN valor_inicio = 0 THEN NULL
            ELSE ((valor_fim - valor_inicio) / valor_inicio) * 100
        END AS crescimento_percentual
    FROM ranked
)
SELECT *
FROM growth
WHERE crescimento_percentual IS NOT NULL
ORDER BY crescimento_percentual DESC
LIMIT 5;

-- Query 2: distribuicao por UF + top 5 estados com maiores despesas e media por operadora
WITH total_uf AS (
    SELECT uf, SUM(valor_despesas) AS total
    FROM despesas_consolidadas
    GROUP BY uf
), media_operadora AS (
    SELECT uf, AVG(total_operadora) AS media_por_operadora
    FROM (
        SELECT uf, cnpj, SUM(valor_despesas) AS total_operadora
        FROM despesas_consolidadas
        GROUP BY uf, cnpj
    ) t
    GROUP BY uf
)
SELECT t.uf, t.total, m.media_por_operadora
FROM total_uf t
JOIN media_operadora m ON t.uf = m.uf
ORDER BY t.total DESC
LIMIT 5;

-- Query 3: operadoras com despesas acima da media geral em pelo menos 2 dos 3 trimestres
WITH base AS (
    SELECT
        cnpj,
        (ano * 10 + SUBSTRING(trimestre FROM 7 FOR 1)::INT) AS trimestre_ord,
        valor_despesas
    FROM despesas_consolidadas
), media_trimestre AS (
    SELECT trimestre_ord, AVG(valor_despesas) AS media
    FROM base
    GROUP BY trimestre_ord
), acima_media AS (
    SELECT b.cnpj, b.trimestre_ord
    FROM base b
    JOIN media_trimestre m ON b.trimestre_ord = m.trimestre_ord
    WHERE b.valor_despesas > m.media
), contagem AS (
    SELECT cnpj, COUNT(DISTINCT trimestre_ord) AS qt
    FROM acima_media
    GROUP BY cnpj
)
SELECT COUNT(*) AS operadoras_acima_media_em_2_trimestres
FROM contagem
WHERE qt >= 2;
