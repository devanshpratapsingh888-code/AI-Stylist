from pydantic import BaseModel
from typing import List, Optional

class CatalogItem(BaseModel):
    id: str
    name: str
    gender: str = "Unisex"
    category: str
    sub_category: Optional[str] = None
    color: str
    palette_family: Optional[str] = None
    season: str = "All-Season"
    usage: str = "Casual"
    image_url: str
    price: str = "$49"
    created_at: Optional[str] = None

class CatalogListResponse(BaseModel):
    items: List[CatalogItem]
    total: int
    page: int
    limit: int

class KaggleImportRequest(BaseModel):
    styles_csv_path: str
    images_dir: Optional[str] = None
    max_items: Optional[int] = 500
    replace_existing: bool = False

class CatalogClearRequest(BaseModel):
    confirm: bool = False
