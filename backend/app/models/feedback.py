from pydantic import BaseModel, UUID4

class FeedbackRequest(BaseModel):
    user_id: str
    suggestion_id: UUID4
    liked: bool
