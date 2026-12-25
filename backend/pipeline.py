"""Join face detection, plate detection, tracking and filtering.

Image: detect_faces + detect_plates -> apply_filters
Video: track faces and plates across frames -> apply_filters
"""

from pathlib import Path

import cv2

from common import Detection, FilterParams, Image
from face import detect_faces
from filters import apply_filters
from plate import detect_plates
from tracking import FaceTracker


def process_image(image: Image, params: FilterParams) -> tuple[Image, dict]:
    faces, face_ready = _safe_faces(image)
    plates = detect_plates(image)
    result = apply_filters(image, faces + plates, params)
    return result, _meta(faces, plates, face_ready, track_ready=False)


def process_video(src: Path, dst: Path, params: FilterParams, on_frame=None) -> dict:
    cap = cv2.VideoCapture(str(src))
    if not cap.isOpened():
        raise RuntimeError("Could not open the video.")

    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    # The MP4 writer can drop a row or column when the size is odd.
    width -= width % 2
    height -= height % 2
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)

    dst.parent.mkdir(parents=True, exist_ok=True)
    writer = _create_writer(dst, fps, width, height)

    tracker = FaceTracker(max_missed=8, iou_threshold=0.3, pad_ratio=0.0)
    plate_tracker = FaceTracker(max_missed=10, iou_threshold=0.2, pad_ratio=0.15)
    index = 0
    face_ready = True
    track_ready = True
    max_faces = 0
    max_plates = 0
    last_faces: list[Detection] = []
    last_plates: list[Detection] = []

    while True:
        ok, frame = cap.read()
        if not ok:
            break

        frame = frame[:height, :width]
        faces, face_ready, track_ready = _safe_track(tracker, frame)
        raw_plates = detect_plates(frame)
        plates = plate_tracker.update(frame, raw_plates)
        result = apply_filters(frame, faces + plates, params)
        writer.write(result)

        max_faces = max(max_faces, len(faces))
        max_plates = max(max_plates, len(plates))
        last_faces, last_plates = faces, plates

        index += 1
        if on_frame is not None:
            on_frame(result, index, total)

    cap.release()
    writer.release()

    meta = _meta(last_faces, last_plates, face_ready, track_ready)
    meta["face_count"] = max_faces
    meta["plate_count"] = max_plates
    meta["frames"] = index
    return meta


def _safe_faces(image: Image) -> tuple[list[Detection], bool]:
    # If face detection is missing, keep an empty face list so plates are still hidden.
    try:
        return detect_faces(image), True
    except NotImplementedError:
        return [], False

def _create_writer(dst: Path, fps: float, width: int, height: int) -> cv2.VideoWriter:
    # Try browser-compatible H.264 codecs first, fall back to mp4v
    for codec in ("avc1", "H264", "mp4v"):
        writer = cv2.VideoWriter(
            str(dst),
            cv2.VideoWriter_fourcc(*codec),
            fps,
            (width, height),
        )
        if writer.isOpened():
            return writer
    raise RuntimeError("Could not initialize video writer.")

def _safe_track(tracker: FaceTracker, frame: Image) -> tuple[list[Detection], bool, bool]:
    faces, face_ready = _safe_faces(frame)
    try:
        return tracker.update(frame, faces), face_ready, True
    except NotImplementedError:
        return faces, face_ready, False


def _meta(
    faces: list[Detection],
    plates: list[Detection],
    face_ready: bool,
    track_ready: bool,
) -> dict:
    boxes = [_box_dict(b) for b in faces + plates]
    return {
        "face_count": len(faces),
        "plate_count": len(plates),
        "face_ready": face_ready,
        "track_ready": track_ready,
        "detections": boxes,
    }


def _box_dict(box: Detection) -> dict:
    return {
        "x": box.x,
        "y": box.y,
        "w": box.w,
        "h": box.h,
        "score": round(float(box.score), 3),
        "label": box.label,
    }
