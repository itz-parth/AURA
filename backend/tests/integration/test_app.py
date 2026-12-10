from fastapi.testclient import TestClient
from app.main import fastapi_app


client = TestClient(fastapi_app)


def test_app_imports_and_routes_registered():
    assert len(fastapi_app.routes) > 0


def test_register_endpoint_exists():
    response = client.post("/auth/register", json={})
    assert response.status_code in (400, 422)


def test_login_endpoint_exists():
    response = client.post("/auth/login", json={})
    assert response.status_code in (400, 422)


def test_music_search_endpoint_exists():
    response = client.get("/music/search")
    assert response.status_code in (400, 422)


def test_health_endpoint_answers_get_and_head():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

    assert client.head("/").status_code == 200
