import logging
import math
from typing import Tuple
import numpy as np
from PIL import Image
from sklearn.cluster import KMeans
import torch

from app.models.stylist import PersonAnalysisResult, ColorChip
from app.services.ml_pipeline import load_model, _DEVICE

logger = logging.getLogger(__name__)

# Named heuristic thresholds for skin masking and CIELAB undertone/season classification
SKIN_MIN_R = 50
SKIN_MIN_G = 35
SKIN_MIN_B = 25
SKIN_MIN_CHROMA_SPREAD = 8
SKIN_CB_MIN = 77
SKIN_CB_MAX = 134
SKIN_CR_MIN = 130
SKIN_CR_MAX = 175
MIN_SKIN_PIXELS = 40

COOL_HUE_MAX_DEG = 45.0
WARM_HUE_MIN_DEG = 56.0
NEUTRAL_MID_HUE_DEG = 50.5
LIGHT_SEASON_L_THRESHOLD = 62.0

# Curated palettes for the 4 primary Seasonal Color profiles
SEASON_PALETTES = {
    "Warm Autumn": {
        "description": "Rich, earthy tones with golden warmth complement your natural colouring.",
        "flattering": [
            ColorChip(name="Terracotta", hex="#C05C46"),
            ColorChip(name="Olive Green", hex="#556B2F"),
            ColorChip(name="Mustard", hex="#E1AD01"),
            ColorChip(name="Warm Camel", hex="#C19A6B"),
            ColorChip(name="Rust Brown", hex="#8B3103"),
            ColorChip(name="Warm Beige", hex="#D8C2A7"),
        ],
        "avoid": [
            ColorChip(name="Icy Silver", hex="#D8D8E0"),
            ColorChip(name="Neon Magenta", hex="#FF007F"),
            ColorChip(name="Cool Grey", hex="#808080"),
        ],
    },
    "Warm Spring": {
        "description": "Clear, warm, and bright shades bring out your golden undertone.",
        "flattering": [
            ColorChip(name="Warm Coral", hex="#F88379"),
            ColorChip(name="Peach", hex="#FFB07C"),
            ColorChip(name="Honey Gold", hex="#EBA937"),
            ColorChip(name="Turquoise", hex="#40E0D0"),
            ColorChip(name="Warm Cream", hex="#FFFDD0"),
            ColorChip(name="Golden Khaki", hex="#BDB76B"),
        ],
        "avoid": [
            ColorChip(name="Stark Pitch Black", hex="#111111"),
            ColorChip(name="Cool Slate Grey", hex="#708090"),
            ColorChip(name="Ash Brown", hex="#544C4A"),
        ],
    },
    "Cool Summer": {
        "description": "Soft, muted, and cool-tinted hues harmonize with your complexion.",
        "flattering": [
            ColorChip(name="Slate Blue", hex="#6A5ACD"),
            ColorChip(name="Dusty Rose", hex="#DCAE96"),
            ColorChip(name="Lavender", hex="#B57EDC"),
            ColorChip(name="Sage Green", hex="#9CAF88"),
            ColorChip(name="Powder Blue", hex="#B0E0E6"),
            ColorChip(name="Soft Mauve", hex="#915F6D"),
        ],
        "avoid": [
            ColorChip(name="Mustard Yellow", hex="#E1AD01"),
            ColorChip(name="Bright Orange", hex="#FF5F1F"),
            ColorChip(name="Warm Rust", hex="#8B3103"),
        ],
    },
    "Cool Winter": {
        "description": "Crisp, high-contrast jewel tones and cool neutrals suit your colouring.",
        "flattering": [
            ColorChip(name="Royal Cobalt", hex="#0047AB"),
            ColorChip(name="Emerald", hex="#50C878"),
            ColorChip(name="True Black", hex="#0A0A0A"),
            ColorChip(name="Crisp White", hex="#FFFFFF"),
            ColorChip(name="Ruby Red", hex="#E0115F"),
            ColorChip(name="Deep Violet", hex="#800080"),
        ],
        "avoid": [
            ColorChip(name="Muddy Brown", hex="#5C4033"),
            ColorChip(name="Warm Camel", hex="#C19A6B"),
            ColorChip(name="Olive Gold", hex="#6B8E23"),
        ],
    },
}


