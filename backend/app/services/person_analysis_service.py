import logging
from typing import Tuple
import numpy as np
from PIL import Image
from sklearn.cluster import KMeans
import torch

from app.models.stylist import PersonAnalysisResult, ColorChip
from app.services.ml_pipeline import load_model, _DEVICE

logger = logging.getLogger(__name__)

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
    Extracts skin pixels from a portrait or body photo using RGB & YCbCr thresholding.
    Returns RGB array of skin pixels and dominant skin hex code.
    """
    img = image.convert("RGB")
    img.thumbnail((300, 300))
    arr = np.array(img)

    h, w, _ = arr.shape
    crop = arr[int(h * 0.1) : int(h * 0.75), int(w * 0.15) : int(w * 0.85)]
    pixels = crop.reshape(-1, 3).astype(np.float32)

    R, G, B = pixels[:, 0], pixels[:, 1], pixels[:, 2]

    rgb_rule = (
        (R > 60)
        & (G > 40)
        & (B > 20)
        & (np.maximum(np.maximum(R, G), B) - np.minimum(np.minimum(R, G), B) > 15)
        & (np.abs(R - G) > 12)
        & (R > G)
        & (G > B)
    )

    Cb = 128 - 0.168736 * R - 0.331264 * G + 0.5 * B
    Cr = 128 + 0.5 * R - 0.418688 * G - 0.081312 * B
    ycbcr_rule = (Cb >= 77) & (Cb <= 130) & (Cr >= 130) & (Cr <= 175)

    skin_pixels = pixels[rgb_rule & ycbcr_rule]

    if len(skin_pixels) < 40:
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


def determine_seasonal_profile(skin_rgb: np.ndarray) -> Tuple[str, str, float]:
    """
    Analyzes skin tone RGB to identify undertone (Warm/Cool/Neutral-Cool) and Season.
    """
    r, g, b = float(skin_rgb[0]), float(skin_rgb[1]), float(skin_rgb[2])
    luminance = 0.299 * r + 0.587 * g + 0.114 * b
    warmth_ratio = (r + 0.5 * g) / max(b + 1e-5, 1.0)
    yellow_factor = g - b
    red_factor = r - g

    is_warm = (warmth_ratio > 1.35) or (yellow_factor > 25)

    if is_warm:
        undertone = "Warm"
        season = "Warm Spring" if luminance > 160 else "Warm Autumn"
    else:
        if warmth_ratio < 1.25 or (red_factor > 35 and yellow_factor < 20):
            undertone = "Cool"
        else:
            undertone = "Neutral-Cool"
        season = "Cool Summer" if luminance > 155 else "Cool Winter"

    confidence = min(0.98, max(0.85, 0.75 + abs(warmth_ratio - 1.3) * 0.15))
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
