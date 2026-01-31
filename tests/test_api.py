import os
import time
import requests

BASE = os.getenv("API_BASE", "http://localhost:8000")


def test_health():
    r = requests.get(f"{BASE}/health", timeout=10)
    assert r.status_code == 200
    data = r.json()
    assert data.get("status") == "ok"


def test_operadoras():
    r = requests.get(f"{BASE}/api/operadoras?page=1&limit=2", timeout=10)
    assert r.status_code == 200
    data = r.json()
    assert "data" in data
    assert len(data["data"]) <= 2


def test_estatisticas():
    r = requests.get(f"{BASE}/api/estatisticas", timeout=10)
    assert r.status_code == 200
    data = r.json()
    assert "total_despesas" in data
