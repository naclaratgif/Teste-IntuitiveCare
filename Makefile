.PHONY: up down etl db import api web reset logs status rebuild clean

up:
	docker compose up -d db
	docker compose run --rm etl
	docker compose exec -T db psql -U intuitive -d intuitivecare -f /work/sql/ddl.sql
	docker compose exec -T db psql -U intuitive -d intuitivecare -f /work/sql/import_docker.sql
	docker compose up -d api web

etl:
	docker compose run --rm etl

import:
	docker compose exec -T db psql -U intuitive -d intuitivecare -f /work/sql/ddl.sql
	docker compose exec -T db psql -U intuitive -d intuitivecare -f /work/sql/import_docker.sql

down:
	docker compose down

reset:
	docker compose down -v
	docker compose up -d db
	docker compose run --rm etl
	docker compose exec -T db psql -U intuitive -d intuitivecare -f /work/sql/ddl.sql
	docker compose exec -T db psql -U intuitive -d intuitivecare -f /work/sql/import_docker.sql
	docker compose up -d api web

logs:
	docker compose logs -f --tail=200

status:
	docker compose ps

rebuild:
	docker compose build --no-cache

clean:
	docker compose down -v --rmi local
