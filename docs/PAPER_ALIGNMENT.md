# Photo-Driven AI Stylist — Verified System & Paper Alignment

This document aligns the methodology and evaluation claims of the paper *"Photo-Driven AI Stylist"* with the actual FitSense codebase so every architectural component, equation, dataset, and reported result matches a reproducible run.

---

## 1. Summary of Required Paper Revisions

| Previous Paper Claim | Verified Codebase Implementation | Recommended Paper Wording |
|---|---|---|
| **YOLOv8n person cropping** | Fixed center-upper crop (`y: 10%–75%`, `x: 15%–85%`) + CLIP zero-shot person-presence check ([`person_analysis_service.py`](../backend/app/services/person_analysis_service.py)) | *"Upper-center portrait region sampling with CLIP ViT-B/32 zero-shot person-presence validation and luminance/exposure checks."* |
| **CLIP ViT-B/32** | `openai/clip-vit-base-patch32` used for wardrobe embeddings, zero-shot garment tagging, and person presentation/presence ([`ml_pipeline.py`](../backend/app/services/ml_pipeline.py)) | Keep **CLIP ViT-B/32** for wardrobe item representation, zero-shot tagging, and portrait validation. |
| **FAISS retrieval** | SQLite queries + in-memory Python dot-product / rule-based filtering ([`recommend_router.py`](../backend/app/routers/recommend_router.py), [`stylist_engine.py`](../backend/app/services/stylist_engine.py)) | *"SQLite-backed candidate filtering with exact normalized cosine similarity in Python."* |
| **MLP compatibility reranker** | Heuristic weighted sum `0.7 · embedding_score + 0.3 · color_score` + feedback offset (`[-0.15, +0.15]`) for wardrobe pairing; rule-based pairwise harmony scoring for catalog outfits | *"Hybrid cosine-similarity and rule-based color-harmony scoring with lightweight feedback adjustment."* |
| **DeepFashion2 + Polyvore** | Curated 44-item `SEED_CATALOG` + Kaggle Fashion Product Images (`styles.csv`) importer ([`catalog_service.py`](../backend/app/services/catalog_service.py)) | *"Curated 44-item seed catalog and Kaggle Fashion Product Images (`styles.csv`) integration."* |

---

## 2. Implemented Pipeline & Equations

1. **Portrait Validation & Skin Extraction** ([`person_analysis_service.py`](../backend/app/services/person_analysis_service.py)):
   - Rejects underexposed (`mean_luma < 38`), overexposed (`mean_luma > 242` or `> 65%` pixels `> 245`), or non-person images (CLIP zero-shot check).
   - Extracts skin pixels using YCbCr chrominance bounds (`Cb ∈ [77, 134]`, `Cr ∈ [130, 175]`) and `R ≥ G, R ≥ B`, then selects the median-luminance cluster from 3-cluster K-Means.
   - Converts the dominant sRGB color to CIELAB (D65) and classifies undertone via hue angle $\theta = \operatorname{atan2}(b^*, a^*)$:
     - Cool: $\theta < 45.0^\circ$
     - Neutral: $45.0^\circ \le \theta \le 56.0^\circ$
     - Warm: $\theta > 56.0^\circ$
   - Maps lightness $L^* \ge 62.0$ to Spring/Summer and $L^* < 62.0$ to Autumn/Winter.

2. **Catalog Outfit Curation** ([`stylist_engine.py`](../backend/app/services/stylist_engine.py)):
   - Filters strictly in order: gender (`Men` / `Women`) → occasion (`_matches_occasion` using canonical `normalise_sub_category()`) → slot (`top`, `bottom`, `dress`, `shoes`, `outerwear`) → avoid-color exclusion (`AVOID_COLOR_KEYWORDS`) → palette fit (`_palette_score`).
   - Ranks candidate combinations by `_pair_harmony_score()` and returns one best outfit (`top + bottom + footwear` or `dress + footwear`, plus `outerwear` for formal/evening/streetwear occasions).

3. **Wardrobe Pairing** ([`ml_pipeline.py`](../backend/app/services/ml_pipeline.py), [`recommend_router.py`](../backend/app/routers/recommend_router.py)):
   - Generates 512-D L2-normalized CLIP `ViT-B/32` embeddings and K-Means dominant color.
   - Scores candidate pairs using:
     $$S(a, b) = \operatorname{clamp}\big(0.7 \cdot \frac{\langle e_a, e_b \rangle + 1}{2} + 0.3 \cdot C(c_a, c_b) + \Delta_{\text{feedback}},\, 0,\, 1\big)$$

---

## 3. Verified Checks (Reproducible in Repository)

- **Backend unit & matrix suite** (`python -m unittest discover -s fitsense/backend/tests -v`):
  - `12/12` tests pass (`0.484s`):
    - Sub-category normalization & in-place DB migration preserving `kg_*` rows.
    - Full-outfit coverage across `48/48` combinations (`2 genders × 4 seasons × 6 occasions`) on `SEED_CATALOG`.
    - CIELAB reachability for `Warm`, `Cool`, and `Neutral` undertones and all 4 seasons.
    - Kaggle CSV import validation and transactional rollback on missing path, empty CSV, missing columns, and mid-insert errors.
- **Labelled portrait evaluation**:
  - Use [`scripts/evaluate_undertone.py`](../scripts/evaluate_undertone.py) on a user-supplied labelled photo folder to generate a real confusion matrix before reporting any portrait classification accuracy in the paper.
