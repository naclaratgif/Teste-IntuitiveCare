-- PostgreSQL 10+
-- Paths assumindo volume do projeto montado em /work

CREATE TEMP TABLE staging_consolidado (
    cnpj TEXT,
    razao_social TEXT,
    trimestre TEXT,
    ano TEXT,
    valor_despesas TEXT,
    registro_ans TEXT,
    modalidade TEXT,
    uf TEXT
);

CREATE TEMP TABLE staging_agregado (
    razao_social TEXT,
    uf TEXT,
    total_despesas TEXT,
    media_trimestre TEXT,
    desvio_padrao TEXT
);

CREATE TEMP TABLE staging_cadastro (
    registro_operadora TEXT,
    cnpj TEXT,
    razao_social TEXT,
    nome_fantasia TEXT,
    modalidade TEXT,
    logradouro TEXT,
    numero TEXT,
    complemento TEXT,
    bairro TEXT,
    cidade TEXT,
    uf TEXT,
    cep TEXT,
    ddd TEXT,
    telefone TEXT,
    fax TEXT,
    endereco_eletronico TEXT,
    representante TEXT,
    cargo_representante TEXT,
    regiao_de_comercializacao TEXT,
    data_registro_ans TEXT
);

COPY staging_consolidado (cnpj, razao_social, trimestre, ano, valor_despesas, registro_ans, modalidade, uf)
FROM '/work/data/output/consolidado_enriquecido.csv'
DELIMITER ',' CSV HEADER ENCODING 'UTF8';

COPY staging_agregado (razao_social, uf, total_despesas, media_trimestre, desvio_padrao)
FROM '/work/data/output/despesas_agregadas.csv'
DELIMITER ',' CSV HEADER ENCODING 'UTF8';

COPY staging_cadastro
FROM '/work/data/raw/ans/Relatorio_cadop.csv'
DELIMITER ';' CSV HEADER ENCODING 'UTF8';

INSERT INTO operadoras_cadastro (cnpj, registro_ans, modalidade, uf)
SELECT DISTINCT
    regexp_replace(cnpj, '\\D', '', 'g') AS cnpj,
    NULLIF(registro_operadora, '') AS registro_ans,
    NULLIF(modalidade, '') AS modalidade,
    NULLIF(uf, '') AS uf
FROM staging_cadastro
WHERE regexp_replace(cnpj, '\\D', '', 'g') <> '';

INSERT INTO despesas_consolidadas (
    cnpj, razao_social, trimestre, ano, valor_despesas, registro_ans, modalidade, uf
)
SELECT
    regexp_replace(cnpj, '\\D', '', 'g') AS cnpj,
    NULLIF(razao_social, '') AS razao_social,
    NULLIF(trimestre, '') AS trimestre,
    NULLIF(ano, '')::INT AS ano,
    NULLIF(valor_despesas, '')::DECIMAL(15,2) AS valor_despesas,
    NULLIF(registro_ans, '') AS registro_ans,
    NULLIF(modalidade, '') AS modalidade,
    NULLIF(uf, '') AS uf
FROM staging_consolidado
WHERE NULLIF(valor_despesas, '') IS NOT NULL
  AND NULLIF(razao_social, '') IS NOT NULL
  AND regexp_replace(cnpj, '\\D', '', 'g') <> '';

INSERT INTO despesas_agregadas (razao_social, uf, total_despesas, media_trimestre, desvio_padrao)
SELECT
    NULLIF(razao_social, ''),
    NULLIF(uf, ''),
    NULLIF(total_despesas, '')::DECIMAL(15,2),
    NULLIF(media_trimestre, '')::DECIMAL(15,2),
    NULLIF(desvio_padrao, '')::DECIMAL(15,2)
FROM staging_agregado
WHERE NULLIF(total_despesas, '') IS NOT NULL;
