import logging
# pyrefly: ignore [missing-import]
import torch
import numpy as np
from PIL import Image
# pyrefly: ignore [missing-import]
from transformers import CLIPProcessor, CLIPModel
from sklearn.cluster import KMeans
from typing import List, Dict, Any
import math

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Custom Exceptions
class MLProcessingError(Exception):
    """Custom exception raised when ML processing fails."""
    pass

# Singleton state for the model
_MODEL = None
_PROCESSOR = None
_DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
_MODEL_NAME = "openai/clip-vit-base-patch32"

# Defined categories for zero-shot classification
CANDIDATE_CATEGORIES = ["top", "bottom", "dress", "outerwear", "shoes", "accessory"]
CANDIDATE_STYLES = ["casual", "formal", "ethnic", "sporty", "party"]
CANDIDATE_COLORS = ["black", "white", "blue", "red", "green", "beige", "yellow", "pink", "brown", "grey"]

# Basic RGB mapping for dominant color fallback
COLOR_RGB_MAP = {
    "black": (0, 0, 0),
    "white": (255, 255, 255),
    "blue": (0, 0, 255),
    "red": (255, 0, 0),
    "green": (0, 255, 0),
    "beige": (245, 245, 220),
    "yellow": (255, 255, 0),
    "pink": (255, 192, 203),
    "brown": (165, 42, 42),
    "grey": (128, 128, 128)
}

# Color pairing heuristic
# Neutral colors pair well with anything
NEUTRAL_COLORS = {"black", "white", "beige", "grey"}
# Some basic complementary rules (very simplified)
COMPLEMENTARY = {
    "red": ["green", "blue", "black", "white"],
    "blue": ["yellow", "white", "beige", "red"],
    "green": ["red", "brown", "beige", "white"],
    "yellow": ["blue", "grey", "black"],
    "pink": ["grey", "white", "blue"],
    "brown": ["green", "beige", "white"]
}

def load_model():
    """
    Loads the pretrained CLIP model and processor into memory.
    Uses a singleton pattern to ensure it's only loaded once across the application lifecycle.
    This avoids the massive overhead of loading the model weights per request.
    """
    global _MODEL, _PROCESSOR
    if _MODEL is None or _PROCESSOR is None:
        logger.info(f"Loading CLIP model '{_MODEL_NAME}' on {_DEVICE}...")
        try:
            _MODEL = CLIPModel.from_pretrained(_MODEL_NAME).to(_DEVICE)
            _PROCESSOR = CLIPProcessor.from_pretrained(_MODEL_NAME)
            logger.info("Model loaded successfully.")
        except Exception as e:
            import traceback
            with open('error_traceback.txt', 'w') as f:
                f.write(traceback.format_exc())
            logger.error(f"Failed to load model: {e}\n{traceback.format_exc()}")
            raise MLProcessingError(f"Model initialization failed: {e}")
    return _MODEL, _PROCESSOR

def generate_embedding(image: Image.Image) -> List[float]:
    """
    Generates a normalized image embedding vector using the CLIP model.
    
    Args:
        image: A PIL Image object.
        
    Returns:
        A list of floats representing the embedding, suitable for database storage.
        
    Raises:
        MLProcessingError: If embedding generation fails (e.g., bad image format).
    """
    model, processor = load_model()
    try:
        if image.mode != "RGB":
            image = image.convert("RGB")
            
        inputs = processor(images=image, return_tensors="pt").to(_DEVICE)
        
        with torch.no_grad():
            image_features = model.get_image_features(**inputs)
            if not isinstance(image_features, torch.Tensor):
                image_features = getattr(image_features, 'image_embeds', getattr(image_features, 'pooler_output', image_features))
            
        # Normalize the embedding for cosine similarity
        image_features = image_features / image_features.norm(p=2, dim=-1, keepdim=True)
        
        # Convert tensor to python list
        embedding_list = image_features.cpu().numpy()[0].tolist()
        return embedding_list
    except Exception as e:
        logger.error(f"Error generating embedding: {e}")
        raise MLProcessingError(f"Failed to generate embedding: {e}")

