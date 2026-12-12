from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
import os
from typing import Optional
from app.models.catalog import CatalogListResponse, KaggleImportRequest, CatalogClearRequest
from app.services.auth_service import require_admin
from app.services.catalog_service import (
    query_catalog, import_kaggle_dataset, seed_catalog_if_empty,
    get_total_catalog_count, get_dataset_images_dir, clear_catalog, restore_seed_catalog,
)
from app.utils.path_safety import resolve_safe_path, validate_single_filename

router = APIRouter(prefix="/catalog", tags=["Fashion Catalog"])

@router.get("/image/{filename}")
def get_catalog_image(filename: str):
    """
    Streams clothing images directly from the local dataset images directory.
    """
    filename = validate_single_filename(filename)
    if not filename.endswith(".jpg") and not filename.endswith(".png") and not filename.endswith(".webp"):
        filename = f"{filename}.jpg"

    # 1. Search in configured dataset directory
    img_dir = get_dataset_images_dir()
    if img_dir:
        cand_path = resolve_safe_path(img_dir, filename)
        if cand_path.is_file():
            return FileResponse(
                str(cand_path),
                media_type="image/jpeg",
                headers={"Cache-Control": "public, max-age=86400"}
            )

    # 2. Search in local uploads directory
    kaggle_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
        "uploads",
        "kaggle-images",
    )
    backend_uploads = resolve_safe_path(kaggle_dir, filename)
    if backend_uploads.is_file():
        return FileResponse(
            str(backend_uploads),
            media_type="image/jpeg",
            headers={"Cache-Control": "public, max-age=86400"}
        )

    raise HTTPException(status_code=404, detail=f"Image {filename} not found.")

@router.get("/items", response_model=CatalogListResponse)
def get_catalog_items(
    category: Optional[str] = Query("all", description="top, bottom, shoes, outerwear, dress, accessory, or all"),
    gender: Optional[str] = Query("all", description="Men, Women, or all"),
    usage: Optional[str] = Query("all", description="Casual, Formal, Party, Streetwear, or all"),
    color: Optional[str] = Query("all", description="Color filter or all"),
    page: int = Query(1, ge=1),
    limit: int = Query(24, ge=1, le=100)
):
    """
    Retrieves fashion items from the dataset catalog with filtering and pagination.
    """
    seed_catalog_if_empty()
    res = query_catalog(
        category=category,
        gender=gender,
        usage=usage,
        color=color,
        page=page,
        limit=limit
    )
    return CatalogListResponse(**res)

@router.post("/import-kaggle")
def import_kaggle(req: KaggleImportRequest, _: dict = Depends(require_admin)):
    """
    Imports items from a local Kaggle Fashion Product Images dataset styles.csv.
    """
    try:
        result = import_kaggle_dataset(
            styles_csv_path=req.styles_csv_path,
            images_dir=req.images_dir,
            max_items=req.max_items or 500,
            replace_existing=req.replace_existing,
        )
        prefix = ""
        if result.get("removed_existing"):
            prefix = f"Removed {result['removed_existing']} existing items. "
        return {
            "status": "success",
            "message": f"{prefix}Successfully imported {result['imported']} items from Kaggle dataset.",
            "data": result
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Kaggle import failed: {str(e)}"
        )

@router.post("/seed")
def seed_catalog(force: bool = False, _: dict = Depends(require_admin)):
    """
    Ensures the curated demo catalog is populated. Use force=true to replace the catalog with seed items.
    """
    if force:
        count = restore_seed_catalog()
        return {"status": "success", "message": f"Restored demo catalog with {count} items.", "total_items": count}
    count = seed_catalog_if_empty()
    return {"status": "success", "total_items": count}


@router.post("/clear")
def clear_catalog_items(body: CatalogClearRequest, _: dict = Depends(require_admin)):
    """
    Deletes all catalog items. Auto-seed is disabled until demo catalog is restored or Kaggle import runs.
    """
    if not body.confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Set confirm to true to clear the entire catalog.",
        )
    removed = clear_catalog()
    return {
        "status": "success",
        "message": f"Removed {removed} catalog items.",
        "removed": removed,
        "total_items": get_total_catalog_count(),
    }
