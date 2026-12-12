import io
import json
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

from app.db import database
from app.main import app
from tests.conftest import register_user


def _make_jpeg_bytes(color=(30, 80, 180)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (32, 32), color=color).save(buf, format="JPEG")
    buf.seek(0)
    return buf.getvalue()


def test_health_check(temp_db, mock_clip):
    with TestClient(app) as client:
        res = client.get("/")
    assert res.status_code == 200
    assert res.json() == {"status": "healthy", "service": "FitSense API"}


def test_wardrobe_upload_and_delete(temp_db: Path, temp_uploads: Path, mock_clip):
    real_db = Path(database.__file__).resolve().parents[2] / "fitsense.db"
    assert temp_db.resolve() != real_db
    assert str(database.DB_PATH) == str(temp_db)

    img_bytes = _make_jpeg_bytes()
    with TestClient(app) as client:
        auth = register_user(client, "alice@example.com")
        user_id = auth["user"]["id"]

        upload_res = client.post(
            "/wardrobe/upload",
            headers=auth["headers"],
            files={"file": ("shirt.jpg", img_bytes, "image/jpeg")},
        )
        assert upload_res.status_code == 201, upload_res.text
        item = upload_res.json()
        item_id = item["id"]

        assert item["user_id"] == user_id
        assert item["category"] == mock_clip["tags"]["category"]
        assert item["color"] == mock_clip["color"]
        assert item["style_tags"] == mock_clip["tags"]["style_tags"]
        with database.get_db() as db:
            row = db.execute("SELECT embedding FROM wardrobe_items WHERE id = ?", (item_id,)).fetchone()
            assert row is not None
            assert len(json.loads(row["embedding"])) == 512

        # File was written inside temp_uploads, not real backend/uploads
        uploaded_files = list((temp_uploads / user_id).glob("*.jpg"))
        assert len(uploaded_files) == 1

        # Item is returned by GET /wardrobe
        list_res = client.get("/wardrobe", headers=auth["headers"])
        assert list_res.status_code == 200
        assert [row["id"] for row in list_res.json()] == [item_id]

        # Delete removes both DB row and uploaded file
        del_res = client.delete(f"/wardrobe/{item_id}", headers=auth["headers"])
        assert del_res.status_code == 204
        assert not uploaded_files[0].exists()

        list_after = client.get("/wardrobe", headers=auth["headers"])
        assert list_after.status_code == 200
        assert list_after.json() == []

        # Deleting again returns 404
        del_again = client.delete(f"/wardrobe/{item_id}", headers=auth["headers"])
        assert del_again.status_code == 404


def test_wardrobe_upload_rejects_invalid_type(temp_db, temp_uploads, mock_clip):
    with TestClient(app) as client:
        auth = register_user(client, "bob@example.com")
        res = client.post(
            "/wardrobe/upload",
            headers=auth["headers"],
            files={"file": ("notes.txt", b"not an image", "text/plain")},
        )
    assert res.status_code == 400
