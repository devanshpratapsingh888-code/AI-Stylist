from pydantic import BaseModel, UUID4
from typing import List, Optional
from .wardrobe import WardrobeItemResponse

class RecommendRequest(BaseModel):
    user_id: Optional[str] = None
    base_item_id: UUID4
    occasion_tag: Optional[str] = None

class RecommendationResponse(BaseModel):
    suggestion_id: Optional[UUID4] = None
    suggestion_ids: Optional[List[UUID4]] = None
    base_item: WardrobeItemResponse
    recommended_items: List[WardrobeItemResponse]
    match_scores: Optional[List[float]] = None
    message: Optional[str] = None
