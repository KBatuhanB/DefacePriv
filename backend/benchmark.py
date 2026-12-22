"""Usage:
    python benchmark.py
    python benchmark.py --dataset ../data/benchmark
"""

import argparse
import csv
import json
import time
from pathlib import Path

import cv2
import numpy as np

from face import detect_faces

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATASET_DIR = ROOT / "data" / "benchmark"
RESULTS_DIR = ROOT / "benchmarks" / "results"
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def adjust_brightness(image: np.ndarray, factor: float) -> np.ndarray:
    return np.clip(image.astype(np.float32) * factor, 0, 255).astype(np.uint8)


def rotate_image(image: np.ndarray, angle: float) -> np.ndarray:
    h, w = image.shape[:2]
    center = (w / 2.0, h / 2.0)
    matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
    return cv2.warpAffine(image, matrix, (w, h), borderMode=cv2.BORDER_REFLECT)


def scale_resolution(image: np.ndarray, scale: float) -> np.ndarray:
    h, w = image.shape[:2]
    new_w = max(32, int(w * scale))
    new_h = max(32, int(h * scale))
    return cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)


SCENARIOS = {
    "baseline": ("baseline", lambda img: img),
    "lighting_dark": ("lighting", lambda img: adjust_brightness(img, 0.4)),
    "lighting_bright": ("lighting", lambda img: adjust_brightness(img, 1.6)),
    "angle_15deg": ("angle", lambda img: rotate_image(img, 15.0)),
    "angle_30deg": ("angle", lambda img: rotate_image(img, 30.0)),
    "resolution_50pct": ("resolution", lambda img: scale_resolution(img, 0.5)),
    "resolution_25pct": ("resolution", lambda img: scale_resolution(img, 0.25)),
}


def run(dataset_dir: Path = DEFAULT_DATASET_DIR) -> None:
    if not dataset_dir.exists():
        dataset_dir.mkdir(parents=True, exist_ok=True)
        print(
            f"Dataset folder created at {dataset_dir}. "
            "Place WIDER FACE or test images there and re-run."
        )
        return

    image_paths = sorted(
        p for p in dataset_dir.rglob("*") if p.suffix.lower() in IMAGE_EXT
    )
    if not image_paths:
        print(f"No images found in {dataset_dir}.")
        return

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    # Warm up model download/load before timing
    sample = cv2.imread(str(image_paths[0]))
    if sample is not None:
        detect_faces(sample)

    detail_rows: list[dict] = []
    summary_scenarios: dict[str, dict] = {}

    for scenario_name, (category, transform) in SCENARIOS.items():
        total_faces = 0
        images_with_faces = 0
        total_time_ms = 0.0
        scores: list[float] = []
        valid_images = 0

        for img_path in image_paths:
            image = cv2.imread(str(img_path))
            if image is None:
                continue

            valid_images += 1
            transformed = transform(image)

            start = time.perf_counter()
            faces = detect_faces(transformed)
            elapsed_ms = (time.perf_counter() - start) * 1000.0

            face_count = len(faces)
            avg_score = float(np.mean([f.score for f in faces])) if faces else 0.0

            total_faces += face_count
            if face_count > 0:
                images_with_faces += 1
            total_time_ms += elapsed_ms
            scores.extend(f.score for f in faces)

            detail_rows.append(
                {
                    "image": img_path.name,
                    "scenario": scenario_name,
                    "category": category,
                    "faces_detected": face_count,
                    "avg_score": round(avg_score, 4),
                    "latency_ms": round(elapsed_ms, 2),
                }
            )

        if valid_images == 0:
            continue

        summary_scenarios[scenario_name] = {
            "category": category,
            "images_tested": valid_images,
            "total_faces_detected": total_faces,
            "detection_rate": round(images_with_faces / valid_images, 4),
            "avg_score": round(float(np.mean(scores)), 4) if scores else 0.0,
            "avg_latency_ms": round(total_time_ms / valid_images, 2),
        }

    baseline_faces = summary_scenarios.get("baseline", {}).get("total_faces_detected", 0)
    for stats in summary_scenarios.values():
        if baseline_faces > 0:
            stats["retention_vs_baseline"] = round(
                stats["total_faces_detected"] / baseline_faces, 4
            )
        else:
            stats["retention_vs_baseline"] = 0.0

    summary_payload = {
        "model": "YuNet (face_detection_yunet_2023mar.onnx)",
        "dataset_dir": str(dataset_dir),
        "total_images": len(image_paths),
        "scenarios": summary_scenarios,
    }

    json_path = RESULTS_DIR / "summary.json"
    json_path.write_text(json.dumps(summary_payload, indent=2), encoding="utf-8")

    csv_path = RESULTS_DIR / "details.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "image",
                "scenario",
                "category",
                "faces_detected",
                "avg_score",
                "latency_ms",
            ],
        )
        writer.writeheader()
        writer.writerows(detail_rows)

    print(f"Benchmark completed on {len(image_paths)} images.")
    print(f"Summary saved to: {json_path}")
    print(f"Details saved to: {csv_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run DefacePriv face detection benchmark.")
    parser.add_argument(
        "--dataset",
        type=Path,
        default=DEFAULT_DATASET_DIR,
        help="Path to directory containing test images (e.g., WIDER FACE subset).",
    )
    args = parser.parse_args()
    run(args.dataset)