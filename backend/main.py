"""FastAPI server. Run from the backend folder: uvicorn main:app --reload"""

import threading
import uuid
from pathlib import Path
import json
import cv2
import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from common import FilterParams
from face import detect_faces
from pipeline import process_image, process_video
from tracking import FaceTracker

ROOT = Path(__file__).resolve().parent.parent
UPLOAD_DIR = ROOT / "data" / "uploads"
OUTPUT_DIR = ROOT / "data" / "outputs"
BENCHMARK_FILE = ROOT / "benchmarks" / "results" / "summary.json"
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
VIDEO_EXT = {".mp4", ".avi", ".mov", ".mkv", ".webm"}

app = FastAPI(title="DefacePriv")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Jobs are stored in memory. There is no database.
jobs: dict[str, dict] = {}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/modules")
def modules() -> dict:
    # Check whether face detection and tracking can run, so the interface can show their status.
    dummy = np.zeros((48, 48, 3), dtype=np.uint8)
    face_ready = True
    track_ready = True
    try:
        detect_faces(dummy)
    except NotImplementedError:
        face_ready = False
    except Exception:
        face_ready = True
    try:
        FaceTracker().update(dummy, [])
    except NotImplementedError:
        track_ready = False
    except Exception:
        track_ready = True
    return {
        "face": face_ready,
        "tracking": track_ready,
        "plate": True,
        "filters": True,
        "benchmark": BENCHMARK_FILE.exists(),
    }


@app.post("/jobs")
async def create_job(
    file: UploadFile = File(...),
    method: str = Form("gaussian"),
    strength: int = Form(15),
):
    if method not in ("gaussian", "mosaic", "anisotropic"):
        raise HTTPException(400, "Invalid filter.")

    strength = max(1, min(40, int(strength)))
    suffix = Path(file.filename or "upload.bin").suffix.lower()
    if suffix not in IMAGE_EXT | VIDEO_EXT:
        raise HTTPException(400, "Supported files: image or video.")

    job_id = uuid.uuid4().hex[:10]
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    src = UPLOAD_DIR / f"{job_id}{suffix}"
    src.write_bytes(await file.read())

    jobs[job_id] = {
        "status": "queued",
        "progress": 0,
        "kind": "video" if suffix in VIDEO_EXT else "image",
        "filename": file.filename or src.name,
        "method": method,
        "strength": strength,
        "preview": None,
        "original": None,
        "output": None,
        "error": None,
        "face_count": 0,
        "plate_count": 0,
        "face_ready": False,
        "track_ready": False,
        "detections": [],
        "frames": 0,
    }

    params = FilterParams(method=method, strength=strength)
    thread = threading.Thread(target=_run_job, args=(job_id, src, params), daemon=True)
    thread.start()
    return {"job_id": job_id}


@app.get("/jobs/{job_id}")
def job_status(job_id: str):
    job = jobs.get(job_id)
    if job is None:
        raise HTTPException(404, "Job not found.")
    return {
        "status": job["status"],
        "progress": job["progress"],
        "kind": job["kind"],
        "filename": job["filename"],
        "method": job["method"],
        "strength": job["strength"],
        "error": job["error"],
        "face_count": job["face_count"],
        "plate_count": job["plate_count"],
        "face_ready": job["face_ready"],
        "track_ready": job["track_ready"],
        "detections": job["detections"],
        "frames": job["frames"],
        "has_preview": bool(job.get("preview")),
        "has_original": bool(job.get("original")),
    }


@app.get("/jobs/{job_id}/preview")
def job_preview(job_id: str):
    job = _require_job(job_id)
    preview = job.get("preview")
    if not preview or not Path(preview).exists():
        raise HTTPException(404, "Preview is not ready yet.")
    return FileResponse(preview, media_type="image/jpeg")


@app.get("/jobs/{job_id}/original")
def job_original(job_id: str):
    job = _require_job(job_id)
    original = job.get("original")
    if not original or not Path(original).exists():
        raise HTTPException(404, "Original preview is not ready yet.")
    return FileResponse(original, media_type="image/jpeg")


@app.get("/jobs/{job_id}/download")
def job_download(job_id: str):
    job = _require_job(job_id)
    output = job.get("output")
    if job["status"] != "done" or not output or not Path(output).exists():
        raise HTTPException(404, "Output is not ready yet.")
    return FileResponse(output, filename=Path(output).name)

@app.get("/benchmark")
def get_benchmark():
    if not BENCHMARK_FILE.exists():
        raise HTTPException(404, "Benchmark results not found.")
    return json.loads(BENCHMARK_FILE.read_text(encoding="utf-8"))


@app.get("/jobs/{job_id}/video")
def job_video(job_id: str):
    job = _require_job(job_id)
    output = job.get("output")
    if job["status"] != "done" or job["kind"] != "video" or not output or not Path(output).exists():
        raise HTTPException(404, "Video is not ready yet.")
    return FileResponse(output, media_type="video/mp4")

def _require_job(job_id: str) -> dict:
    job = jobs.get(job_id)
    if job is None:
        raise HTTPException(404, "Job not found.")
    return job


def _save_original(job_id: str, src: Path, kind: str) -> Path:
    original = OUTPUT_DIR / f"{job_id}_original.jpg"
    if kind == "image":
        image = cv2.imread(str(src))
        if image is not None:
            cv2.imwrite(str(original), image)
    else:
        cap = cv2.VideoCapture(str(src))
        ok, frame = cap.read()
        cap.release()
        if ok:
            cv2.imwrite(str(original), frame)
    return original


def _run_job(job_id: str, src: Path, params: FilterParams) -> None:
    job = jobs[job_id]
    job["status"] = "running"

    try:
        original = _save_original(job_id, src, job["kind"])
        if original.exists():
            job["original"] = str(original)

        if job["kind"] == "image":
            image = cv2.imread(str(src))
            if image is None:
                raise RuntimeError("Could not read the image.")
            result, meta = process_image(image, params)
            out = OUTPUT_DIR / f"{job_id}.jpg"
            preview = OUTPUT_DIR / f"{job_id}_preview.jpg"
            cv2.imwrite(str(out), result)
            cv2.imwrite(str(preview), result)
            job["output"] = str(out)
            job["preview"] = str(preview)
            job["progress"] = 100
            job.update(meta)
        else:
            out = OUTPUT_DIR / f"{job_id}.mp4"
            preview = OUTPUT_DIR / f"{job_id}_preview.jpg"

            def on_frame(frame, index, total):
                if index == 1 or index % 15 == 0 or (total > 0 and index >= total):
                    cv2.imwrite(str(preview), frame)
                    job["preview"] = str(preview)
                if total > 0:
                    job["progress"] = min(99, int(index * 100 / total))

            meta = process_video(src, out, params, on_frame=on_frame)
            job["output"] = str(out)
            job["preview"] = str(preview)
            job["progress"] = 100
            job.update(meta)

        job["status"] = "done"
    except Exception as exc:
        job["status"] = "error"
        job["error"] = str(exc)
