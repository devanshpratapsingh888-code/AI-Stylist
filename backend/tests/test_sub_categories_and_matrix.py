import os
import re
import sqlite3
import sys
import tempfile
import unittest
from contextlib import contextmanager

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FRONTEND_OCCASIONS = os.path.abspath(
    os.path.join(BACKEND_DIR, "..", "frontend", "src", "data", "occasions.js")
)
sys.path.insert(0, BACKEND_DIR)

from app.models.stylist import PersonAnalysisResult
from app.services import catalog_service, stylist_engine
from app.services.person_analysis_service import SEASON_PALETTES
from app.services.sub_categories import CANONICAL_SUB_CATEGORIES, normalise_sub_category


def load_frontend_occasion_ids():
    with open(FRONTEND_OCCASIONS, "r", encoding="utf-8") as f:
        text = f.read()
    # Matches top-level occasion id: '...' entries in OCCASIONS
    return re.findall(r"id:\s*'([^']+)'", text)


class TestSubCategoriesAndMatrix(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp_dir.name, "test_fitsense.db")

        @contextmanager
        def _test_get_db():
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            try:
                yield conn
            finally:
                conn.close()

        # Create schema on temp DB
        with _test_get_db() as conn:
            conn.execute(
                """
                CREATE TABLE catalog_items (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    gender TEXT DEFAULT 'Unisex',
                    category TEXT NOT NULL,
                    sub_category TEXT,
                    color TEXT NOT NULL,
                    palette_family TEXT,
                    season TEXT DEFAULT 'All-Season',
                    usage TEXT DEFAULT 'Casual',
                    image_url TEXT NOT NULL,
                    price TEXT DEFAULT '$49',
                    embedding TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE app_settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """
            )
            conn.commit()

        self._orig_catalog_get_db = catalog_service.get_db
        self._orig_engine_get_db = stylist_engine.get_db
        catalog_service.get_db = _test_get_db
        stylist_engine.get_db = _test_get_db

    def tearDown(self):
        catalog_service.get_db = self._orig_catalog_get_db
        stylist_engine.get_db = self._orig_engine_get_db
        self.tmp_dir.cleanup()

    def test_normalise_sub_category_synonyms(self):
        cases = [
            ("Shirt", "top", "shirts"),
            ("Shirts", "top", "shirts"),
            ("T-Shirt", "top", "tshirts"),
            ("Tshirts", "top", "tshirts"),
            ("Sneakers", "shoes", "casual shoes"),
            ("Casual Shoes", "shoes", "casual shoes"),
            ("Oxfords", "shoes", "formal shoes"),
            ("Loafers", "shoes", "formal shoes"),
            ("Blazer", "outerwear", "blazers"),
            ("Chinos", "bottom", "trousers"),
            ("Cargo", "bottom", "trousers"),
            ("Pants", "bottom", "trousers"),
            ("Midi Dress", "dress", "dresses"),
            ("Knitwear", "top", "tops"),
            ("Knitwear", "outerwear", "sweaters"),
        ]
        for raw, cat, expected in cases:
            norm = normalise_sub_category(raw, cat)
            self.assertEqual(norm, expected, f"{raw}/{cat} -> {norm}")
            self.assertIn(norm, CANONICAL_SUB_CATEGORIES)

    def test_migration_preserves_imported_rows(self):
        with catalog_service.get_db() as db:
            db.execute(
                """
                INSERT INTO catalog_items (id, name, gender, category, sub_category, color, usage, image_url)
                VALUES ('kg_999', 'Imported Tee', 'Men', 'top', 'T-Shirt', 'blue', 'Casual', '/catalog/image/999.jpg')
                """
            )
            db.execute(
                """
                INSERT INTO catalog_items (id, name, gender, category, sub_category, color, usage, image_url)
                VALUES ('m_top_01', 'Seed Shirt', 'Men', 'top', 'Shirt', 'white', 'Casual', '/x.jpg')
                """
            )
            db.commit()

        updated = catalog_service.normalise_existing_catalog_sub_categories()
        self.assertEqual(updated, 2)

        with catalog_service.get_db() as db:
            rows = {r["id"]: r["sub_category"] for r in db.execute("SELECT id, sub_category FROM catalog_items")}
        self.assertEqual(rows["kg_999"], "tshirts")
        self.assertEqual(rows["m_top_01"], "shirts")

    def test_seed_catalog_matrix_all_genders_seasons_occasions(self):
        catalog_service.restore_seed_catalog()

        occasions = load_frontend_occasion_ids()
        self.assertEqual(len(occasions), 6)

        seasons = ["Warm Autumn", "Warm Spring", "Cool Summer", "Cool Winter"]
        genders = ["Men", "Women"]

        failures = []
        passed = 0

        for gender in genders:
            for season in seasons:
                sdata = SEASON_PALETTES[season]
                analysis = PersonAnalysisResult(
                    skin_hex="#d8a27b",
                    skin_rgb=[216, 162, 123],
                    undertone="Warm" if "Warm" in season else "Cool",
                    season_type=season,
                    season_description=sdata["description"],
                    flattering_colors=sdata["flattering"],
                    avoid_colors=sdata["avoid"],
                    detected_gender=gender,
                    confidence=0.95,
                    silhouette_notes=sdata["description"],
                )
                for occ in occasions:
                    outfit, _ = stylist_engine.generate_single_outfit(analysis, occ, gender)
                    has_full = (
                        outfit is not None
                        and not outfit.missing_slots
                        and outfit.shoes is not None
                        and ((outfit.top is not None and outfit.bottom is not None) or outfit.dress is not None)
                    )
                    if has_full:
                        passed += 1
                    else:
                        missing = outfit.missing_slots if outfit else ["all"]
                        failures.append((occ, gender, season, missing))

        print(f"\nMatrix result: {passed}/{len(genders)*len(seasons)*len(occasions)} combinations produced full outfits.")
        if failures:
            print("Failed combinations:")
            for occ, gender, season, missing in failures:
                print(f"  - occasion={occ}, gender={gender}, season={season}, missing_slots={missing}")

        self.assertEqual(failures, [], f"Incomplete outfits for: {failures}")


if __name__ == "__main__":
    unittest.main()
