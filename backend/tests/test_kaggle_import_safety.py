import os
import sqlite3
import sys
import tempfile
import unittest
from contextlib import contextmanager

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BACKEND_DIR)

from app.services import catalog_service


class TestKaggleImportSafety(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp_dir.name, "test_import.db")
        self.img_dir = os.path.join(self.tmp_dir.name, "images")
        os.makedirs(self.img_dir, exist_ok=True)

        @contextmanager
        def _test_get_db():
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            try:
                yield conn
            finally:
                conn.close()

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
            conn.execute(
                """
                INSERT INTO catalog_items (id, name, gender, category, sub_category, color, usage, image_url)
                VALUES ('existing_1', 'Original Shirt', 'Men', 'top', 'shirts', 'blue', 'Casual', '/x.jpg')
                """
            )
            conn.execute(
                "INSERT INTO app_settings (key, value) VALUES ('dataset_images_dir', 'C:\\original\\images')"
            )
            conn.commit()

        self._orig_get_db = catalog_service.get_db
        catalog_service.get_db = _test_get_db

    def tearDown(self):
        catalog_service.get_db = self._orig_get_db
        self.tmp_dir.cleanup()

    def _snapshot(self):
        with catalog_service.get_db() as db:
            items = [dict(r) for r in db.execute("SELECT id, name FROM catalog_items ORDER BY id")]
            settings = {r["key"]: r["value"] for r in db.execute("SELECT key, value FROM app_settings")}
        return items, settings

    def test_wrong_csv_path_leaves_catalog_unchanged(self):
        with self.assertRaises(FileNotFoundError):
            catalog_service.import_kaggle_dataset(
                os.path.join(self.tmp_dir.name, "does_not_exist.csv"),
                self.img_dir,
                replace_existing=True,
            )
        items, settings = self._snapshot()
        self.assertEqual(items, [{"id": "existing_1", "name": "Original Shirt"}])
        self.assertEqual(settings["dataset_images_dir"], "C:\\original\\images")

    def test_empty_csv_leaves_catalog_unchanged(self):
        empty_csv = os.path.join(self.tmp_dir.name, "empty.csv")
        with open(empty_csv, "w", encoding="utf-8") as f:
            f.write("")

        with self.assertRaises(ValueError):
            catalog_service.import_kaggle_dataset(
                empty_csv,
                self.img_dir,
                replace_existing=True,
            )
        items, settings = self._snapshot()
        self.assertEqual(items, [{"id": "existing_1", "name": "Original Shirt"}])
        self.assertEqual(settings["dataset_images_dir"], "C:\\original\\images")

    def test_missing_columns_csv_leaves_catalog_unchanged(self):
        bad_csv = os.path.join(self.tmp_dir.name, "bad_cols.csv")
        with open(bad_csv, "w", encoding="utf-8") as f:
            f.write("id,gender,baseColour\n101,Men,Blue\n")

        with self.assertRaises(ValueError) as ctx:
            catalog_service.import_kaggle_dataset(
                bad_csv,
                self.img_dir,
                replace_existing=True,
            )
        self.assertIn("missing required columns", str(ctx.exception).lower())
        items, settings = self._snapshot()
        self.assertEqual(items, [{"id": "existing_1", "name": "Original Shirt"}])
        self.assertEqual(settings["dataset_images_dir"], "C:\\original\\images")

    def test_mid_insert_error_rolls_back_and_preserves_catalog(self):
        valid_csv = os.path.join(self.tmp_dir.name, "valid.csv")
        with open(valid_csv, "w", encoding="utf-8") as f:
            f.write(
                "id,gender,masterCategory,subCategory,articleType,baseColour,season,usage,productDisplayName\n"
                "101,Men,Apparel,Topwear,Shirts,Blue,Summer,Casual,Blue Cotton Shirt\n"
                "102,Men,Apparel,Topwear,Shirts,White,Summer,Casual,White Cotton Shirt\n"
            )
        for img_id in ("101", "102"):
            with open(os.path.join(self.img_dir, f"{img_id}.jpg"), "wb") as img_f:
                img_f.write(b"x" * 2048)

        # Trigger a mid-insert SQLite failure on the second row
        with catalog_service.get_db() as db:
            db.execute(
                """
                CREATE TRIGGER fail_on_102 BEFORE INSERT ON catalog_items
                WHEN NEW.id = 'kg_102'
                BEGIN
                    SELECT RAISE(ABORT, 'Simulated mid-insert failure');
                END;
                """
            )
            db.commit()

        with self.assertRaises(sqlite3.IntegrityError):
            catalog_service.import_kaggle_dataset(
                valid_csv,
                self.img_dir,
                replace_existing=True,
            )

        items, settings = self._snapshot()
        self.assertEqual(items, [{"id": "existing_1", "name": "Original Shirt"}])
        self.assertEqual(settings["dataset_images_dir"], "C:\\original\\images")

    def test_valid_import_updates_catalog_and_images_dir(self):
        valid_csv = os.path.join(self.tmp_dir.name, "valid.csv")
        with open(valid_csv, "w", encoding="utf-8") as f:
            f.write(
                "id,gender,masterCategory,subCategory,articleType,baseColour,season,usage,productDisplayName\n"
                "101,Men,Apparel,Topwear,Shirts,Blue,Summer,Casual,Blue Cotton Shirt\n"
            )
        with open(os.path.join(self.img_dir, "101.jpg"), "wb") as img_f:
            img_f.write(b"x" * 2048)

        res = catalog_service.import_kaggle_dataset(
            valid_csv,
            self.img_dir,
            replace_existing=True,
        )
        self.assertEqual(res["imported"], 1)
        self.assertEqual(res["removed_existing"], 1)
        items, settings = self._snapshot()
        self.assertEqual(items, [{"id": "kg_101", "name": "Blue Cotton Shirt"}])
        self.assertEqual(settings["dataset_images_dir"], self.img_dir)


if __name__ == "__main__":
    unittest.main()
