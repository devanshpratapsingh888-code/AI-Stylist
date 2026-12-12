from typing import Optional
from pydantic import BaseModel, UUID4

class FeedbackRequest(BaseModel):
    user_id: Optional[str] = None
    suggestion_id: UUID4
    liked: bool
