import logging
from app.db.database import get_db
import json

logger = logging.getLogger(__name__)

def get_personalized_weight_adjustment(user_id: str) -> dict:
    """
    Builds a lightweight preference profile based on user feedback (likes/dislikes).
    """
    weights = {}
    
    try:
        with get_db() as db:
            cur = db.execute("SELECT * FROM feedback WHERE user_id = ?", (user_id,))
            feedbacks = [dict(r) for r in cur.fetchall()]
            
            if not feedbacks:
                return weights
                
            suggestion_ids = [str(f["suggestion_id"]) for f in feedbacks]
            
            if not suggestion_ids:
                return weights
                
            placeholders = ",".join("?" * len(suggestion_ids))
            cur = db.execute(f"SELECT * FROM outfit_suggestions WHERE id IN ({placeholders})", suggestion_ids)
            suggestions = {str(r["id"]): dict(r) for r in cur.fetchall()}
            
            item_ids = set()
            for s in suggestions.values():
                item_ids.add(str(s["base_item_id"]))
                rec_ids = json.loads(s["recommended_item_ids"]) if s["recommended_item_ids"] else []
                # Ensure we also store the parsed list back into the dict for later use
                s["recommended_item_ids"] = rec_ids
                for rec_id in rec_ids:
                    item_ids.add(str(rec_id))
                    
            if not item_ids:
                return weights
                
            item_placeholders = ",".join("?" * len(item_ids))
            cur = db.execute(f"SELECT id, color, category FROM wardrobe_items WHERE id IN ({item_placeholders})", list(item_ids))
            items_map = {str(r["id"]): dict(r) for r in cur.fetchall()}
            
            pair_counts = {}
            
            for fb in feedbacks:
                s_id = str(fb["suggestion_id"])
                liked = fb["liked"]
                
                if s_id not in suggestions:
                    continue
                    
                sugg = suggestions[s_id]
                base_item = items_map.get(str(sugg["base_item_id"]))
                
                if not base_item:
                    continue
                    
                base_color = base_item["color"]
                
                for rec_id in sugg.get("recommended_item_ids", []):
                    rec_item = items_map.get(str(rec_id))
                    if not rec_item:
                        continue
                        
                    rec_color = rec_item["color"]
                    
                    pair_key = tuple(sorted([base_color, rec_color]))
                    
                    if pair_key not in pair_counts:
                        pair_counts[pair_key] = 0
                        
                    pair_counts[pair_key] += 1 if liked else -1
                    
            for pair, net_score in pair_counts.items():
                adjustment = net_score * 0.02
                str_key = f"{pair[0]}-{pair[1]}"
                weights[str_key] = max(-0.15, min(0.15, adjustment))
                
    except Exception as e:
        logger.error(f"Error computing personalization for {user_id}: {e}")
        
    return weights
