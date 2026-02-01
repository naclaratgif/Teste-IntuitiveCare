# Teste IntuitiveCare - Estagio

Este repositorio implementa o teste pratico descrito em `TESTE_ENTRADA_ESTAGIARIOS_v2.txt`.

## Como executar (passo a passo)

### Etapa 0 - Preparacao
1) Use o Python 3.14 do venv local:
   - `.venv/bin/python -V`
2) Instale dependencias base:
   - `.venv/bin/python -m pip install -r requirements-base.txt`

### Etapa 1 - Download + consolidacao (Teste 1)
1) Baixar cadastro (necessario para mapear REG_ANS -> CNPJ):
   - `.venv/bin/python src/ingest/download_operadoras.py`
2) Baixar os ZIPs:
   - `.venv/bin/python src/ingest/download_ans.py`
3) Extrair e consolidar:
   - `.venv/bin/python src/process/consolidate.py`

Arquivos gerados:
- `data/output/consolidado_despesas.csv`
- `data/output/consolidado_despesas.zip`
- `data/output/relatorio_inconsistencias.csv`

### Etapa 2 - Validacao, enriquecimento e agregacao (Teste 2)
1) Validar + enriquecer:
   - `.venv/bin/python src/process/validate_enrich.py`
2) Agregar:
   - `.venv/bin/python src/aggregate/aggregate.py`

Arquivos gerados:
- `data/output/consolidado_validado.csv`
- `data/output/consolidado_enriquecido.csv`
- `data/output/relatorio_validacao.csv`
- `data/output/relatorio_join.csv`
- `data/output/despesas_agregadas.csv`

### Etapa 3 - Banco de dados e analise (Teste 3)
Scripts em `sql/`:
- `sql/ddl.sql` (tabelas e indices)
- `sql/import.sql` (COPY e carga com staging)
- `sql/queries.sql` (consultas analiticas)

### Etapa 4 - API + Frontend (Teste 4)
1) Instale dependencias da API:
   - `.venv/bin/python -m pip install -r requirements-api.txt`
2) Inicie o servidor Flask:
   - `.venv/bin/python src/api/app.py`
3) Abra o frontend:
   - `src/web/index.html`

Colecao Postman:
- `postman/IntuitiveCare.postman_collection.json`

### Testes
- `.venv/bin/python -m pytest -q`

## Execucao completa via Docker (recomendado)
Fluxo passo a passo:
1) Subir banco:
   - `docker compose up -d db`
2) Rodar ETL (gera CSVs):
   - `docker compose run --rm etl`
3) Criar tabelas e importar no Postgres:
   - `docker compose exec -T db psql -U intuitive -d intuitivecare -f /work/sql/ddl.sql`
   - `docker compose exec -T db psql -U intuitive -d intuitivecare -f /work/sql/import_docker.sql`
4) Subir API + Frontend:
   - `docker compose up -d api web`
5) Acessar:
   - API: `http://localhost:8000/api/operadoras?page=1&limit=10`
   - Health: `http://localhost:8000/health`
   - Frontend: `http://localhost:8080`

Atalhos:
- `make up` (roda tudo)
- `make reset` (limpa volume do Postgres e reimporta)
- `make logs`
- `make status`
- `make rebuild`
- `make clean`

Docs detalhada: `docs/docker_flow.md`

## Estrutura do projeto
- `src/` codigo Python por etapas
- `sql/` scripts SQL (DDL, carga e analiticas)
- `tests/` testes automatizados
- `data/` dados baixados e gerados (nao versionados)
- `docs/` anotacoes e decisoes tecnicas
- `postman/` colecao Postman

## Diario de decisoes e trade-offs

### Etapa 0 - Preparacao do projeto
- Estrutura criada por areas (ingest/process/enrich/aggregate/api/web) para separar responsabilidades e facilitar manutencao.
- Dependencias base separadas em `requirements-base.txt` para evitar problemas de compilacao no Python 3.14.

