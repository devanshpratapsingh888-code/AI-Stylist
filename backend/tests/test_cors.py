from fastapi.testclient import TestClient

from app.main import ALLOWED_ORIGINS, app


def test_allowed_local_origins_configured():
    assert "http://localhost:5173" in ALLOWED_ORIGINS
    assert "http://127.0.0.1:5173" in ALLOWED_ORIGINS


def test_cors_allows_local_frontend_origin(temp_db, mock_clip):
    with TestClient(app) as client:
        res = client.get("/", headers={"Origin": "http://localhost:5173"})
        assert res.status_code == 200
        assert res.headers.get("access-control-allow-origin") == "http://localhost:5173"
        assert res.headers.get("access-control-allow-credentials") != "true"

        preflight = client.options(
            "/wardrobe/upload",
            headers={
                "Origin": "http://127.0.0.1:5173",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type",
            },
        )
        assert preflight.status_code == 200
        assert preflight.headers.get("access-control-allow-origin") == "http://127.0.0.1:5173"
        assert preflight.headers.get("access-control-allow-credentials") != "true"


def test_cors_denies_other_origin(temp_db, mock_clip):
    with TestClient(app) as client:
        res = client.get("/", headers={"Origin": "https://evil.example"})
        assert res.status_code == 200
        assert "access-control-allow-origin" not in res.headers

        preflight = client.options(
            "/wardrobe/upload",
            headers={
                "Origin": "https://evil.example",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type",
            },
        )
        assert preflight.status_code == 400
        assert "access-control-allow-origin" not in preflight.headers
