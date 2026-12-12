import uuid
import logging
from typing import List, Dict, Optional, Set, Tuple
from app.db.database import get_db
from app.models.catalog import CatalogItem
from app.models.stylist import PersonAnalysisResult, CoordinatedOutfit
from app.services.sub_categories import normalise_sub_category

logger = logging.getLogger(__name__)

# Palette rules per personal colour season (strictly disjoint from AVOID_COLOR_KEYWORDS)
COLOR_HARMONY_RULES = {
    "Warm Autumn": {
        "statement_colors": {
            "terracotta", "olive", "mustard", "camel", "rust", "khaki",
            "brown", "maroon", "tan", "copper", "bronze", "orange", "red",
        },
        "neutral_anchors": {"beige", "cream", "off white", "white", "navy blue", "blue", "teal"},
    },
    "Warm Spring": {
        "statement_colors": {
            "coral", "peach", "yellow", "turquoise blue", "sea green",
            "gold", "orange", "red", "pink", "green", "lime green",
        },
        "neutral_anchors": {"cream", "off white", "white", "beige", "khaki", "tan", "navy blue", "blue"},
    },
    "Cool Summer": {
        "statement_colors": {
            "lavender", "mauve", "pink", "purple", "blue", "sea green", "green", "teal",
        },
        "neutral_anchors": {"grey", "silver", "steel", "charcoal", "white", "off white", "navy blue", "black"},
    },
    "Cool Winter": {
        "statement_colors": {
            "blue", "navy blue", "red", "magenta", "purple", "green", "teal", "burgundy", "pink",
        },
        "neutral_anchors": {"black", "white", "grey", "silver", "charcoal", "steel"},
    },
}

# Explicit colour keywords to NEVER recommend for each season
AVOID_COLOR_KEYWORDS = {
    "Warm Autumn": {"silver", "steel", "magenta", "grey", "gray", "charcoal"},
    "Warm Spring": {"black", "charcoal", "grey", "gray", "slate"},
    "Cool Summer": {"mustard", "yellow", "orange", "rust", "gold", "amber"},
    "Cool Winter": {"brown", "camel", "beige", "khaki", "olive", "tan", "rust", "orange", "bronze", "peach", "cream"},
}

OCCASIONS_WITH_OUTERWEAR = {"Office / Formal", "Formal", "Date Night", "Party", "Streetwear"}


def _item_has_avoided_color(item: CatalogItem, season_type: str) -> bool:
    avoid_words = AVOID_COLOR_KEYWORDS.get(season_type, set())
    color = (item.color or "").lower().strip()
    name = (item.name or "").lower()
    if any(word in color for word in avoid_words):
        return True
    if any(f" {word} " in f" {name} " for word in avoid_words):
        return True
    return False