### Etapa 1 - Download + consolidacao (Teste 1)
- **Trimestres usados:** 2025-Q1, 2025-Q2 e 2025-Q3 (ultimos 3 disponiveis no portal no momento da execucao).
- **Trade-off (memoria vs streaming):** processamento incremental (linha a linha) em vez de carregar tudo em memoria, reduzindo risco de estouro de RAM e tornando o pipeline mais resiliente.
- **Deteccao de formatos:** leitura generica de CSV/TXT com sniff de delimitador e suporte a XLSX via openpyxl. Para arquivos com REG_ANS, foi feito mapeamento para CNPJ usando o cadastro de operadoras.
- **Filtro de despesas:** os arquivos de demonstracoes contabeis usam a coluna `DESCRICAO`; considerei linhas que contem "EVENTO" ou "SINISTRO" para representar despesas com eventos/sinistros.
- **Inconsistencias tratadas:**
  - Valores zero/negativos sao mantidos no consolidado, mas registrados em `relatorio_inconsistencias.csv` para auditoria.
  - CNPJ com razao social diferente e registrado no relatorio para revisao manual.
  - Trimestres normalizados para `YYYY-QN`.

### Etapa 2 - Validacao, enriquecimento e agregacao (Teste 2)
- **Trade-off (CNPJ invalido):** optei por descartar registros com CNPJ invalido e registrar no `relatorio_validacao.csv`. Pro: integridade dos dados; contra: possivel perda de informacao caso o CNPJ esteja apenas formatado incorretamente.
- **Validacoes aplicadas:** CNPJ valido (digitos verificadores), Razao Social nao vazia e ValorDespesas positivo.
- **Trade-off (join):** join em memoria usando dicionario de CNPJ -> dados cadastrais. Pro: simples e rapido para volume moderado; contra: pode exigir mais RAM em volumes muito grandes.
- **Registros sem match:** mantidos no consolidado enriquecido com campos de cadastro vazios e anotados no `relatorio_join.csv`.
- **Duplicidade no cadastro:** usei o primeiro registro encontrado e registrei no `relatorio_join.csv`.
- **Trade-off (ordenacao):** ordenacao em memoria pela soma total; simples e suficiente para o tamanho esperado. Em volume muito alto, seria necessario sort externo ou banco.

### Etapa 3 - Banco de dados e analise (Teste 3)
- **Banco escolhido:** PostgreSQL (>=10) pela robustez de tipos e funcoes analiticas.
- **Trade-off (normalizacao):** optei por tabelas separadas (cadastro, consolidado, agregados). Pro: menos redundancia e melhor integridade; contra: mais joins em analises.
- **Tipos de dados:**
  - Monetario: `DECIMAL(15,2)` para precisao.
  - Datas: trimestre como `VARCHAR(7)` (YYYY-QN) e ano como `INT` para ordenar e filtrar com facilidade.
- **Importacao:** usei staging tables com texto e conversao com `NULLIF`/casts para tratar strings em campos numericos e valores ausentes. Linhas invalidas podem ser filtradas na insercao.

### Etapa 4 - API + Frontend (Teste 4)
- **Framework backend:** Flask (trade-off vs FastAPI). Pro: simples, sem dependencias nativas (compatibilidade com Python 3.14); contra: menos recursos automaticos de validacao.
- **Paginacao:** offset-based (page/limit) pela simplicidade e por ser suficiente para volume moderado.
- **Cache em estatisticas:** cache em memoria por 10 minutos para reduzir custo de agregacao. Pro: performance; contra: dados podem ficar levemente desatualizados.
- **Resposta paginada:** inclui `data + total + page + limit` para facilitar UX no frontend.
- **Busca:** feita no servidor (API) para evitar carregar todos os registros no cliente.
- **Estado no frontend:** controlado por estado local do componente Vue, evitando complexidade de store global.
- **Performance da tabela:** paginação server-side evita renderizar grandes volumes no cliente.
- **Tratamento de erros/loading:** mensagens simples e especificas por etapa de fetch; exibicao de loading durante requisicoes.

## Cloud e versionamento
- Sugerido: Dockerfile + deploy em Railway/Render. (Dockerfile incluido nesta versao)

## Correções Aplicadas

Todas as correções implementadas e testadas estão documentadas em `CORRECOES_APLICADAS.md`.

### Principais Correções:
- ✅ Correção de mapeamento de campos (snake_case vs PascalCase)
- ✅ Configuração de CORS na API
- ✅ Melhoria no tratamento de erros
- ✅ Formatação de valores monetários em padrão brasileiro
- ✅ Reposicionamento do gráfico de distribuição
- ✅ Implementação de modo detalhe (visualização individual)
- ✅ Tratamento robusto de CNPJs inválidos
- ✅ Melhorias na renderização do gráfico

Ver `CORRECOES_APLICADAS.md` para detalhes completos de cada correção.
