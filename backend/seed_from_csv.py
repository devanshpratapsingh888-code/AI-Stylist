import csv
import os
import uuid
import json
import asyncio
import urllib.request
from PIL import Image
from io import BytesIO

# Import our existing database and ML functions
from app.db.database import get_db
from app.services.ml_pipeline import generate_embedding, tag_image, extract_dominant_color

async def seed_from_csv(csv_path: str, image_column_name: str = "image", user_id: str = "test_user_123"):
    """
    Reads a CSV dataset, downloads/loads the images, processes them through 
    the ML pipeline (for embeddings), and injects them into the database.
    """
    print(f"Starting bulk ingestion from CSV: {csv_path}...")
    
    # Ensure local storage exists for the frontend to read
    base_dir = os.path.dirname(__file__)
    uploads_dir = os.path.join(base_dir, "uploads", "wardrobe-images", user_id)
    os.makedirs(uploads_dir, exist_ok=True)
    
    with open(csv_path, mode='r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        
        # Check if the column containing the image URL or Path actually exists
        if image_column_name not in reader.fieldnames:
            print(f"Error: Column '{image_column_name}' not found in CSV.")
            print(f"Available columns are: {reader.fieldnames}")
            print("Please pass the correct column name as the second argument.")
            return
            
        for row in reader:
            image_source = row[image_column_name]
            if not image_source:
                continue
                
            print(f"\nProcessing {image_source[:60]}...")
            
            try:
                # 1. Load image (Handles both web URLs and local file paths!)
                if image_source.startswith("http"):
                    req = urllib.request.Request(image_source, headers={'User-Agent': 'Mozilla/5.0'})
                    with urllib.request.urlopen(req) as response:
                        image = Image.open(BytesIO(response.read()))
                else:
                    # Treat as local file path
                    image = Image.open(image_source)
                
                if image.mode != "RGB":
                    image = image.convert("RGB")
                    
                # 2. Run ML Pipeline for Embeddings (Required for similarity scoring)
                print("  Generating ML embedding...")
                embedding = await asyncio.to_thread(generate_embedding, image)
                
                # 3. Handle Metadata (Tags/Colors)
                # If your CSV already has columns named 'category' or 'color', use them!
                # Otherwise, use our AI pipeline to generate them automatically.
                if "category" in row and row["category"]:
                    category = row["category"]
                    color = row.get("color", "")
                    style_tags = [s.strip() for s in row.get("style", "").split(",")] if row.get("style") else []
                else:
                    print("  No category in CSV, auto-tagging with AI...")
                    tags = await asyncio.to_thread(tag_image, image)
                    category = tags["category"]
                    color = await asyncio.to_thread(extract_dominant_color, image)
                    style_tags = tags["style_tags"]
                
                # 4. Save a local copy of the image so the frontend can display it
                item_id = str(uuid.uuid4())
                unique_filename = f"{item_id}.jpg"
                dest_path = os.path.join(uploads_dir, unique_filename)
                image.save(dest_path, format="JPEG")
                
                # 5. Construct URL (Make sure this matches your running FastAPI port)
                public_url = f"http://127.0.0.1:8000/uploads/wardrobe-images/{user_id}/{unique_filename}"
                
                # 6. Insert into Database
                with get_db() as db:
                    db.execute(
                        """
                        INSERT INTO wardrobe_items (id, user_id, image_url, category, color, style_tags, embedding)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            item_id, user_id, public_url, category, color,
                            json.dumps(style_tags), json.dumps(embedding)
                        )
                    )
                    db.commit()
                    
                print(f"✅ Added: {color} {category}")
                
            except Exception as e:
                print(f"❌ Failed to process: {e}")

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python seed_from_csv.py <path_to_csv_file> [image_column_name]")
        print("Example: python seed_from_csv.py my_dataset.csv image_url")
    else:
        csv_path = sys.argv[1]
        col_name = sys.argv[2] if len(sys.argv) > 2 else "image"
        
        if not os.path.isfile(csv_path):
            print(f"Error: File '{csv_path}' not found.")
        else:
            asyncio.run(seed_from_csv(csv_path, col_name))
