"""Person 1 — YuNet face detection."""

import threading
from pathlib import Path
from urllib.request import urlretrieve

import cv2

from common import Detection, Image

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "models" / "face_detection_yunet_2023mar.onnx"
MODEL_URL = (
    "https://github.com/opencv/opencv_zoo/raw/main/models/"
    "face_detection_yunet/face_detection_yunet_2023mar.onnx"
)
MAX_DETECT_SIDE = 1024

_detector: cv2.FaceDetectorYN | None = None
_lock = threading.Lock()


def detect_faces(
    image: Image,
    score_threshold: float = 0.6,
    nms_threshold: float = 0.3,
) -> list[Detection]:
    """Detect faces in a BGR image using OpenCV YuNet."""
    if image is None or image.size == 0:
        return []

    orig_h, orig_w = image.shape[:2]
    if orig_h < 16 or orig_w < 16:
        return []

    # Downscale high-res images so YuNet anchors can detect large close-up faces
    max_side = max(orig_h, orig_w)
    if max_side > MAX_DETECT_SIDE:
        scale = MAX_DETECT_SIDE / max_side
        det_w = int(round(orig_w * scale))
        det_h = int(round(orig_h * scale))
        det_img = cv2.resize(image, (det_w, det_h), interpolation=cv2.INTER_AREA)
    else:
        scale = 1.0
        det_w, det_h = orig_w, orig_h
        det_img = image

    detector = _load_detector(score_threshold, nms_threshold)

    with _lock:
        detector.setInputSize((det_w, det_h))
        _, raw_faces = detector.detect(det_img)

    if raw_faces is None or len(raw_faces) == 0:
        return []

    inv_scale = 1.0 / scale
    boxes: list[Detection] = []
    for face in raw_faces:
        x1, y1, bw, bh = face[:4]
        score = float(face[-1])

        x = int(max(0, round(x1 * inv_scale)))
        y = int(max(0, round(y1 * inv_scale)))
        clipped_w = int(min(orig_w - x, round(bw * inv_scale)))
        clipped_h = int(min(orig_h - y, round(bh * inv_scale)))

        if clipped_w <= 1 or clipped_h <= 1:
            continue

        boxes.append(
            Detection(
                x=x,
                y=y,
                w=clipped_w,
                h=clipped_h,
                score=score,
                label="face",
            )
        )

    return boxes


def _load_detector(score_threshold: float, nms_threshold: float) -> cv2.FaceDetectorYN:
    global _detector
    if _detector is not None:
        return _detector

    with _lock:
        if _detector is not None:
            return _detector

        MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
        if not MODEL_PATH.exists():
            print("Downloading YuNet face detection model...")
            urlretrieve(MODEL_URL, MODEL_PATH)

        _detector = cv2.FaceDetectorYN.create(
            model=str(MODEL_PATH),
            config="",
            input_size=(320, 320),
            score_threshold=score_threshold,
            nms_threshold=nms_threshold,
            top_k=5000,
        )
        return _detector