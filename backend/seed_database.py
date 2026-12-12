import os
import shutil
import uuid
import json
import asyncio
from PIL import Image

# Import our existing database and ML functions
from app.db.database import get_db
from app.services.ml_pipeline import generate_embedding, tag_image, extract_dominant_color

async def seed_dataset(dataset_folder: str, user_id: str = "test_user_123"):
    """
    Reads a folder of images, processes them through the ML pipeline, 
    and inserts them directly into the database.
    """
    print(f"Starting bulk ingestion from {dataset_folder}...")
    
    # Ensure the local uploads directory exists
    base_dir = os.path.dirname(__file__)
    uploads_dir = os.path.join(base_dir, "uploads", "wardrobe-images", user_id)
    os.makedirs(uploads_dir, exist_ok=True)
    
    valid_extensions = ('.png', '.jpg', '.jpeg', '.webp')
    
    for filename in os.listdir(dataset_folder):
        if not filename.lower().endswith(valid_extensions):
            continue
            
        file_path = os.path.join(dataset_folder, filename)
        print(f"\nProcessing {filename}...")
        
        try:
            # 1. Load image
            image = Image.open(file_path)
            if image.mode != "RGB":
                image = image.convert("RGB")
                
            # 2. Run ML Pipeline (using thread to avoid blocking if run in async context)
            print("  Running ML inference...")
            embedding = await asyncio.to_thread(generate_embedding, image)
            tags = await asyncio.to_thread(tag_image, image)
            dominant_color = await asyncio.to_thread(extract_dominant_color, image)
            
            # 3. Copy image to our app's storage folder
            file_ext = filename.split(".")[-1]
            item_id = str(uuid.uuid4())
            unique_filename = f"{item_id}.{file_ext}"
            dest_path = os.path.join(uploads_dir, unique_filename)
            shutil.copy2(file_path, dest_path)
            
            # 4. Construct URL (Make sure this matches your running FastAPI port)
            public_url = f"http://127.0.0.1:8000/uploads/wardrobe-images/{user_id}/{unique_filename}"
            
            # 5. Insert into Database
            with get_db() as db:
                db.execute(
                    """
                    INSERT INTO wardrobe_items (id, user_id, image_url, category, color, style_tags, embedding)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        item_id, user_id, public_url, tags["category"], dominant_color,
                        json.dumps(tags["style_tags"]), json.dumps(embedding)
                    )
                )
                db.commit()
                
            print(f"✅ Successfully added: {tags['color']} {tags['category']} ({', '.join(tags['style_tags'])})")
            
        except Exception as e:
            print(f"❌ Failed to process {filename}: {e}")

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python seed_database.py <path_to_dataset_folder>")
    else:
        dataset_path = sys.argv[1]
        if not os.path.isdir(dataset_path):
            print(f"Error: Directory '{dataset_path}' not found.")
        else:
            asyncio.run(seed_dataset(dataset_path))
