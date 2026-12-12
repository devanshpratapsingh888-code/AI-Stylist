from fastapi import APIRouter, HTTPException, status
from app.models.feedback import FeedbackRequest
from app.db.database import get_db
import uuid

router = APIRouter(tags=["Feedback"])

@router.post("/feedback", status_code=status.HTTP_201_CREATED)
def submit_feedback(req: FeedbackRequest):
    if not req.user_id.strip():
        raise HTTPException(status_code=400, detail="user_id cannot be empty")
        
    try:
        with get_db() as db:
            db.execute(
                """
                INSERT INTO feedback (id, user_id, suggestion_id, liked)
                VALUES (?, ?, ?, ?)
                """,
                (str(uuid.uuid4()), req.user_id, str(req.suggestion_id), req.liked)
            )
            db.commit()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save feedback: {str(e)}")
        
    return {"status": "success", "message": "Feedback recorded successfully."}
