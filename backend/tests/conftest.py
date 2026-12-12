import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.db import database
from app.main import app
from app.routers import wardrobe_router
from app.services import ml_pipeline


@pytest.fixture()
def temp_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Route all database calls to a temporary SQLite file instead of fitsense.db."""
    db_file = tmp_path / "test_fitsense.db"
    monkeypatch.setattr(database, "DB_PATH", str(db_file))
    database.init_db()
    return db_file


@pytest.fixture()
def temp_uploads(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Route wardrobe image uploads to a temporary directory."""
    uploads_dir = tmp_path / "wardrobe-images"
    uploads_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(wardrobe_router, "UPLOADS_DIR", str(uploads_dir))
    return uploads_dir


@pytest.fixture()
def mock_clip(monkeypatch: pytest.MonkeyPatch):
    """Mock CLIP model loading and inference so no weights are downloaded or loaded."""
    dummy_embedding = [0.1] * 512
    dummy_tags = {"category": "top", "style_tags": ["casual"]}

    monkeypatch.setattr(ml_pipeline, "load_model", lambda: (object(), object()))
    monkeypatch.setattr(ml_pipeline, "generate_embedding", lambda image: list(dummy_embedding))
    monkeypatch.setattr(ml_pipeline, "tag_image", lambda image: dict(dummy_tags))
    monkeypatch.setattr(ml_pipeline, "extract_dominant_color", lambda image: "blue")

    # wardrobe_router imports these functions directly at module import time
    monkeypatch.setattr(wardrobe_router, "generate_embedding", lambda image: list(dummy_embedding))
    monkeypatch.setattr(wardrobe_router, "tag_image", lambda image: dict(dummy_tags))
    monkeypatch.setattr(wardrobe_router, "extract_dominant_color", lambda image: "blue")

    return {
        "embedding": dummy_embedding,
        "tags": dummy_tags,
        "color": "blue",
    }


def register_user(client: TestClient, email: str, password: str = "secret123") -> dict:
    res = client.post("/auth/register", json={"email": email, "password": password})
    assert res.status_code == 201, res.text
    data = res.json()
    return {
        "user": data["user"],
        "token": data["access_token"],
        "headers": {"Authorization": f"Bearer {data['access_token']}"},
    }
