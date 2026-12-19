# DefacePriv

**DefacePriv: Automated Face and License Plate Anonymization Platform Using Spatial Filtering, Deep Detection and Object Tracking**

KVKK ve GDPR için görüntü ve videolardaki yüzleri ve plakaları tespit edip sansürleyen sistem.

Bu depo şu an yalnızca mimari iskelettir. Algoritma ve arayüz henüz yazılmadı.

## Ne yapacak

1. Kullanıcı görüntü veya video yükler.
2. Yüzler YuNet ile, plakalar YOLOv8-ALPR ile bulunur.
3. Videoda yüzler kareler arasında takip edilir.
4. Sadece bu bölgelere Gaussian blur, mozaik veya anizotropik difüzyon uygulanır.
5. Kullanıcı şiddeti ayarlar, önizler, çıktıyı indirir.

## Mimari

Üç parça yeter:

```
frontend/     Next.js panel          (Kişi 2)
backend/      FastAPI + işlem        (aşağıdaki dosyalar)
models/ data/ ağırlık ve medya
```

Akış:

```
panel -> main.py -> pipeline.py
                      |-> face.py        Kişi 1
                      |-> tracking.py    Kişi 1 (yalnızca video)
                      |-> plate.py       Kişi 2
                      |-> filters.py     Kişi 2
```

Görsel: yüz + plaka bul, filtrele.  
Video: her karede yüzü takip et, plakayı yeniden bul, filtrele.

## Klasörler

```
DefacePriv/
  README.md
  backend/
    common.py        ortak kutu tipi
    face.py          Kişi 1
    tracking.py      Kişi 1
    benchmark.py     Kişi 1
    plate.py         Kişi 2
    filters.py       Kişi 2
    pipeline.py      Kişi 2
    main.py          Kişi 2
    requirements.txt
  frontend/          Kişi 2
  models/            YuNet ve YOLO ağırlıkları (repoya konmaz)
  data/
    uploads/
    outputs/
```

## Kim nereye yazar

Aynı dosyaya iki kişi yazmaz.

| Kişi | Dosyalar |
|------|----------|
| Kişi 1 | `backend/face.py`, `backend/tracking.py`, `backend/benchmark.py` |
| Kişi 2 | `backend/plate.py`, `backend/filters.py`, `backend/pipeline.py`, `backend/main.py`, `frontend/` |
| Ortak | `backend/common.py` — yalnızca birlikte değiştirilir |

Kişi 2, Kişi 1 kodunu sadece import eder:

```python
from face import detect_faces
from tracking import FaceTracker
```

## Ortak tip

```python
Detection: x, y, w, h, score, label   # label = "face" veya "plate"
FilterParams: method, strength        # method = gaussian | mosaic | anisotropic
```

Kişi 1 sağlar:

- `detect_faces(image) -> list[Detection]`
- `FaceTracker.update(frame, detections) -> list[Detection]`
- `benchmark.py` ayrı çalışır, web'e bağlanmaz

Kişi 2 sağlar:

- `detect_plates(image) -> list[Detection]`
- `apply_filters(image, boxes, params)`
- `pipeline.py` ve FastAPI uçları
- Next.js panel

## API (hedef)

- `POST /process` — dosya + filtre ayarı yükle, işlenmiş çıktıyı dön
- Önizleme ve indirme aynı uçtan veya basit bir çıktı yolundan yapılır

İlk sürümde kuyruk ve veritabanı yok.

## Çalıştırma (iskelet)

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

## Kaynaklar

Viola & Jones (2004), Bradski (2000), Redmon et al. (2016), Lucas & Kanade (1981).  
Veri: WIDER FACE, UFPR-ALPR, Open Images V7.  
Araçlar: OpenCV, PyTorch, Ultralytics YOLO, YuNet, FastAPI, Next.js.