def tag_image(image: Image.Image) -> Dict[str, Any]:
    """
    Performs zero-shot image classification using CLIP to identify clothing attributes.
    
    Args:
        image: A PIL Image object.
        
    Returns:
        A dictionary containing the best-matched category, color, and style(s) 
        along with confidence scores.
    """
    model, processor = load_model()
    
    try:
        if image.mode != "RGB":
            image = image.convert("RGB")
            
        # Format candidate texts to give CLIP better context
        category_texts = [f"a photo of a {c}" for c in CANDIDATE_CATEGORIES]
        style_texts = [f"a photo of a {s} outfit" for s in CANDIDATE_STYLES]
        color_texts = [f"a photo of a {c} clothing item" for c in CANDIDATE_COLORS]
        
        all_texts = category_texts + style_texts + color_texts
        
        inputs = processor(text=all_texts, images=image, return_tensors="pt", padding=True).to(_DEVICE)
        
        with torch.no_grad():
            outputs = model(**inputs)
            
        # image-text similarity score (softmax per image)
        logits_per_image = outputs.logits_per_image
        probs = logits_per_image.softmax(dim=1).cpu().numpy()[0]
        
        # Split probabilities back into groups
        cat_probs = probs[:len(CANDIDATE_CATEGORIES)]
        style_probs = probs[len(CANDIDATE_CATEGORIES):len(CANDIDATE_CATEGORIES)+len(CANDIDATE_STYLES)]
        color_probs = probs[len(CANDIDATE_CATEGORIES)+len(CANDIDATE_STYLES):]
        
        # We re-normalize probabilities per group so they sum to 1 within the group context
        cat_probs = cat_probs / cat_probs.sum()
        style_probs = style_probs / style_probs.sum()
        color_probs = color_probs / color_probs.sum()
        
        best_cat_idx = np.argmax(cat_probs)
        best_color_idx = np.argmax(color_probs)
        
        # For styles, allow multiple if confidence is close to the top match
        best_style_prob = np.max(style_probs)
        style_threshold = best_style_prob * 0.8 # within 80% of the top score
        top_styles = [
            CANDIDATE_STYLES[i] for i, p in enumerate(style_probs) if p >= style_threshold
        ]
        
        return {
            "category": CANDIDATE_CATEGORIES[best_cat_idx],
            "category_confidence": float(cat_probs[best_cat_idx]),
            "color": CANDIDATE_COLORS[best_color_idx],
            "color_confidence": float(color_probs[best_color_idx]),
            "style_tags": top_styles
        }
    except Exception as e:
        logger.error(f"Error tagging image: {e}")
        raise MLProcessingError(f"Failed to tag image: {e}")

def extract_dominant_color(image: Image.Image) -> str:
    """
    Extracts the dominant color of an image using K-Means clustering.
    
    Methodology (for report):
    While CLIP can perform zero-shot color classification, it can be easily confused by 
    backgrounds, printed graphics, or multi-colored patterns. By isolating the pixels and 
    running a clustering algorithm like K-Means, we extract the mathematical dominant color 
    of the pixels directly. Having this as a secondary, deterministic fallback method provides 
    more robust color detection when CLIP's confidence is low, and serves as an excellent 
    contrast of traditional CV techniques versus deep learning.
    
    Args:
        image: A PIL Image object.
        
    Returns:
        The nearest named color string from CANDIDATE_COLORS.
    """
    try:
        # Resize to speed up k-means
        img = image.copy()
        img.thumbnail((100, 100))
        if img.mode != "RGB":
            img = img.convert("RGB")
            
        pixels = np.array(img).reshape(-1, 3)
        
        # Use K-Means to find the top 3 dominant colors
        kmeans = KMeans(n_clusters=3, n_init="auto", random_state=42)
        kmeans.fit(pixels)
        
        # Get the color with the most pixels assigned to it
        labels = kmeans.labels_
        counts = np.bincount(labels)  # type: ignore
        dominant_center = kmeans.cluster_centers_[np.argmax(counts)]
        
        # Find the nearest color in our predefined map
        best_color = "black"
        min_dist = float('inf')
        
        for color_name, rgb in COLOR_RGB_MAP.items():
            dist = math.sqrt(sum((c1 - c2) ** 2 for c1, c2 in zip(dominant_center, rgb)))
            if dist < min_dist:
                min_dist = dist
                best_color = color_name
                
        return best_color
    except Exception as e:
        logger.error(f"Error extracting dominant color: {e}")
        raise MLProcessingError(f"Failed to extract dominant color: {e}")

