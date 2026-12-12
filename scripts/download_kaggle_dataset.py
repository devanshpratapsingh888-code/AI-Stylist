"""
Helper script to download Kaggle's Fashion Product Images Dataset and import it into FitSense.

Usage:
1. Make sure you have your Kaggle credentials set up (kaggle.json in ~/.kaggle/ or environment variables).
2. Install kagglehub or kaggle:
   pip install kagglehub
3. Run this script:
   python download_kaggle_dataset.py
"""

import os
import sys

# Add backend directory to sys.path so we can import app modules
backend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.insert(0, backend_path)

def main():
    print("=== Kaggle Fashion Dataset Downloader & Importer ===")
    try:
        import kagglehub
        print("Downloading 'paramaggarwal/fashion-product-images-small' via kagglehub...")
        dataset_path = kagglehub.dataset_download("paramaggarwal/fashion-product-images-small")
        print(f"Dataset downloaded to: {dataset_path}")
        
        styles_csv = os.path.join(dataset_path, "styles.csv")
        images_dir = os.path.join(dataset_path, "images")
        
        if not os.path.exists(styles_csv):
            print(f"Error: styles.csv not found at {styles_csv}")
            return
            
        print("Importing into FitSense catalog (500 items)...")
        from app.services.catalog_service import import_kaggle_dataset
        res = import_kaggle_dataset(styles_csv, images_dir, max_items=500)
        print(f"Import complete! {res['imported']} items added to catalog. Total in DB: {res['total_catalog']}")
        
    except ImportError:
        print("\n'kagglehub' is not installed. To install it, run:")
        print("  pip install kagglehub\n")
        print("Alternatively, if you already downloaded the dataset manually:")
        print("1. Go to the FitSense UI -> 'Dataset Catalog' tab.")
        print("2. Click 'Import Kaggle Dataset'.")
        print("3. Paste the path to your styles.csv and images directory!")

if __name__ == "__main__":
    main()