def _matches_occasion(item: CatalogItem, occasion: str) -> bool:
    occ = (occasion or "Casual").lower()
    usage = (item.usage or "").lower()
    cat = (item.category or "").lower()
    subcat = normalise_sub_category(item.sub_category, cat)
    name = (item.name or "").lower()

    # Never mix kids items or ethnic wear into standard Western occasion slots
    if any(k in name for k in ["kids", "boy ", "girl "]):
        return False
    if usage == "ethnic" or subcat in {"kurtas", "kurtis", "patiala", "salwar", "churidar"}:
        return False

    sporty_keywords = ["nike", "adidas", "puma", "reebok", "wind", "sport", "track", "gym", "running", "down vest", "fleece"]

    if "formal" in occ or "office" in occ:
        if any(neg in subcat or neg in name for neg in ["tshirt", "t-shirt", "shorts", "track", "sports", "flip flop", "sandal", "printed", "check"] + sporty_keywords):
            return False
        if cat == "top":
            return subcat in {"shirts", "tops"} and usage in {"formal", "smart casual", "casual"}
        if cat == "bottom":
            return subcat in {"trousers", "skirts"} and "jeans" not in subcat and "denim" not in name
        if cat == "shoes":
            return subcat in {"formal shoes", "heels", "flats"}
        if cat == "outerwear":
            return subcat in {"blazers", "coats", "jackets", "waistcoat", "nehru jackets"} and usage != "sports"
        if cat == "dress":
            return usage in {"formal", "smart casual", "party"}
        return False

    if "smart" in occ:
        if any(neg in subcat or neg in name for neg in ["track", "shorts", "sports", "flip flop"] + sporty_keywords):
            return False
        if cat == "top":
            return subcat in {"shirts", "tops", "tunics"} or (subcat == "tshirts" and "polo" in name)
        if cat == "bottom":
            return subcat in {"trousers", "jeans", "skirts"}
        if cat == "shoes":
            return subcat in {"casual shoes", "formal shoes", "flats", "heels", "boots"}
        if cat == "outerwear":
            return subcat in {"blazers", "jackets", "coats", "cardigan", "sweaters"}
        if cat == "dress":
            return True
        return False

    if "party" in occ or "date" in occ:
        if any(neg in subcat or neg in name for neg in ["track", "shorts", "sports", "flip flop"] + sporty_keywords):
            return False
        if cat == "top":
            return subcat in {"shirts", "tops", "tunics"}
        if cat == "bottom":
            return subcat in {"trousers", "jeans", "skirts"}
        if cat == "shoes":
            return subcat in {"formal shoes", "heels", "flats", "casual shoes", "boots"}
        if cat == "outerwear":
            return subcat in {"blazers", "jackets", "coats"}
        if cat == "dress":
            return True
        return False

    if "street" in occ:
        if cat == "top":
            return subcat in {"tshirts", "shirts", "tops"} and usage != "formal"
        if cat == "bottom":
            return subcat in {"jeans", "track pants"}
        if cat == "shoes":
            return subcat in {"casual shoes", "sports shoes", "boots"}
        if cat == "outerwear":
            return subcat in {"jackets", "sweatshirts", "sweaters"}
        return False

    # Casual (default)
    if usage == "formal" and subcat in {"formal shoes", "blazers", "waistcoat"}:
        return False
    if cat == "top":
        return subcat in {"tshirts", "shirts", "tops", "tunics"}
    if cat == "bottom":
        return subcat in {"jeans", "trousers", "skirts"}
    if cat == "shoes":
        return subcat in {"casual shoes", "flats", "sandals", "boots"}
    if cat == "dress":
        return usage in {"casual", "smart casual"}
    return False


def _palette_score(item: CatalogItem, season_type: str) -> int:
    rules = COLOR_HARMONY_RULES.get(season_type, COLOR_HARMONY_RULES["Warm Autumn"])
    c = (item.color or "").lower().strip()
    if c in rules["statement_colors"]:
        return 3
    if c in rules["neutral_anchors"]:
        return 2
    # Partial word match (e.g. "light blue" -> "blue")
    for s in rules["statement_colors"]:
        if s in c:
            return 2
    for n in rules["neutral_anchors"]:
        if n in c:
            return 1
    return 0


def _fetch_gender_pool(gender: str) -> Dict[str, List[CatalogItem]]:
    """
    Strictly fetches items for Men or Women from the real dataset in catalog_items.
    Never mixes Women's items into Men's outfits or vice-versa.
    """
    target_gender = "Men" if gender.capitalize() == "Men" else "Women"
    with get_db() as db:
        cur = db.execute(
            "SELECT * FROM catalog_items WHERE gender = ?",
            (target_gender,),
        )
        rows = cur.fetchall()

    pool: Dict[str, List[CatalogItem]] = {
        "top": [],
        "bottom": [],
        "dress": [],
        "shoes": [],
        "outerwear": [],
    }
    for r in rows:
        item = CatalogItem(**dict(r))
        cat = (item.category or "").lower()
        if cat in pool:
            pool[cat].append(item)
    return pool


def _filter_slot_candidates(
    items: List[CatalogItem],
    occasion: str,
    season_type: str,
    exclude_ids: Set[str],
) -> List[CatalogItem]:
    """
    Filters in exact order:
    1. Already filtered by gender & item type/slot
    2. Occasion
    3. Never include avoided colours
    4. Colour fit with user's palette (score > 0)
    """
    out: List[Tuple[int, CatalogItem]] = []
    for item in items:
        if item.id in exclude_ids:
            continue
        if not _matches_occasion(item, occasion):
            continue
        if _item_has_avoided_color(item, season_type):
            continue
        p_score = _palette_score(item, season_type)
        if p_score <= 0:
            continue
        out.append((p_score, item))

    # Deterministic, diverse ordering: highest palette score first, then spread across colours/names
    out.sort(key=lambda pair: (-pair[0], pair[1].color, pair[1].id))
    return [pair[1] for pair in out]