def compute_compatibility(embedding_a: List[float], embedding_b: List[float], 
                          color_a: str, color_b: str) -> float:
    """
    Computes a compatibility score between two clothing items.
    
    Methodology (for report):
    The score is a weighted combination of two metrics:
    1. Embedding Similarity (70% weight): Uses cosine similarity between the CLIP features. 
       This captures abstract stylistic compatibility, textures, and deep features learned by CLIP.
    2. Color Compatibility (30% weight): A rule-based heuristic that rewards neutral pairings, 
       matching colors, or complementary colors. This ensures that even if styles match, 
       clashing colors will appropriately penalize the overall score.
       
    Args:
        embedding_a: Features of item A.
        embedding_b: Features of item B.
        color_a: Color of item A.
        color_b: Color of item B.
        
    Returns:
        A float between 0.0 and 1.0 representing the compatibility score.
    """
    # 1. Compute cosine similarity for embeddings
    vec_a = np.array(embedding_a)
    vec_b = np.array(embedding_b)
    
    # Cosine similarity = dot product (since vectors are already normalized in generate_embedding)
    cos_sim = np.dot(vec_a, vec_b)
    # Normalize cosine similarity from [-1, 1] to [0, 1]
    embedding_score = (cos_sim + 1.0) / 2.0
    
    # 2. Compute color compatibility score [0, 1]
    color_score = 0.5 # Default neutral score
    
    if color_a == color_b:
        color_score = 0.8 # matching colors usually look good, but can be overwhelming
    elif color_a in NEUTRAL_COLORS or color_b in NEUTRAL_COLORS:
        color_score = 0.9 # Neutrals pair very well with almost anything
    elif color_a in COMPLEMENTARY and color_b in COMPLEMENTARY[color_a]:
        color_score = 1.0 # Complementary matches get max score
    elif color_b in COMPLEMENTARY and color_a in COMPLEMENTARY[color_b]:
        color_score = 1.0
    else:
        color_score = 0.3 # Clashing colors get penalized
        
    # Combine scores (70% embedding, 30% color)
    final_score = (0.7 * embedding_score) + (0.3 * color_score)
    
    # Clamp between 0 and 1 just in case
    return float(max(0.0, min(1.0, final_score)))


if __name__ == "__main__":
    # --- Example Usage / Standalone Testing ---
    print("Initializing ML Pipeline standalone test...")
    
    # Create dummy images for testing without needing external files
    img1 = Image.new('RGB', (224, 224), color = (255, 0, 0)) # Red image
    img2 = Image.new('RGB', (224, 224), color = (0, 0, 255)) # Blue image
    
    print("\n1. Testing Model Load...")
    load_model()
    
    print("\n2. Testing Embedding Generation...")
    emb1 = generate_embedding(img1)
    emb2 = generate_embedding(img2)
    print(f"Generated embeddings. Length of vector: {len(emb1)}")
    print(f"First 5 values of emb1: {emb1[:5]}")
    
    print("\n3. Testing Zero-shot Tagging...")
    tags1 = tag_image(img1)
    print(f"Tags for Image 1 (Red): {tags1}")
    
    print("\n4. Testing K-Means Dominant Color Extraction...")
    dom_color1 = extract_dominant_color(img1)
    print(f"Dominant color for Image 1: {dom_color1}")
    
    print("\n5. Testing Compatibility Scoring...")
    score = compute_compatibility(
        embedding_a=emb1, 
        embedding_b=emb2, 
        color_a="red", 
        color_b="blue"
    )
    print(f"Compatibility score between Image 1 (Red) and Image 2 (Blue): {score:.4f}")
    
    print("\nML Pipeline testing completed successfully!")
