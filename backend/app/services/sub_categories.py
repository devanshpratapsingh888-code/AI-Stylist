from typing import Optional

CANONICAL_SUB_CATEGORIES = (
    # Tops
    "tshirts",
    "shirts",
    "tops",
    "tunics",
    "kurtas",
    # Bottoms
    "jeans",
    "trousers",
    "skirts",
    "shorts",
    "track pants",
    "leggings",
    "capris",
    # Dresses
    "dresses",
    # Outerwear
    "blazers",
    "jackets",
    "coats",
    "sweaters",
    "sweatshirts",
    "waistcoat",
    # Footwear
    "casual shoes",
    "formal shoes",
    "sports shoes",
    "heels",
    "flats",
    "sandals",
    "boots",
)

_SUB_CATEGORY_SYNONYMS = {
    # Tops
    "t-shirt": "tshirts",
    "t-shirts": "tshirts",
    "tshirt": "tshirts",
    "tshirts": "tshirts",
    "tee": "tshirts",
    "tees": "tshirts",
    "polo": "tshirts",
    "polos": "tshirts",
    "shirt": "shirts",
    "shirts": "shirts",
    "overshirt": "shirts",
    "overshirts": "shirts",
    "oxford": "shirts",
    "top": "tops",
    "tops": "tops",
    "blouse": "tops",
    "blouses": "tops",
    "camisole": "tops",
    "camisoles": "tops",
    "tunic": "tunics",
    "tunics": "tunics",
    "kurta": "kurtas",
    "kurtas": "kurtas",
    "kurti": "kurtas",
    "kurtis": "kurtas",
    # Bottoms
    "jean": "jeans",
    "jeans": "jeans",
    "denim": "jeans",
    "trouser": "trousers",
    "trousers": "trousers",
    "chino": "trousers",
    "chinos": "trousers",
    "pant": "trousers",
    "pants": "trousers",
    "cargo": "trousers",
    "cargos": "trousers",
    "skirt": "skirts",
    "skirts": "skirts",
    "short": "shorts",
    "shorts": "shorts",
    "track pant": "track pants",
    "track pants": "track pants",
    "trackpant": "track pants",
    "trackpants": "track pants",
    "sweatpant": "track pants",
    "sweatpants": "track pants",
    "legging": "leggings",
    "leggings": "leggings",
    "capri": "capris",
    "capris": "capris",
    # Dresses
    "dress": "dresses",
    "dresses": "dresses",
    "midi dress": "dresses",
    "slip dress": "dresses",
    "sundress": "dresses",
    "gown": "dresses",
    "gowns": "dresses",
    "jumpsuit": "dresses",
    "jumpsuits": "dresses",
    # Outerwear
    "blazer": "blazers",
    "blazers": "blazers",
    "jacket": "jackets",
    "jackets": "jackets",
    "bomber": "jackets",
    "bombers": "jackets",
    "leather jacket": "jackets",
    "trucker": "jackets",
    "coat": "coats",
    "coats": "coats",
    "overcoat": "coats",
    "overcoats": "coats",
    "trench": "coats",
    "sweater": "sweaters",
    "sweaters": "sweaters",
    "cardigan": "sweaters",
    "cardigans": "sweaters",
    "sweatshirt": "sweatshirts",
    "sweatshirts": "sweatshirts",
    "hoodie": "sweatshirts",
    "hoodies": "sweatshirts",
    "waistcoat": "waistcoat",
    "waistcoats": "waistcoat",
    "nehru jacket": "waistcoat",
    "nehru jackets": "waistcoat",
    # Footwear
    "casual shoe": "casual shoes",
    "casual shoes": "casual shoes",
    "sneaker": "casual shoes",
    "sneakers": "casual shoes",
    "formal shoe": "formal shoes",
    "formal shoes": "formal shoes",
    "oxford shoes": "formal shoes",
    "oxfords": "formal shoes",
    "derby": "formal shoes",
    "derbies": "formal shoes",
    "loafer": "formal shoes",
    "loafers": "formal shoes",
    "sports shoe": "sports shoes",
    "sports shoes": "sports shoes",
    "sport shoe": "sports shoes",
    "running shoes": "sports shoes",
    "heel": "heels",
    "heels": "heels",
    "flat": "flats",
    "flats": "flats",
    "sandal": "sandals",
    "sandals": "sandals",
    "boot": "boots",
    "boots": "boots",
}


def normalise_sub_category(
    sub_category: Optional[str],
    category: Optional[str] = None,
) -> str:
    """
    Maps singular, plural, and synonym sub-category names to CANONICAL_SUB_CATEGORIES.
    """
    raw = (sub_category or "").strip().lower()
    cat = (category or "").strip().lower()

    if raw == "knitwear":
        return "sweaters" if cat == "outerwear" else "tops"

    if raw in _SUB_CATEGORY_SYNONYMS:
        return _SUB_CATEGORY_SYNONYMS[raw]

    if raw in CANONICAL_SUB_CATEGORIES:
        return raw

    # Fallback by top-level category if sub_category is empty or unknown
    if cat == "top":
        return "tops"
    if cat == "bottom":
        return "trousers"
    if cat == "dress":
        return "dresses"
    if cat == "outerwear":
        return "jackets"
    if cat == "shoes":
        return "casual shoes"
    return raw
