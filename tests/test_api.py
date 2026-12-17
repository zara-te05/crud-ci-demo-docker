import sqlite3

import pytest
from fastapi.testclient import TestClient

from crud_app import __version__
from crud_app.api import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app(str(tmp_path / "api.db"))
    with TestClient(app) as c:
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "version": __version__}


def test_frontend_is_served(client):
    r = client.get("/")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/html")
    assert "<title>Tareas" in r.text


def test_crud_flow(client):
    r = client.post("/tasks", json={"title": "Desde la API"})
    assert r.status_code == 201
    task = r.json()
    assert task == {
        "id": 1,
        "title": "Desde la API",
        "done": False,
        "priority": "medium",
    }

    assert client.get("/tasks").json() == [task]
    assert client.get("/tasks/1").json() == task

    r = client.patch("/tasks/1", json={"done": True, "priority": "high"})
    assert r.status_code == 200
    assert r.json()["done"] is True
    assert r.json()["priority"] == "high"

    r = client.delete("/tasks/1")
    assert r.status_code == 204
    assert client.get("/tasks").json() == []


def test_filters(client):
    client.post("/tasks", json={"title": "Comprar pan", "priority": "low"})
    client.post("/tasks", json={"title": "Pagar renta", "priority": "high"})
    client.post("/tasks", json={"title": "Comprar leche", "priority": "high"})
    client.patch("/tasks/2", json={"done": True})

    def titles(**params):
        return [t["title"] for t in client.get("/tasks", params=params).json()]

    assert titles(priority="high") == ["Pagar renta", "Comprar leche"]
    assert titles(done=True) == ["Pagar renta"]
    assert titles(done=False, priority="high") == ["Comprar leche"]
    assert titles(q="comprar") == ["Comprar pan", "Comprar leche"]
    assert client.get("/tasks", params={"priority": "urgent"}).status_code == 422


def test_stats_and_clear_completed(client):
    assert client.get("/stats").json()["completion_pct"] == 0.0

    for title, prio in [("A", "high"), ("B", "high"), ("C", "low"), ("D", "low")]:
        client.post("/tasks", json={"title": title, "priority": prio})
    client.patch("/tasks/1", json={"done": True})

    assert client.get("/stats").json() == {
        "total": 4,
        "done": 1,
        "pending": 3,
        "completion_pct": 25.0,
        "pending_by_priority": {"low": 2, "medium": 0, "high": 1},
    }

    r = client.delete("/tasks/completed")
    assert r.status_code == 200
    assert r.json() == {"deleted": 1}
    assert client.get("/stats").json()["total"] == 3


def test_not_found(client):
    assert client.get("/tasks/99").status_code == 404
    assert client.patch("/tasks/99", json={"done": True}).status_code == 404
    assert client.delete("/tasks/99").status_code == 404


def test_validation(client):
    assert client.post("/tasks", json={"title": ""}).status_code == 422
    assert client.post("/tasks", json={}).status_code == 422
    bad = {"title": "X", "priority": "urgent"}
    assert client.post("/tasks", json=bad).status_code == 422
    # Solo espacios: pasa Pydantic pero lo rechaza el repositorio
    assert client.post("/tasks", json={"title": "   "}).status_code == 422


def test_migrates_database_from_v0_2(tmp_path):
    """Una base creada por la versión 0.2.0 (sin columna priority) sigue sirviendo."""
    db = tmp_path / "old.db"
    conn = sqlite3.connect(db)
    conn.execute(
        "CREATE TABLE tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "title TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0)"
    )
    conn.execute("INSERT INTO tasks (title, done) VALUES ('Tarea vieja', 1)")
    conn.commit()
    conn.close()

    with TestClient(create_app(str(db))) as c:
        assert c.get("/tasks/1").json() == {
            "id": 1,
            "title": "Tarea vieja",
            "done": True,
            "priority": "medium",
        }
