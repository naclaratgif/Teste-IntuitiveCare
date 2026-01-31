# Fluxo completo via Docker

## Subir banco
- `docker compose up -d db`

## Rodar ETL (gera CSVs)
- `docker compose run --rm etl`

## Criar tabelas e importar no Postgres
- `docker compose exec -T db psql -U intuitive -d intuitivecare -f /work/sql/ddl.sql`
- `docker compose exec -T db psql -U intuitive -d intuitivecare -f /work/sql/import_docker.sql`

## Subir API e Frontend
- `docker compose up -d api web`

## Acessar
- API: `http://localhost:8000/api/operadoras?page=1&limit=10`
- Health: `http://localhost:8000/health`
- Frontend: `http://localhost:8080`

## Atalhos
- `make up`
- `make reset` (limpa volume do Postgres e reimporta)
- `make logs`
- `make status`
- `make rebuild`
- `make clean`
