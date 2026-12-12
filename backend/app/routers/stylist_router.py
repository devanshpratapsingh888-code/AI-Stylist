from fastapi import APIRouter, UploadFile, File, Form, HTTPException, status, Request
from pydantic import BaseModel
from typing import Optional, List
from PIL import Image
import io
import uuid
import os
import asyncio

from app.models.stylist import (
    StylistRecommendationResponse,
    PersonAnalysisResult,
    CoordinatedOutfit,
)
from app.models.catalog import CatalogItem
from app.services.person_analysis_service import analyze_person
from app.services.stylist_engine import (
    generate_single_outfit,
    find_slot_replacement,
)

router = APIRouter(prefix="/stylist", tags=["AI Stylist"])

ALLOWED_TYPES = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}
MAX_SIZE = 10 * 1024 * 1024  # 10 MB

UPLOADS_PERSON_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "uploads",
    "person-photos",
)
os.makedirs(UPLOADS_PERSON_DIR, exist_ok=True)


@router.post("/recommend", response_model=StylistRecommendationResponse)
async def analyze_and_recommend(
    request: Request,
    file: UploadFile = File(...),
    gender: Optional[str] = Form(None),
    occasion: Optional[str] = Form("Casual"),
):
    """
    Analyzes the uploaded person photo and returns ONE best outfit from the user's dataset.
    """
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image format. Upload a JPG, PNG, or WebP photo.",
        )

    content = await file.read()
    if len(content) > MAX_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image is over 10 MB. Choose a smaller photo.",
        )

    try:
        image = Image.open(io.BytesIO(content))
        if image.mode != "RGB":
            image = image.convert("RGB")
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not read this image file. Try a different JPG or PNG photo.",
        )

    ext = ALLOWED_TYPES[file.content_type]
    unique_name = f"{uuid.uuid4()}.{ext}"
    saved_path = os.path.join(UPLOADS_PERSON_DIR, unique_name)
    with open(saved_path, "wb") as f:
        f.write(content)

    base_url = str(request.base_url).rstrip("/")
    image_url = f"{base_url}/uploads/person-photos/{unique_name}"

    try:
        analysis: PersonAnalysisResult = await asyncio.to_thread(
            analyze_person, image, gender
        )
    except ValueError as ve:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(ve),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Could not analyze photo: {str(e)}",
        )

    try:
        outfit, exhausted = await asyncio.to_thread(
            generate_single_outfit,
            analysis,
            occasion or "Casual",
            gender,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Could not build outfit: {str(e)}",
        )

    return StylistRecommendationResponse(
        person_analysis=analysis,
        outfits=[outfit] if outfit else [],
        uploaded_image_url=image_url,
        exhausted=exhausted,
    )


class ReRecommendRequest(BaseModel):
    person_analysis: PersonAnalysisResult
    occasion: str = "Casual"
    gender: Optional[str] = None
    exclude_signatures: List[str] = []


@router.post("/re-recommend", response_model=StylistRecommendationResponse)
async def re_recommend_outfit(req: ReRecommendRequest):
    """
    Re-curates one outfit without re-uploading the photo (used when changing
    occasion/category or clicking 'Show another').
    """
    outfit, exhausted = await asyncio.to_thread(
        generate_single_outfit,
        req.person_analysis,
        req.occasion or "Casual",
        req.gender,
        req.exclude_signatures,
    )
    return StylistRecommendationResponse(
        person_analysis=req.person_analysis,
        outfits=[outfit] if outfit else [],
        uploaded_image_url="",
        exhausted=exhausted,
        message="No more distinct outfit combinations match these filters." if exhausted else None,
    )


class ReplaceItemRequest(BaseModel):
    person_analysis: PersonAnalysisResult
    occasion: str = "Casual"
    gender: Optional[str] = None
    slot: str
    exclude_item_ids: List[str] = []


class ReplaceItemResponse(BaseModel):
    item: Optional[CatalogItem] = None
    message: Optional[str] = None


@router.post("/replace-item", response_model=ReplaceItemResponse)
async def replace_outfit_item(req: ReplaceItemRequest):
    """
    Returns the next best dataset item for a single slot ('Replace this item').
    """
    item = await asyncio.to_thread(
        find_slot_replacement,
        req.person_analysis,
        req.occasion or "Casual",
        req.gender,
        req.slot,
        req.exclude_item_ids,
    )
    if not item:
        return ReplaceItemResponse(
            item=None,
            message=f"No other {req.slot} options match your palette and occasion.",
        )
    return ReplaceItemResponse(item=item)