def validate_lighting_and_person(image: Image.Image) -> None:
    """
    Validates that the uploaded image has usable lighting and depicts a person/face.
    Raises ValueError with clear user guidance on failure.
    """
    img = image.convert("RGB")
    img.thumbnail((300, 300))
    arr = np.array(img).astype(np.float32)

    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    mean_luma = float(np.mean(luma))
    overexposed_ratio = float(np.mean(luma > 245))

    if mean_luma < 38:
        raise ValueError(
            "This photo is too dark to read your colouring accurately. Try a photo taken in bright, natural light."
        )
    if mean_luma > 242 or overexposed_ratio > 0.65:
        raise ValueError(
            "This photo is overexposed or washed out. Try a photo taken in softer, even lighting."
        )

    try:
        model, processor = load_model()
        prompts = [
            "a portrait photo or selfie of a person's face",
            "a photo of a person",
            "an empty room, landscape, object, or clothing item without a person",
        ]
        inputs = processor(text=prompts, images=img, return_tensors="pt", padding=True).to(_DEVICE)
        with torch.no_grad():
            outputs = model(**inputs)
            probs = outputs.logits_per_image.softmax(dim=1).cpu().numpy()[0]

        person_prob = float(probs[0] + probs[1])
        non_person_prob = float(probs[2])
        if non_person_prob > 0.58 or person_prob < 0.42:
            raise ValueError(
                "No face or person was detected in this photo. Upload a clear front-facing portrait or selfie."
            )
    except ValueError:
        raise
    except Exception as e:
        logger.warning(f"CLIP person check skipped due to error: {e}")


