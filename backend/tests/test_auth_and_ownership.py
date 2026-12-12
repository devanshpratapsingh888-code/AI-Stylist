import io
from datetime import timedelta

from fastapi.testclient import TestClient
from PIL import Image

from app.db import database
from app.main import app
from app.services.auth_service import create_access_token
from tests.conftest import register_user


def _make_jpeg_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (32, 32), color=(40, 80, 140)).save(buf, format="JPEG")
    buf.seek(0)
    return buf.getvalue()


def test_unauthenticated_requests_rejected(temp_db, mock_clip):
    with TestClient(app) as client:
        assert client.get("/auth/me").status_code == 401
        assert client.get("/wardrobe").status_code == 401
        assert client.post("/wardrobe/upload", files={"file": ("a.jpg", _make_jpeg_bytes(), "image/jpeg")}).status_code == 401
        assert client.post("/catalog/clear", json={"confirm": True}).status_code == 401
        assert client.post("/catalog/seed").status_code == 401
        assert client.post("/catalog/import-kaggle", json={"styles_csv_path": "x", "images_dir": "y"}).status_code == 401


def test_expired_token_returns_401(temp_db, mock_clip):
    with TestClient(app) as client:
        auth = register_user(client, "expired@example.com")
        expired_token = create_access_token(
            user_id=auth["user"]["id"],
            email=auth["user"]["email"],
            role="user",
            expires_delta=timedelta(seconds=-5),
        )
        res = client.get("/auth/me", headers={"Authorization": f"Bearer {expired_token}"})
        assert res.status_code == 401
        assert "expired" in res.json()["detail"].lower()


def test_user_a_cannot_read_or_change_user_b_data(temp_db, temp_uploads, mock_clip):
    with TestClient(app) as client:
        user_a = register_user(client, "usera@example.com")
        user_b = register_user(client, "userb@example.com")

        # User B uploads two items (different categories so /recommend can produce a suggestion)
        up_b1 = client.post(
            "/wardrobe/upload",
            headers=user_b["headers"],
            files={"file": ("top.jpg", _make_jpeg_bytes(), "image/jpeg")},
        )
        assert up_b1.status_code == 201
        item_b_id = up_b1.json()["id"]

        # Upload a second item for User B as 'bottom'
        up_b2 = client.post(
            "/wardrobe/upload",
            headers=user_b["headers"],
            files={"file": ("pants.jpg", _make_jpeg_bytes(), "image/jpeg")},
        )
        assert up_b2.status_code == 201
        item_b2_id = up_b2.json()["id"]
        patch_b2 = client.patch(
            f"/wardrobe/{item_b2_id}",
            headers=user_b["headers"],
            json={"category": "bottom"},
        )
        assert patch_b2.status_code == 200

        # User B gets a recommendation (creates an outfit_suggestion row owned by User B)
        rec_b = client.post(
            "/recommend",
            headers=user_b["headers"],
            json={"base_item_id": item_b_id},
        )
        assert rec_b.status_code == 200
        suggestion_b_id = rec_b.json()["suggestion_ids"][0]

        # User A cannot list User B's wardrobe via URL or see User B's items via GET /wardrobe
        assert client.get(f"/wardrobe/{user_b['user']['id']}", headers=user_a["headers"]).status_code == 403
        assert client.get("/wardrobe", headers=user_a["headers"]).json() == []

        # User A cannot update or delete User B's wardrobe item
        assert client.patch(
            f"/wardrobe/{item_b_id}",
            headers=user_a["headers"],
            json={"color": "red"},
        ).status_code == 403
        assert client.delete(f"/wardrobe/{item_b_id}", headers=user_a["headers"]).status_code == 403

        # User A cannot request recommendations using User B's item (even if spoofing user_id in body)
        assert client.post(
            "/recommend",
            headers=user_a["headers"],
            json={"user_id": user_b["user"]["id"], "base_item_id": item_b_id},
        ).status_code == 403

        # User A cannot submit feedback on User B's suggestion (even if spoofing user_id in body)
        assert client.post(
            "/feedback",
            headers=user_a["headers"],
            json={"user_id": user_b["user"]["id"], "suggestion_id": suggestion_b_id, "liked": True},
        ).status_code == 403


def test_normal_user_cannot_call_catalog_admin_routes(temp_db, mock_clip):
    with TestClient(app) as client:
        normal = register_user(client, "normal@example.com")
        admin = register_user(client, "admin@example.com")

        # Promote admin in DB and log in again to get admin token
        with database.get_db() as db:
            db.execute("UPDATE users SET role = 'admin' WHERE id = ?", (admin["user"]["id"],))
            db.commit()
        admin_login = client.post("/auth/login", json={"email": "admin@example.com", "password": "secret123"})
        assert admin_login.status_code == 200
        admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

        # Normal user is forbidden from clear, seed, and import-kaggle
        assert client.post("/catalog/clear", headers=normal["headers"], json={"confirm": True}).status_code == 403
        assert client.post("/catalog/seed", headers=normal["headers"]).status_code == 403
        assert client.post(
            "/catalog/import-kaggle",
            headers=normal["headers"],
            json={"styles_csv_path": "missing.csv", "images_dir": "missing"},
        ).status_code == 403

        # Admin can seed and clear
        seed_res = client.post("/catalog/seed?force=true", headers=admin_headers)
        assert seed_res.status_code == 200
        clear_res = client.post("/catalog/clear", headers=admin_headers, json={"confirm": True})
        assert clear_res.status_code == 200
