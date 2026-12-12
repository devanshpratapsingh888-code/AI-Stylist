# FitSense - Personal AI Stylist & Dataset Outfit Recommendation System

FitSense is a next-generation AI styling application. A person uploads their photo, and the app uses computer vision to analyze their skin tone, undertones, and seasonal color palette (Warm Autumn, Cool Winter, Warm Spring, Cool Summer), then curates complete, flattering outfits from a fashion dataset (including built-in curated catalogs and open datasets like Kaggle's Fashion Product Images).

---

## 🌟 Core Features

1. **Personal Photo Color Analysis:**
   - **Skin Pixel Detection:** Uses YCbCr & RGB color space thresholding and K-Means clustering to isolate skin pigments.
   - **Undertone Classification:** Classifies warm vs. cool vs. neutral undertones based on chrominance ratios and carotenoid/melanin balance.
   - **Seasonal Color Palette:** Maps the user to their seasonal color profile:
     - 🍂 **Warm Autumn:** Earthy terracotta, olive, camel, mustard, rust.
     - ❄️ **Cool Winter:** Jewel tones, cobalt blue, emerald green, pure black, crisp white.
     - 🌸 **Warm Spring:** Bright peach, warm coral, honey gold, turquoise.
     - 🌊 **Cool Summer:** Muted slate blue, sage, lavender, dusty rose.
   - **Flattering Colors & Colors to Avoid:** Provides clear hex chips and explanation.

2. **Dataset-Driven Outfit Recommendations:**
   - Preloaded with a stylish seed catalog of items across Men, Women, and Unisex (Tops, Bottoms, Footwear, Outerwear, Dresses).
   - Pairs complete coordinated outfits: `Top + Bottom + Shoes + Outerwear` or `Dress + Shoes + Outerwear`.
   - Generates **"Why this suits you"** Stylist Commentary explaining color theory, silhouette balance, and styling tips.

3. **Open Dataset Integration (Kaggle):**
   - Built-in support to import Kaggle's **Fashion Product Images Dataset** (`styles.csv` + images).
   - Importer normalizes categories, tags, colors, and generates or caches embeddings.
   - User-friendly UI modal to import dataset paths with 1 click.

4. **Wardrobe Management (Optional):**
   - Retains ability for users to upload and manage personal clothing items if desired.

---

## 🏗️ Architecture

```text
+------------------------------------+           +------------------------------------+
|          React Frontend            |           |          FastAPI Backend           |
| (Vite, Tailwind, Lucide React)     |  <=====>  | (Python, PyTorch, CLIP, Scikit)    |
| - Photo Upload & Webcam Preview    |   HTTP    | - /stylist/recommend               |
| - Live Seasonal Palette & Swatches |           | - /stylist/demo-recommend          |
| - Coordinated Outfit Cards         |           | - /catalog/items                   |
| - Kaggle Dataset Explorer & Modal  |           | - /catalog/import-kaggle           |
+------------------------------------+           +------------------------------------+
                                                                    |
                                                                    v
                                                     +-------------------------------+
                                                     |    SQLite Database & Storage  |
                                                     |  fitsense.db (catalog_items)  |
                                                     |  uploads/person-photos        |
                                                     +-------------------------------+
```

---

## 🚀 Getting Started

### 1. Start the Backend
Navigate to the backend directory and run the FastAPI server:

```powershell
cd fitsense\backend
.\venv\Scripts\activate
uvicorn app.main:app --reload --port 8000
```
Backend will be available at: `http://localhost:8000`  
Interactive API docs: `http://localhost:8000/docs`

### 2. Start the Frontend
In a separate terminal, start the Vite development server:

```powershell
cd fitsense\frontend
npm run dev
```
Open your browser at: `http://localhost:5173`

---

## 📦 Integrating Kaggle's Fashion Product Images Dataset

1. Download the dataset from Kaggle:
   - [Fashion Product Images (Small)](https://www.kaggle.com/datasets/paramaggarwal/fashion-product-images-small)
2. In the FitSense web application, click the **"Dataset Catalog"** tab in the top navigation.
3. Click **"Import Kaggle Dataset"**.
4. Enter the local path to your extracted `styles.csv` (e.g. `D:\datasets\fashion\styles.csv`) and click **"Start Import"**.
5. Alternatively, run the helper script:
   ```bash
   python fitsense/scripts/download_kaggle_dataset.py
   ```

---

## 📡 API Reference

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/stylist/recommend` | Uploads person photo, computes color season, returns coordinated dataset outfits |
| `POST` | `/stylist/demo-recommend` | Instant test with predefined color profiles (Warm Autumn, Cool Winter, etc.) |
| `GET` | `/catalog/items` | Queries dataset items with category, gender, usage, and pagination |
| `POST` | `/catalog/import-kaggle` | Imports items from Kaggle `styles.csv` (optional `replace_existing: true` to wipe catalog first) |
| `POST` | `/catalog/clear` | Removes all catalog items (`{"confirm": true}`) |
| `POST` | `/catalog/seed` | Seeds demo catalog if empty; `?force=true` replaces catalog with demo items |
