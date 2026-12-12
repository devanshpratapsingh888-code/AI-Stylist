from pydantic import BaseModel
from typing import List, Optional
from app.models.catalog import CatalogItem


class ColorChip(BaseModel):
    name: str
    hex: str


class PersonAnalysisResult(BaseModel):
    skin_hex: str
    skin_rgb: List[int]
    undertone: str
    season_type: str
    season_description: str
    flattering_colors: List[ColorChip]
    avoid_colors: List[ColorChip]
    detected_gender: str
    confidence: float
    silhouette_notes: str


class CoordinatedOutfit(BaseModel):
    id: str
    name: str
    vibe: str
    occasion: str
    match_score: int
    stylist_notes: str
    color_harmony_reason: str = ""
    top: Optional[CatalogItem] = None
    bottom: Optional[CatalogItem] = None
    shoes: Optional[CatalogItem] = None
    outerwear: Optional[CatalogItem] = None
    dress: Optional[CatalogItem] = None
    accessory: Optional[CatalogItem] = None
    palette_tags: List[str] = []
    missing_slots: List[str] = []


class StylistRecommendationResponse(BaseModel):
    person_analysis: PersonAnalysisResult
    outfits: List[CoordinatedOutfit]
    uploaded_image_url: str
    exhausted: bool = False
    message: Optional[str] = None