def _pair_harmony_score(
    pieces: List[CatalogItem],
    season_type: str,
) -> int:
    rules = COLOR_HARMONY_RULES.get(season_type, COLOR_HARMONY_RULES["Warm Autumn"])
    colors = [(p.color or "").lower().strip() for p in pieces]
    has_statement = any(c in rules["statement_colors"] for c in colors)
    has_neutral = any(c in rules["neutral_anchors"] for c in colors)

    score = sum(_palette_score(p, season_type) for p in pieces)
    if has_statement and has_neutral:
        score += 4
    # Penalize matching exact non-neutral colour on top & bottom
    if len(pieces) >= 2 and colors[0] == colors[1] and colors[0] not in rules["neutral_anchors"]:
        score -= 3
    return score


def _short_reason(
    season_type: str,
    occasion: str,
    pieces: List[CatalogItem],
) -> str:
    """Generates one concise sentence under 20 words explaining why the outfit works."""
    colors = [p.color.lower() for p in pieces if p.color]
    unique_colors = list(dict.fromkeys(colors))
    color_phrase = " and ".join(unique_colors[:2]) if unique_colors else "these tones"
    occ_lower = occasion.lower()
    if "formal" in occ_lower or "office" in occ_lower:
        return f"Tailored {color_phrase} pieces suit your {season_type.lower()} palette for a sharp office look."
    if "party" in occ_lower or "date" in occ_lower:
        return f"Balanced {color_phrase} tones complement your {season_type.lower()} colouring for evening wear."
    if "street" in occ_lower:
        return f"Relaxed {color_phrase} layers align with your {season_type.lower()} palette and street style."
    return f"Easy {color_phrase} tones brighten your {season_type.lower()} colouring with clean contrast."


def _outfit_signature(pieces: List[Optional[CatalogItem]]) -> str:
    ids = sorted(p.id for p in pieces if p is not None)
    return "|".join(ids)


