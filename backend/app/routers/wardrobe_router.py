from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status, Request
from typing import Optional
from pydantic import UUID4
import uuid
from PIL import Image
import io
import asyncio
import os
import json
import re

from app.services.auth_service import get_current_user
from app.services.ml_pipeline import generate_embedding, tag_image, extract_dominant_color, MLProcessingError
from app.db.database import get_db
from app.models.wardrobe import WardrobeItemResponse
from app.utils.path_safety import resolve_safe_path, validate_single_filename
from pydantic import BaseModel

router = APIRouter(prefix="/wardrobe", tags=["Wardrobe"])

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB limit
MAX_IMAGE_PIXELS = 25_000_000
Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS
ALLOWED_CONTENT_TYPES = ["image/jpeg", "image/png", "image/webp"]
FORMAT_TO_EXT = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}
USER_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
UPLOADS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads", "wardrobe-images")
os.makedirs(UPLOADS_DIR, exist_ok=True)


def _validate_user_id(user_id: str) -> str:
    if not USER_ID_PATTERN.fullmatch(user_id or ""):
        raise HTTPException(
            status_code=400,
            detail="Invalid user_id. Must be 1-64 characters matching [A-Za-z0-9_-].",
        )
    return user_id


@router.post("/upload", response_model=WardrobeItemResponse, status_code=status.HTTP_201_CREATED)
async def upload_wardrobe_item(
    request: Request,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
):
    user_id = _validate_user_id(current_user["id"])

    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=400, detail="Invalid file type. Only JPEG, PNG, and WebP are allowed.")

    # Validate file size
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File too large. Max size is 5MB.")

    # Read Image via PIL and derive extension from detected format
    try:
        image = Image.open(io.BytesIO(content))
        if image.width * image.height > MAX_IMAGE_PIXELS:
            raise HTTPException(status_code=400, detail="Image exceeds maximum allowed pixel count.")
        detected_format = (image.format or "").upper()
        file_ext = FORMAT_TO_EXT.get(detected_format)
        if not file_ext:
            raise HTTPException(status_code=400, detail="Unsupported image format. Only JPEG, PNG, and WebP are allowed.")
        image.load()
        if image.mode != "RGB":
            image = image.convert("RGB")
    except HTTPException:
        raise
    except Image.DecompressionBombError:
        raise HTTPException(status_code=400, detail="Image exceeds maximum allowed pixel count.")
    except Exception:
        raise HTTPException(status_code=400, detail="Uploaded file is not a valid image.")

    # Execute ML Pipeline asynchronously to prevent blocking the event loop
    try:
        embedding = await asyncio.to_thread(generate_embedding, image)
        tags = await asyncio.to_thread(tag_image, image)
        dominant_color = await asyncio.to_thread(extract_dominant_color, image)
    except MLProcessingError as e:
        raise HTTPException(status_code=500, detail=f"ML processing failed: {str(e)}")

    # 1. Upload to Local Storage using Pillow-detected extension and resolved safe paths
    unique_id = str(uuid.uuid4())
    unique_filename = f"{unique_id}.{file_ext}"

    user_dir = resolve_safe_path(UPLOADS_DIR, user_id)
    user_dir.mkdir(parents=True, exist_ok=True)
    file_path = str(resolve_safe_path(user_dir, unique_filename))
    
    try:
        with open(file_path, "wb") as f:
            f.write(content)
        # Construct public URL based on current request host
        base_url = str(request.base_url).rstrip("/")
        public_url = f"{base_url}/uploads/wardrobe-images/{user_id}/{unique_filename}"
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        with open("error.log", "w") as f_err:
            f_err.write(tb)
        raise HTTPException(status_code=500, detail=f"Storage upload failed: {str(e)}")
        
    # 2. Save to Database
    item_id = str(uuid.uuid4())
    try:
        with get_db() as db:
            db.execute(
                """
                INSERT INTO wardrobe_items (id, user_id, image_url, category, color, style_tags, embedding)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item_id, user_id, public_url, tags["category"], dominant_color,
                    json.dumps(tags["style_tags"]), json.dumps(embedding)
                )
            )
            db.commit()
            
            # Fetch the inserted item
            cur = db.execute("SELECT * FROM wardrobe_items WHERE id = ?", (item_id,))
            row = cur.fetchone()
            
            if not row:
                raise Exception("Failed to retrieve inserted row")
                
            created_item = dict(row)
            created_item["style_tags"] = json.loads(created_item["style_tags"])
            created_item["embedding"] = json.loads(created_item["embedding"])
            return created_item
    except Exception as e:
        if 'file_path' in locals() and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass
        raise HTTPException(status_code=500, detail=f"Database insert failed: {str(e)}")

def _fetch_user_wardrobe(user_id: str, category: Optional[str] = None, limit: int = 50, offset: int = 0) -> list[dict]:
    user_id = _validate_user_id(user_id)
    try:
        with get_db() as db:
            if category:
                cur = db.execute(
                    "SELECT * FROM wardrobe_items WHERE user_id = ? AND category = ? LIMIT ? OFFSET ?",
                    (user_id, category, limit, offset),
                )
            else:
                cur = db.execute(
                    "SELECT * FROM wardrobe_items WHERE user_id = ? LIMIT ? OFFSET ?",
                    (user_id, limit, offset),
                )

            rows = cur.fetchall()
            items = []
            for r in rows:
                item = dict(r)
                item["style_tags"] = json.loads(item["style_tags"]) if item["style_tags"] else []
                item["embedding"] = json.loads(item["embedding"]) if item["embedding"] else []
                items.append(item)
            return items
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch wardrobe: {str(e)}")


@router.get("", response_model=list[WardrobeItemResponse])
def get_my_wardrobe(
    category: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    current_user: dict = Depends(get_current_user),
):
    return _fetch_user_wardrobe(current_user["id"], category=category, limit=limit, offset=offset)


@router.get("/{user_id}", response_model=list[WardrobeItemResponse])
def get_wardrobe(
    user_id: str,
    category: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    current_user: dict = Depends(get_current_user),
):
    user_id = _validate_user_id(user_id)
    if user_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied.")
    return _fetch_user_wardrobe(current_user["id"], category=category, limit=limit, offset=offset)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_wardrobe_item(item_id: UUID4, current_user: dict = Depends(get_current_user)):
    try:
        with get_db() as db:
            cur = db.execute(
                "SELECT user_id, image_url FROM wardrobe_items WHERE id = ?",
                (str(item_id),),
            )
            row = cur.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Item not found")
            if row["user_id"] != current_user["id"]:
                raise HTTPException(status_code=403, detail="Access denied.")

            image_url = row["image_url"]
            # Extract local path from URL
            parts = image_url.split("/")
            # parts will be ... /uploads/wardrobe-images/{user_id}/{filename}
            filename = validate_single_filename(parts[-1])
            user_id = _validate_user_id(parts[-2])
            file_path = resolve_safe_path(UPLOADS_DIR, user_id, filename)

            db.execute(
                "DELETE FROM wardrobe_items WHERE id = ? AND user_id = ?",
                (str(item_id), current_user["id"]),
            )
            db.commit()

            if file_path.is_file():
                file_path.unlink()
    except HTTPException:
        raise
    except Exception as e:
        if "foreign key constraint" in str(e).lower():
            raise HTTPException(status_code=400, detail="Cannot delete item because it is used in existing outfit suggestions or feedback. Please clear those first.")
        raise HTTPException(status_code=500, detail=f"Failed to delete item: {str(e)}")
    
    return None

class WardrobeItemUpdate(BaseModel):
    category: Optional[str] = None
    color: Optional[str] = None
    style_tags: Optional[list[str]] = None

@router.patch("/{item_id}", response_model=WardrobeItemResponse)
def update_wardrobe_item(
    item_id: UUID4,
    update_data: WardrobeItemUpdate,
    current_user: dict = Depends(get_current_user),
):
    update_dict = {k: v for k, v in update_data.model_dump().items() if v is not None}
    if not update_dict:
        raise HTTPException(status_code=400, detail="No fields to update")
        
    set_clause = ", ".join([f"{k} = ?" for k in update_dict.keys()])
    values = []
    for k, v in update_dict.items():
        if k == "style_tags":
            values.append(json.dumps(v))
        else:
            values.append(v)
    values.append(str(item_id))
    values.append(current_user["id"])
    
    try:
        with get_db() as db:
            owner_row = db.execute(
                "SELECT user_id FROM wardrobe_items WHERE id = ?",
                (str(item_id),),
            ).fetchone()
            if not owner_row:
                raise HTTPException(status_code=404, detail="Item not found")
            if owner_row["user_id"] != current_user["id"]:
                raise HTTPException(status_code=403, detail="Access denied.")

            db.execute(f"UPDATE wardrobe_items SET {set_clause} WHERE id = ? AND user_id = ?", values)
            db.commit()
                
            cur = db.execute("SELECT * FROM wardrobe_items WHERE id = ?", (str(item_id),))
            row = cur.fetchone()
            item = dict(row)
            item["style_tags"] = json.loads(item["style_tags"]) if item["style_tags"] else []
            item["embedding"] = json.loads(item["embedding"]) if item["embedding"] else []
            return item
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update item: {str(e)}")
