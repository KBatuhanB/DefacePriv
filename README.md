# DefacePriv

Face and license plate anonymization for images and videos.

## How to run

You need **Python 3.11** and **Node.js 18 or newer**. The first run needs internet, because the face and plate models are downloaded automatically.

Open **two terminals** in the project folder.

**Terminal 1 — server**

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

Wait until you see `Uvicorn running on http://127.0.0.1:8000`.

**Terminal 2 — website**

```bash
cd frontend
npm install
npm run dev
```

Then open **http://localhost:3000/studio** in the browser.

1. Choose an image or a video.
2. Pick a hiding method and a strength.
3. Press **Anonymize**.
4. Preview the result and download it.

If the page says `API offline`, the server in terminal 1 is not running.

Other pages:

- http://localhost:3000 — home
- http://localhost:3000/pipeline — processing steps
- http://localhost:3000/benchmark — face detection benchmark results

## What the program does

1. The user uploads an image or a video.
2. Faces are found with YuNet. License plates are found with YOLOv8.
3. In a video, faces and plates are tracked from frame to frame.
4. Only the detected boxes are hidden with Gaussian blur, mosaic, or anisotropic diffusion.
5. The user sets the strength, checks the preview, and downloads the result.

## Project layout

```text
DefacePriv/
  README.md
  backend/
    common.py        shared box and filter types
    face.py          YuNet face detection
    tracking.py      optical-flow tracking for video
    plate.py         YOLOv8 license plate detection
    filters.py       Gaussian, mosaic and anisotropic filters
    pipeline.py      image and video processing
    main.py          FastAPI server
    benchmark.py     face detection robustness test
    requirements.txt
  frontend/          Next.js interface
  benchmarks/        saved benchmark results
  models/            model files, downloaded on first run, not stored in Git
  data/uploads/      uploaded files
  data/outputs/      result files
```

Image flow: detect faces and plates, then filter those boxes.  
Video flow: detect faces, track faces, detect and track plates, then filter those boxes.

## API

- `GET /health` — server is running
- `GET /modules` — face, tracking, plate, filter and benchmark status
- `POST /jobs` — upload a file with `method` and `strength`; returns `job_id`
- `GET /jobs/{id}` — status, counts and detected boxes
- `GET /jobs/{id}/preview` — latest processed frame
- `GET /jobs/{id}/original` — original frame for comparison
- `GET /jobs/{id}/download` — download the result
- `GET /jobs/{id}/video` — play the result video
- `GET /benchmark` — saved benchmark results

Video jobs run in the background. The interface asks for progress every 600 ms.

## Benchmark

`benchmarks/results/summary.json` already contains the saved results, so the benchmark page works without running the test again.

To repeat the test, put the WIDER FACE images in `data/benchmark` and run:

```bash
cd backend
python benchmark.py --dataset ../data/benchmark
```

WIDER FACE: http://shuoyang1213.me/WIDERFACE/

## Individual responsibilities

| Member | Responsibilities |
|---|---|
| Kelami Batuhan Bölükbaşı | License plate detection, hiding filters, processing pipeline, FastAPI server, web interface, plate tracking |
| Mahmut Eren Sarıcaoğlu | Face detection, optical-flow tracking, face benchmark, video output, benchmark page |

Both members are responsible for the full project and can explain every module.

## Sources

- Viola and Jones, 2004, face detection
- Wu, Peng and Yu, 2023, YuNet
- Redmon et al., 2016, YOLO
- Lucas and Kanade, 1981, optical flow
- Shi and Tomasi, 1994, features to track
- Perona and Malik, 1990, anisotropic diffusion
- Yang et al., 2016, WIDER FACE
- OpenCV, PyTorch, Ultralytics YOLO, FastAPI, Next.js
- YuNet model: https://github.com/opencv/opencv_zoo
- Plate model: https://huggingface.co/joker5914/yolov8n-license-plate
- Source code: https://github.com/KBatuhanB/DefacePriv
