from fastapi import APIRouter, Depends, HTTPException
from app.models.recommend import RecommendRequest, RecommendationResponse
from app.db.database import get_db
from app.services.auth_service import get_current_user
from app.services.ml_pipeline import compute_compatibility
from app.services.personalization_service import get_personalized_weight_adjustment
import uuid
import json

router = APIRouter(tags=["Recommendations"])

@router.post("/recommend", response_model=RecommendationResponse)
def recommend_outfit(req: RecommendRequest, current_user: dict = Depends(get_current_user)):
    user_id = current_user["id"]

    try:
        with get_db() as db:
            cur = db.execute("SELECT * FROM wardrobe_items WHERE id = ?", (str(req.base_item_id),))
            row = cur.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Base item not found")
            if row["user_id"] != user_id:
                raise HTTPException(status_code=403, detail="Access denied.")
            base_item = dict(row)
            base_item["style_tags"] = json.loads(base_item["style_tags"]) if base_item["style_tags"] else []
            base_item["embedding"] = json.loads(base_item["embedding"]) if base_item["embedding"] else []

            cur = db.execute("SELECT * FROM wardrobe_items WHERE user_id = ? AND id != ?", (user_id, str(req.base_item_id)))
            candidate_rows = cur.fetchall()
            candidate_items = []
            for r in candidate_rows:
                c = dict(r)
                c["style_tags"] = json.loads(c["style_tags"]) if c["style_tags"] else []
                c["embedding"] = json.loads(c["embedding"]) if c["embedding"] else []
                candidate_items.append(c)
                
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
        
    candidates = [item for item in candidate_items if item["category"] != base_item["category"]]
    
    if req.occasion_tag:
        candidates = [item for item in candidates if req.occasion_tag in item.get("style_tags", [])]
        
    if not candidates:
        return RecommendationResponse(
            suggestion_id=uuid.uuid4(),
            base_item=base_item,
            recommended_items=[],
            message="Not enough varied wardrobe items to make a recommendation. Try uploading more items in different categories!"
        )
        
    personalization_weights = get_personalized_weight_adjustment(user_id)
        
    scored_items = []
    for candidate in candidates:
        try:
            base_score = compute_compatibility(
                embedding_a=base_item.get("embedding", []),
                embedding_b=candidate.get("embedding", []),
                color_a=base_item.get("color", ""),
                color_b=candidate.get("color", "")
            )
            
            pair_key = "-".join(sorted([base_item.get("color", ""), candidate.get("color", "")]))
            adjustment = personalization_weights.get(pair_key, 0.0)
            
            final_score = base_score + adjustment
            final_score = max(0.0, min(1.0, final_score))
            
            scored_items.append((final_score, candidate))
        except Exception:
            continue
            
    scored_items.sort(key=lambda x: x[0], reverse=True)
    
    top_5 = [item for score, item in scored_items[:5]]
    top_5_scores = [score for score, item in scored_items[:5]]
    
    suggestion_ids = []
    
    try:
        with get_db() as db:
            for item in top_5:
                s_id = uuid.uuid4()
                suggestion_ids.append(s_id)
                db.execute(
                    """
                    INSERT INTO outfit_suggestions (id, user_id, base_item_id, recommended_item_ids)
                    VALUES (?, ?, ?, ?)
                    """,
                    (str(s_id), user_id, str(req.base_item_id), json.dumps([str(item["id"])]))
                )
            db.commit()
    except Exception:
        pass
        
    return RecommendationResponse(
        suggestion_ids=suggestion_ids,
        base_item=base_item,
        recommended_items=top_5,
        match_scores=top_5_scores
    )
