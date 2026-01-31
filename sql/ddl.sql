-- PostgreSQL 10+

CREATE TABLE IF NOT EXISTS operadoras_cadastro (
    cnpj VARCHAR(14) PRIMARY KEY,
    registro_ans VARCHAR(20),
    modalidade VARCHAR(100),
    uf CHAR(2)
);

CREATE TABLE IF NOT EXISTS despesas_consolidadas (
    id BIGSERIAL PRIMARY KEY,
    cnpj VARCHAR(14) NOT NULL,
    razao_social TEXT NOT NULL,
    trimestre VARCHAR(7) NOT NULL, -- formato YYYY-QN
    ano INT NOT NULL,
    valor_despesas DECIMAL(15,2) NOT NULL,
    registro_ans VARCHAR(20),
    modalidade VARCHAR(100),
    uf CHAR(2),
    CONSTRAINT fk_cnpj FOREIGN KEY (cnpj) REFERENCES operadoras_cadastro (cnpj)
);

CREATE INDEX IF NOT EXISTS idx_despesas_cnpj ON despesas_consolidadas (cnpj);
CREATE INDEX IF NOT EXISTS idx_despesas_uf ON despesas_consolidadas (uf);
CREATE INDEX IF NOT EXISTS idx_despesas_trimestre ON despesas_consolidadas (ano, trimestre);

CREATE TABLE IF NOT EXISTS despesas_agregadas (
    razao_social TEXT NOT NULL,
    uf CHAR(2),
    total_despesas DECIMAL(15,2) NOT NULL,
    media_trimestre DECIMAL(15,2) NOT NULL,
    desvio_padrao DECIMAL(15,2) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_agregadas_uf ON despesas_agregadas (uf);
