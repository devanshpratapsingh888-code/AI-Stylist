from fastapi import APIRouter, Depends, HTTPException, status
from app.models.feedback import FeedbackRequest
from app.db.database import get_db
from app.services.auth_service import get_current_user
import uuid

router = APIRouter(tags=["Feedback"])

@router.post("/feedback", status_code=status.HTTP_201_CREATED)
def submit_feedback(req: FeedbackRequest, current_user: dict = Depends(get_current_user)):
    user_id = current_user["id"]

    try:
        with get_db() as db:
            suggestion = db.execute(
                "SELECT user_id FROM outfit_suggestions WHERE id = ?",
                (str(req.suggestion_id),),
            ).fetchone()
            if not suggestion:
                raise HTTPException(status_code=404, detail="Outfit suggestion not found.")
            if suggestion["user_id"] != user_id:
                raise HTTPException(status_code=403, detail="Access denied.")

            db.execute(
                """
                INSERT INTO feedback (id, user_id, suggestion_id, liked)
                VALUES (?, ?, ?, ?)
                """,
                (str(uuid.uuid4()), user_id, str(req.suggestion_id), req.liked)
            )
            db.commit()
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save feedback: {str(e)}")
        
    return {"status": "success", "message": "Feedback recorded successfully."}
