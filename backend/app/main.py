from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

# Import routers
from app.routers import auth_router
from app.routers import wardrobe_router
from app.routers import recommend_router
from app.routers import feedback_router
from app.routers import stylist_router
from app.routers import catalog_router
from app.services.catalog_service import seed_catalog_if_empty

app = FastAPI(
    title="FitSense API",
    description="Backend API for FitSense AI Stylist. Handles wardrobe management, outfit recommendations, user feedback, and personal color styling from fashion datasets.",
    version="2.0.0"
)

from app.services.ml_pipeline import load_model
@app.on_event("startup")
def startup_event():
    import logging
    logger = logging.getLogger(__name__)
    logger.info("Initializing catalog and pre-loading ML model...")
    seed_catalog_if_empty()
    try:
        load_model()
        logger.info("Model pre-loaded successfully.")
    except Exception as e:
        logger.warning(f"Model pre-loading will defer to first request: {e}")


# Configure CORS from ALLOWED_ORIGINS (comma-separated)
DEFAULT_ALLOWED_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", DEFAULT_ALLOWED_ORIGINS).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Accept", "Authorization"],
)

# Include the routers to bind the endpoints to the application
app.include_router(auth_router.router)
app.include_router(stylist_router.router)
app.include_router(catalog_router.router)
app.include_router(wardrobe_router.router)
app.include_router(recommend_router.router)
app.include_router(feedback_router.router)

# Mount static files for local image storage
UPLOADS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads")
os.makedirs(os.path.join(UPLOADS_DIR, "wardrobe-images"), exist_ok=True)
os.makedirs(os.path.join(UPLOADS_DIR, "person-photos"), exist_ok=True)
os.makedirs(os.path.join(UPLOADS_DIR, "kaggle-images"), exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOADS_DIR), name="uploads")

@app.get("/")
def health_check():
    """
    Simple health check endpoint to verify the server is running.
    """
    return {"status": "healthy", "service": "FitSense API"}
