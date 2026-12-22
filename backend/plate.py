"""Kişi 2 — YOLOv8-ALPR plaka tespiti."""

from pathlib import Path
from urllib.request import urlretrieve
import torch
from ultralytics import YOLO

from common import Detection, Image

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "models" / "plate.pt"
MODEL_URL = "https://huggingface.co/joker5914/yolov8n-license-plate/resolve/main/best.pt"

_model = None


def detect_plates(image: Image) -> list[Detection]:
    model = _load_model()
    model.to(torch.device("cuda:0" if torch.cuda.is_available() else "cpu"))
    # verbose=False: konsolu her karede doldurmasın
    results = model.predict(image, verbose=False)
    boxes: list[Detection] = []
    h, w = image.shape[:2]

    if not results or results[0].boxes is None:
        return boxes

    for item in results[0].boxes:
        x1, y1, x2, y2 = item.xyxy[0].tolist()
        score = float(item.conf[0])
        x = int(max(0, x1))
        y = int(max(0, y1))
        bw = int(min(w, x2) - x)
        bh = int(min(h, y2) - y)
        if bw <= 1 or bh <= 1:
            continue
        boxes.append(Detection(x=x, y=y, w=bw, h=bh, score=score, label="plate"))

    return boxes


def _load_model() -> YOLO:
    global _model
    if _model is not None:
        return _model

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not MODEL_PATH.exists():
        # İlk çalıştırmada hazır YOLOv8 plaka ağırlığını indir
        print("Plaka modeli indiriliyor...")
        urlretrieve(MODEL_URL, MODEL_PATH)

    _model = YOLO(str(MODEL_PATH))
    return _model
