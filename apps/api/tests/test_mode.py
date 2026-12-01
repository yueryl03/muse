from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_health() -> None:
    client = TestClient(create_app(Settings(muse_mode="demo", database_url="")))
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_mode_demo() -> None:
    client = TestClient(create_app(Settings(muse_mode="demo", database_url="")))
    response = client.get("/v1/mode")
    assert response.status_code == 200
    assert response.json() == {"mode": "demo", "generation": "sample"}


def test_mode_live() -> None:
    client = TestClient(create_app(Settings(muse_mode="live", database_url="")))
    response = client.get("/v1/mode")
    assert response.json() == {"mode": "live", "generation": "live"}


def test_unknown_mode_stays_demo() -> None:
    client = TestClient(create_app(Settings(muse_mode="sometimes", database_url="")))
    assert client.get("/v1/mode").json()["mode"] == "demo"