def generate_single_outfit(
    analysis: PersonAnalysisResult,
    target_occasion: str = "Casual",
    gender_override: Optional[str] = None,
    exclude_signatures: Optional[List[str]] = None,
    exclude_item_ids: Optional[List[str]] = None,
) -> Tuple[Optional[CoordinatedOutfit], bool]:
    """
    Builds ONE best outfit from the real dataset following strict filtering and ranking.
    Returns (outfit_or_none, exhausted_flag).
    """
    gender = (
        gender_override.capitalize()
        if gender_override and gender_override.capitalize() in ["Men", "Women"]
        else analysis.detected_gender
    )
    if gender not in ("Men", "Women"):
        gender = "Women"

    season_type = analysis.season_type
    exclude_sigs = set(exclude_signatures or [])
    exclude_ids = set(exclude_item_ids or [])

    pool = _fetch_gender_pool(gender)

    tops = _filter_slot_candidates(pool["top"], target_occasion, season_type, exclude_ids)
    bottoms = _filter_slot_candidates(pool["bottom"], target_occasion, season_type, exclude_ids)
    shoes_list = _filter_slot_candidates(pool["shoes"], target_occasion, season_type, exclude_ids)
    dresses = (
        _filter_slot_candidates(pool["dress"], target_occasion, season_type, exclude_ids)
        if gender == "Women"
        else []
    )
    need_outerwear = target_occasion in OCCASIONS_WITH_OUTERWEAR
    outerwear_list = (
        _filter_slot_candidates(pool["outerwear"], target_occasion, season_type, exclude_ids)
        if need_outerwear
        else []
    )

    # Cap candidate pools for fast pairwise ranking while keeping colour diversity
    def _diversify(cands: List[CatalogItem], limit: int = 24) -> List[CatalogItem]:
        picked: List[CatalogItem] = []
        seen_colors: Dict[str, int] = {}
        for c in cands:
            cnt = seen_colors.get(c.color, 0)
            if cnt < 3:
                picked.append(c)
                seen_colors[c.color] = cnt + 1
            if len(picked) >= limit:
                break
        return picked if picked else cands[:limit]

    tops_d = _diversify(tops, 24)
    bottoms_d = _diversify(bottoms, 20)
    shoes_d = _diversify(shoes_list, 16)
    dresses_d = _diversify(dresses, 16)
    outer_d = _diversify(outerwear_list, 12)

    missing_slots: List[str] = []
    ranked_combos: List[Tuple[int, Dict[str, Optional[CatalogItem]]]] = []

    # Build top + bottom + shoes (+ optional outerwear) combinations
    if tops_d and bottoms_d and shoes_d:
        for t in tops_d[:12]:
            for b in bottoms_d[:10]:
                for s in shoes_d[:6]:
                    ow = None
                    if need_outerwear and outer_d:
                        # Pick best compatible outerwear not clashing with top
                        for candidate_ow in outer_d:
                            if candidate_ow.color != t.color:
                                ow = candidate_ow
                                break
                        ow = ow or outer_d[0]
                    pieces = [p for p in [t, b, s, ow] if p is not None]
                    sig = _outfit_signature(pieces)
                    if sig in exclude_sigs:
                        continue
                    score = _pair_harmony_score(pieces, season_type)
                    ranked_combos.append((score, {"top": t, "bottom": b, "shoes": s, "outerwear": ow, "dress": None}))

    # Also consider dress + shoes (+ optional outerwear) for Women on dress-friendly occasions
    if gender == "Women" and dresses_d and shoes_d and target_occasion in {"Party", "Date Night", "Office / Formal", "Smart Casual", "Casual"}:
        for d in dresses_d[:10]:
            for s in shoes_d[:6]:
                ow = outer_d[0] if (need_outerwear and outer_d) else None
                pieces = [p for p in [d, s, ow] if p is not None]
                sig = _outfit_signature(pieces)
                if sig in exclude_sigs:
                    continue
                score = _pair_harmony_score(pieces, season_type)
                ranked_combos.append((score, {"top": None, "bottom": None, "shoes": s, "outerwear": ow, "dress": d}))

    if ranked_combos:
        ranked_combos.sort(key=lambda x: -x[0])
        best_score, best_slots = ranked_combos[0]
        pieces = [p for p in best_slots.values() if p is not None]
        note = _short_reason(season_type, target_occasion, pieces)
        outfit = CoordinatedOutfit(
            id=f"outfit_{uuid.uuid4().hex[:8]}",
            name=f"Your {target_occasion.lower()} outfit",
            vibe=target_occasion,
            occasion=target_occasion,
            match_score=max(70, min(99, 75 + best_score * 2)),
            stylist_notes=note,
            color_harmony_reason="",
            top=best_slots["top"],
            bottom=best_slots["bottom"],
            shoes=best_slots["shoes"],
            outerwear=best_slots["outerwear"],
            dress=best_slots["dress"],
            palette_tags=[p.color for p in pieces if p.color],
            missing_slots=[],
        )
        return outfit, False

    # If we had valid items in slots but all combinations were already shown
    if (tops_d and bottoms_d and shoes_d) or (dresses_d and shoes_d):
        return None, True

    # Plainly report missing slots without filling with poor matches
    if not tops_d and not dresses_d:
        missing_slots.append("top")
    if not bottoms_d and not dresses_d:
        missing_slots.append("bottom")
    if not shoes_d:
        missing_slots.append("footwear")

    partial = CoordinatedOutfit(
        id=f"outfit_{uuid.uuid4().hex[:8]}",
        name=f"Your {target_occasion.lower()} outfit",
        vibe=target_occasion,
        occasion=target_occasion,
        match_score=0,
        stylist_notes=f"No matching {', '.join(missing_slots)} found for your {season_type.lower()} palette and {target_occasion.lower()} occasion.",
        color_harmony_reason="",
        top=tops_d[0] if tops_d else None,
        bottom=bottoms_d[0] if bottoms_d else None,
        shoes=shoes_d[0] if shoes_d else None,
        outerwear=outer_d[0] if (need_outerwear and outer_d) else None,
        dress=None,
        palette_tags=[],
        missing_slots=missing_slots,
    )
    return partial, False


def find_slot_replacement(
    analysis: PersonAnalysisResult,
    target_occasion: str,
    gender_override: Optional[str],
    slot: str,
    exclude_item_ids: Optional[List[str]] = None,
) -> Optional[CatalogItem]:
    """Finds the next best valid dataset item for a single slot ('Replace this item')."""
    gender = (
        gender_override.capitalize()
        if gender_override and gender_override.capitalize() in ["Men", "Women"]
        else analysis.detected_gender
    )
    if gender not in ("Men", "Women"):
        gender = "Women"

    pool = _fetch_gender_pool(gender)
    slot_key = "shoes" if slot == "footwear" else slot
    if slot_key not in pool:
        return None

    candidates = _filter_slot_candidates(
        pool[slot_key],
        target_occasion,
        analysis.season_type,
        set(exclude_item_ids or []),
    )
    return candidates[0] if candidates else None


def generate_curated_outfits(
    analysis: PersonAnalysisResult,
    target_occasion: str = "Casual",
    gender_override: Optional[str] = None,
) -> List[CoordinatedOutfit]:
    """Backwards-compatible wrapper returning the single best outfit."""
    outfit, _ = generate_single_outfit(analysis, target_occasion, gender_override)
    return [outfit] if outfit else []
