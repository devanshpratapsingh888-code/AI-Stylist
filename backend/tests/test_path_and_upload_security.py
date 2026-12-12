import io
from pathlib import Path
from urllib.parse import quote

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app
from app.routers import catalog_router, wardrobe_router
from tests.conftest import register_user


def _make_image_bytes(fmt: str = "JPEG", size=(32, 32), color=(40, 90, 160)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color=color).save(buf, format=fmt)
    buf.seek(0)
    return buf.getvalue()


@pytest.mark.parametrize(
    "bad_user_id",
    [
        "../other",
        "..\\other",
        "../../etc",
        "user/sub",
        "user\\sub",
        "/abs/path",
        "C:\\Windows\\System32",
        "user with spaces",
        "a" * 65,
        "",
    ],
)
def test_validate_user_id_rejects_traversal_and_invalid_chars(bad_user_id):
    with pytest.raises(HTTPException) as exc:
        wardrobe_router._validate_user_id(bad_user_id)
    assert exc.value.status_code == 400


@pytest.mark.parametrize(
    "bad_user_id",
    ["../other", "..\\other", "user\\sub", "C:\\temp", "a" * 65],
)
def test_wardrobe_get_rejects_invalid_user_id(temp_db, mock_clip, bad_user_id):
    with TestClient(app) as client:
        auth = register_user(client, "sec@example.com")
        res = client.get(f"/wardrobe/{quote(bad_user_id, safe='')}", headers=auth["headers"])
    assert res.status_code in (400, 404)


def test_wardrobe_upload_rejects_fake_content_type_payloads(temp_db, temp_uploads, mock_clip):
    with TestClient(app) as client:
        auth = register_user(client, "sec2@example.com")

        # Claim image/jpeg but send plain text bytes
        res_text = client.post(
            "/wardrobe/upload",
            headers=auth["headers"],
            files={"file": ("fake.jpg", b"not actually an image", "image/jpeg")},
        )
        assert res_text.status_code == 400

        # Claim image/jpeg but send BMP bytes (unsupported format)
        res_bmp = client.post(
            "/wardrobe/upload",
            headers=auth["headers"],
            files={"file": ("fake.jpg", _make_image_bytes("BMP"), "image/jpeg")},
        )
        assert res_bmp.status_code == 400

        # Valid JPEG bytes but disallowed content type header
        res_bad_ct = client.post(
            "/wardrobe/upload",
            headers=auth["headers"],
            files={"file": ("shirt.jpg", _make_image_bytes("JPEG"), "text/plain")},
        )
        assert res_bad_ct.status_code == 400


def test_wardrobe_upload_derives_extension_from_pillow_format(temp_db, temp_uploads, mock_clip):
    png_bytes = _make_image_bytes("PNG")
    with TestClient(app) as client:
        auth = register_user(client, "sec3@example.com")
        user_id = auth["user"]["id"]
        res = client.post(
            "/wardrobe/upload",
            headers=auth["headers"],
            files={"file": ("../../evil.exe", png_bytes, "image/jpeg")},
        )
    assert res.status_code == 201, res.text
    data = res.json()
    assert data["image_url"].endswith(".png")
    saved_files = list((temp_uploads / user_id).iterdir())
    assert len(saved_files) == 1
    assert saved_files[0].suffix == ".png"


def test_wardrobe_upload_enforces_max_pixel_count(temp_db, temp_uploads, mock_clip, monkeypatch):
    monkeypatch.setattr(wardrobe_router, "MAX_IMAGE_PIXELS", 100)
    oversized_bytes = _make_image_bytes("JPEG", size=(20, 20))  # 400 pixels > 100
    with TestClient(app) as client:
        auth = register_user(client, "sec4@example.com")
        res = client.post(
            "/wardrobe/upload",
            headers=auth["headers"],
            files={"file": ("big.jpg", oversized_bytes, "image/jpeg")},
        )
    assert res.status_code == 400
    assert "pixel" in res.json()["detail"].lower()


@pytest.mark.parametrize(
    "bad_filename",
    [
        "../secret.jpg",
        "..\\secret.jpg",
        "..\\..\\secret.jpg",
        "sub/image.jpg",
        "sub\\image.jpg",
        "/etc/passwd",
        "C:\\Windows\\win.ini",
        "C:secret.jpg",
    ],
)
def test_catalog_image_rejects_traversal_and_absolute_paths(tmp_path: Path, monkeypatch, bad_filename):
    img_dir = tmp_path / "kaggle"
    img_dir.mkdir()
    monkeypatch.setattr(catalog_router, "get_dataset_images_dir", lambda: str(img_dir))

    with pytest.raises(HTTPException) as exc:
        catalog_router.get_catalog_image(bad_filename)
    assert exc.value.status_code == 400

    with TestClient(app) as client:
        res = client.get(f"/catalog/image/{quote(bad_filename, safe='')}")
    assert res.status_code in (400, 404)


def test_catalog_image_serves_file_inside_intended_dir(tmp_path: Path, mock_clip, monkeypatch):
    img_dir = tmp_path / "kaggle"
    img_dir.mkdir()
    target = img_dir / "12345.jpg"
    target.write_bytes(_make_image_bytes("JPEG"))
    monkeypatch.setattr(catalog_router, "get_dataset_images_dir", lambda: str(img_dir))

    with TestClient(app) as client:
        res = client.get("/catalog/image/12345")
    assert res.status_code == 200
