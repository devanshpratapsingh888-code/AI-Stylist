"""
Evaluate FitSense CIELAB undertone/season heuristics on a folder of labelled photos.

Note: The undertone and seasonal classifier in person_analysis_service.py is a
deterministic CIELAB colour-space heuristic, not a trained skin-tone model.
Lighting, white balance, and camera colour profiles affect predictions.

Supported folder layouts:
  1. Subfolders per label:
       <dir>/warm/*.jpg, <dir>/cool/*.jpg, <dir>/neutral/*.jpg
     (or season names like "Warm Autumn", "Cool Summer", etc.)
  2. CSV manifest:
       python evaluate_undertone.py --dir <images_dir> --csv <labels.csv>
     where labels.csv has columns: filename,label
"""

import argparse
import csv
import os
import sys
from collections import Counter, defaultdict
from typing import Dict, List, Tuple
from PIL import Image

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.insert(0, BACKEND_DIR)

from app.services.person_analysis_service import (
    determine_seasonal_profile,
    extract_skin_pixels,
)

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def collect_samples(root_dir: str, csv_path: str = None) -> List[Tuple[str, str]]:
    samples: List[Tuple[str, str]] = []
    if csv_path:
        with open(csv_path, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                fn = (row.get("filename") or "").strip()
                label = (row.get("label") or "").strip()
                if fn and label:
                    samples.append((os.path.join(root_dir, fn), label))
        return samples

    for entry in sorted(os.listdir(root_dir)):
        sub = os.path.join(root_dir, entry)
        if not os.path.isdir(sub):
            continue
        for fn in sorted(os.listdir(sub)):
            if os.path.splitext(fn)[1].lower() in IMAGE_EXTS:
                samples.append((os.path.join(sub, fn), entry))
    return samples


def evaluate_folder(root_dir: str, csv_path: str = None, mode: str = "undertone") -> Dict[str, object]:
    samples = collect_samples(root_dir, csv_path)
    matrix: Dict[str, Counter] = defaultdict(Counter)
    errors: List[Tuple[str, str]] = []

    for img_path, raw_label in samples:
        truth = raw_label.strip().title()
        try:
            with Image.open(img_path) as img:
                rgb, _ = extract_skin_pixels(img)
                undertone, season, _ = determine_seasonal_profile(rgb)
                pred = undertone if mode == "undertone" else season
                matrix[truth][pred] += 1
        except Exception as exc:
            errors.append((img_path, str(exc)))

    return {"total": len(samples), "matrix": matrix, "errors": errors}


def print_confusion_matrix(result: Dict[str, object]) -> None:
    matrix: Dict[str, Counter] = result["matrix"]
    errors: List[Tuple[str, str]] = result["errors"]
    labels = sorted(set(matrix.keys()) | {p for row in matrix.values() for p in row.keys()})

    print(f"Evaluated {result['total']} images ({len(errors)} skipped/failed).")
    if not labels:
        print("No valid predictions to display.")
        return

    col_w = max(12, max(len(l) for l in labels) + 2)
    header = "Truth \\ Pred".ljust(col_w) + "".join(l.rjust(col_w) for l in labels)
    print(header)
    print("-" * len(header))
    correct = 0
    evaluated = 0
    for truth in labels:
        row_str = truth.ljust(col_w)
        for pred in labels:
            cnt = matrix[truth][pred]
            evaluated += cnt
            if truth == pred:
                correct += cnt
            row_str += str(cnt).rjust(col_w)
        print(row_str)

    if evaluated > 0:
        print(f"\nObserved agreement on {evaluated} images: {correct}/{evaluated} ({correct / evaluated:.1%})")
    if errors:
        print("\nSkipped images:")
        for p, msg in errors[:10]:
            print(f"  - {p}: {msg}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate CIELAB undertone/season heuristics on labelled photos.")
    parser.add_argument("--dir", required=True, help="Root folder of labelled photos")
    parser.add_argument("--csv", default=None, help="Optional CSV manifest (filename,label)")
    parser.add_argument("--mode", choices=["undertone", "season"], default="undertone")
    args = parser.parse_args()

    res = evaluate_folder(args.dir, args.csv, args.mode)
    print_confusion_matrix(res)