def extract_skin_pixels(image: Image.Image) -> Tuple[np.ndarray, str]:
    """
    Extracts skin pixels from a portrait or body photo using YCbCr chrominance
    bounds without requiring R > G > B or R - G > 12 (which pre-biases warm tones).
    Returns RGB array of dominant skin tone and its hex code.
    """
    img = image.convert("RGB")
    img.thumbnail((300, 300))
    arr = np.array(img)

    h, w, _ = arr.shape
    crop = arr[int(h * 0.1) : int(h * 0.75), int(w * 0.15) : int(w * 0.85)]
    pixels = crop.reshape(-1, 3).astype(np.float32)

    R, G, B = pixels[:, 0], pixels[:, 1], pixels[:, 2]

    rgb_rule = (
        (R > SKIN_MIN_R)
        & (G > SKIN_MIN_G)
        & (B > SKIN_MIN_B)
        & (np.maximum(np.maximum(R, G), B) - np.minimum(np.minimum(R, G), B) > SKIN_MIN_CHROMA_SPREAD)
        & (R >= G)
        & (R >= B)
    )

    Cb = 128 - 0.168736 * R - 0.331264 * G + 0.5 * B
    Cr = 128 + 0.5 * R - 0.418688 * G - 0.081312 * B
    ycbcr_rule = (Cb >= SKIN_CB_MIN) & (Cb <= SKIN_CB_MAX) & (Cr >= SKIN_CR_MIN) & (Cr <= SKIN_CR_MAX)

    skin_pixels = pixels[rgb_rule & ycbcr_rule]

    if len(skin_pixels) < MIN_SKIN_PIXELS:
        raise ValueError(
            "Could not detect clear skin tones in this photo. Upload a well-lit portrait without heavy filters."
        )

    kmeans = KMeans(n_clusters=min(3, len(skin_pixels)), random_state=42, n_init=5)
    kmeans.fit(skin_pixels)

    centers = kmeans.cluster_centers_
    luminances = 0.299 * centers[:, 0] + 0.587 * centers[:, 1] + 0.114 * centers[:, 2]
    sorted_idx = np.argsort(luminances)
    chosen_center = centers[sorted_idx[len(sorted_idx) // 2]]

    rgb = np.clip(chosen_center, 0, 255).astype(int)
    hex_code = f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"
    return rgb, hex_code


def rgb_to_lab(skin_rgb: np.ndarray) -> Tuple[float, float, float]:
    """
    Converts an sRGB [0..255] triplet to CIELAB (L*, a*, b*) under D65 illuminant.
    """
    def _linearize(c: float) -> float:
        v = c / 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    def _f(t: float) -> float:
        return t ** (1.0 / 3.0) if t > 0.008856 else 7.787 * t + 16.0 / 116.0

    r = _linearize(float(skin_rgb[0]))
    g = _linearize(float(skin_rgb[1]))
    b = _linearize(float(skin_rgb[2]))

    x = (0.4124564 * r + 0.3575761 * g + 0.1804375 * b) / 0.95047
    y = (0.2126729 * r + 0.7151522 * g + 0.0721750 * b) / 1.00000
    z = (0.0193339 * r + 0.1191920 * g + 0.9503041 * b) / 1.08883

    l_star = 116.0 * _f(y) - 16.0
    a_star = 500.0 * (_f(x) - _f(y))
    b_star = 200.0 * (_f(y) - _f(z))
    return l_star, a_star, b_star


def determine_seasonal_profile(skin_rgb: np.ndarray) -> Tuple[str, str, float]:
    """
    Heuristic classification of undertone ('Warm', 'Cool', or 'Neutral') and
    seasonal profile using CIELAB hue angle (atan2(b*, a*)) and lightness (L*).
    """
    l_star, a_star, b_star = rgb_to_lab(skin_rgb)
    hue_angle = math.degrees(math.atan2(b_star, a_star))
    is_light = l_star >= LIGHT_SEASON_L_THRESHOLD

    if hue_angle > WARM_HUE_MIN_DEG:
        undertone = "Warm"
        season = "Warm Spring" if is_light else "Warm Autumn"
    elif hue_angle < COOL_HUE_MAX_DEG:
        undertone = "Cool"
        season = "Cool Summer" if is_light else "Cool Winter"
    else:
        undertone = "Neutral"
        if hue_angle >= NEUTRAL_MID_HUE_DEG:
            season = "Warm Spring" if is_light else "Warm Autumn"
        else:
            season = "Cool Summer" if is_light else "Cool Winter"

    dist = min(abs(hue_angle - COOL_HUE_MAX_DEG), abs(hue_angle - WARM_HUE_MIN_DEG))
    confidence = min(0.95, max(0.60, 0.70 + dist * 0.01))
    return undertone, season, round(confidence, 2)


def detect_presentation_clip(image: Image.Image) -> str:
    """
    Classifies presentation as 'Men' or 'Women' consistently using CLIP so
    gendered garment pools never mix when Category is 'Any'.
    """
    try:
        model, processor = load_model()
        img = image.convert("RGB") if image.mode != "RGB" else image
        prompts = ["photo of a man", "photo of a woman"]
        inputs = processor(text=prompts, images=img, return_tensors="pt", padding=True).to(_DEVICE)
        with torch.no_grad():
            outputs = model(**inputs)
            probs = outputs.logits_per_image.softmax(dim=1).cpu().numpy()[0]
        return "Men" if probs[0] >= probs[1] else "Women"
    except Exception as e:
        logger.warning(f"CLIP gender detection fallback: {e}")
        return "Women"


def analyze_person(image: Image.Image, requested_gender: str = None) -> PersonAnalysisResult:
    """
    Complete analysis pipeline for an uploaded person photo.
    """
    validate_lighting_and_person(image)
    skin_rgb, skin_hex = extract_skin_pixels(image)
    undertone, season_type, confidence = determine_seasonal_profile(skin_rgb)

    if requested_gender and requested_gender.capitalize() in ["Men", "Women"]:
        gender = requested_gender.capitalize()
    else:
        gender = detect_presentation_clip(image)

    season_data = SEASON_PALETTES.get(season_type, SEASON_PALETTES["Warm Autumn"])

    return PersonAnalysisResult(
        skin_hex=skin_hex,
        skin_rgb=[int(skin_rgb[0]), int(skin_rgb[1]), int(skin_rgb[2])],
        undertone=undertone,
        season_type=season_type,
        season_description=season_data["description"],
        flattering_colors=season_data["flattering"],
        avoid_colors=season_data["avoid"],
        detected_gender=gender,
        confidence=confidence,
        silhouette_notes=season_data["description"],
    )
