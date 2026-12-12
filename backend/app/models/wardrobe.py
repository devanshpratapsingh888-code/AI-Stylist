from pydantic import BaseModel, UUID4
from typing import List, Optional
from datetime import datetime

class WardrobeItemResponse(BaseModel):
    id: UUID4
    user_id: str
    image_url: str
    category: str
    color: str
    style_tags: List[str]
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True
