FROM python:3.14-slim

WORKDIR /app

COPY requirements-base.txt requirements-api.txt ./
RUN python -m pip install --no-cache-dir -r requirements-base.txt -r requirements-api.txt

COPY src ./src
COPY sql ./sql
COPY tests ./tests
COPY README.md ./README.md

ENV PYTHONUNBUFFERED=1

CMD ["python", "src/api/app.py"]
