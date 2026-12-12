import os
import sys
import tempfile
import unittest
import numpy as np
from PIL import Image

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPTS_DIR = os.path.abspath(os.path.join(BACKEND_DIR, "..", "scripts"))
sys.path.insert(0, BACKEND_DIR)
sys.path.insert(0, SCRIPTS_DIR)

from app.services.person_analysis_service import (
    COOL_HUE_MAX_DEG,
    LIGHT_SEASON_L_THRESHOLD,
    WARM_HUE_MIN_DEG,
    determine_seasonal_profile,
    extract_skin_pixels,
    rgb_to_lab,
)
import evaluate_undertone


def make_skin_patch_image(rgb_tuple, size=(120, 120)) -> Image.Image:
    arr = np.zeros((size[1], size[0], 3), dtype=np.uint8)
    arr[:, :] = rgb_tuple
    return Image.fromarray(arr, mode="RGB")


class TestPersonAnalysisCIELAB(unittest.TestCase):
    def test_all_undertones_and_all_four_seasons_reachable_direct(self):
        samples = [
            # (RGB, expected_undertone, expected_season)
            ((235, 198, 152), "Warm", "Warm Spring"),
            ((155, 112, 72), "Warm", "Warm Autumn"),
            ((235, 196, 198), "Cool", "Cool Summer"),
            ((135, 96, 98), "Cool", "Cool Winter"),
            ((222, 185, 170), "Neutral", None),
        ]

        seen_undertones = set()
        seen_seasons = set()

        for rgb, exp_undertone, exp_season in samples:
            undertone, season, conf = determine_seasonal_profile(np.array(rgb))
            self.assertEqual(undertone, exp_undertone, f"RGB {rgb}: expected {exp_undertone}, got {undertone}")
            if exp_season:
                self.assertEqual(season, exp_season, f"RGB {rgb}: expected {exp_season}, got {season}")
            self.assertGreaterEqual(conf, 0.60)
            self.assertLessEqual(conf, 0.95)
            seen_undertones.add(undertone)
            seen_seasons.add(season)

        self.assertEqual(seen_undertones, {"Warm", "Cool", "Neutral"})
        self.assertEqual(
            seen_seasons,
            {"Warm Spring", "Warm Autumn", "Cool Summer", "Cool Winter"},
        )

    def test_skin_mask_does_not_exclude_cool_and_neutral_tones(self):
        patch_cases = [
            ((235, 198, 152), "Warm", "Warm Spring"),
            ((155, 112, 72), "Warm", "Warm Autumn"),
            ((235, 196, 198), "Cool", "Cool Summer"),
            ((135, 96, 98), "Cool", "Cool Winter"),
            ((222, 185, 170), "Neutral", None),
        ]

        seen_seasons = set()
        seen_undertones = set()
        for rgb_tuple, exp_undertone, exp_season in patch_cases:
            img = make_skin_patch_image(rgb_tuple)
            extracted_rgb, hex_code = extract_skin_pixels(img)
            self.assertTrue(hex_code.startswith("#") and len(hex_code) == 7)

            undertone, season, _ = determine_seasonal_profile(extracted_rgb)
            self.assertEqual(undertone, exp_undertone)
            if exp_season:
                self.assertEqual(season, exp_season)
            seen_undertones.add(undertone)
            seen_seasons.add(season)

        self.assertEqual(seen_undertones, {"Warm", "Cool", "Neutral"})
        self.assertEqual(
            seen_seasons,
            {"Warm Spring", "Warm Autumn", "Cool Summer", "Cool Winter"},
        )

    def test_evaluate_script_confusion_matrix(self):
        with tempfile.TemporaryDirectory() as tmp:
            for label, rgb in [("warm", (235, 198, 152)), ("cool", (235, 196, 198)), ("neutral", (222, 185, 170))]:
                sub = os.path.join(tmp, label)
                os.makedirs(sub, exist_ok=True)
                make_skin_patch_image(rgb).save(os.path.join(sub, "sample.jpg"))

            res = evaluate_undertone.evaluate_folder(tmp, mode="undertone")
            self.assertEqual(res["total"], 3)
            self.assertEqual(res["errors"], [])
            self.assertEqual(res["matrix"]["Warm"]["Warm"], 1)
            self.assertEqual(res["matrix"]["Cool"]["Cool"], 1)
            self.assertEqual(res["matrix"]["Neutral"]["Neutral"], 1)

    def test_named_constants_sanity(self):
        self.assertLess(COOL_HUE_MAX_DEG, WARM_HUE_MIN_DEG)
        l_light, _, _ = rgb_to_lab(np.array([235, 196, 198]))
        l_dark, _, _ = rgb_to_lab(np.array([135, 96, 98]))
        self.assertGreater(l_light, LIGHT_SEASON_L_THRESHOLD)
        self.assertLess(l_dark, LIGHT_SEASON_L_THRESHOLD)


if __name__ == "__main__":
    unittest.main()
