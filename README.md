# DefacePriv

**DefacePriv: Automated Face and License Plate Anonymization Platform Using Spatial Filtering, Deep Detection and Object Tracking**

KVKK ve GDPR için görüntü ve videolardaki yüzleri ve plakaları tespit edip sansürleyen sistem.

Kişi 2 işleri yazıldı: plaka tespiti, filtreler, API ve panel. Yüz tespiti, takip ve benchmark Kişi 1’dedir. Kişi 1 için bağlantı noktaları hazır; algoritmalar henüz yazılmadı.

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

## Kişi 1 için hazırlananlar

Kişi 2, Kişi 1 kodunu yazmadı. Sadece bağlanacağı yerleri kurdu:

- `backend/face.py` içinde `detect_faces` imzası duruyor.
- `backend/tracking.py` içinde `FaceTracker.update` imzası duruyor.
- `backend/benchmark.py` ayrı script olarak duruyor.
- `pipeline.py` bu fonksiyonları çağırıyor. Şu an `NotImplementedError` gelirse yüz listesi boş kalıyor, plaka yine sansürleniyor.
- Stüdyoda yüz sayısı, takip durumu ve tespit listesi gösteriliyor. Yüz modülü yokken “Kişi 1 bekleniyor” yazıyor.
- `/benchmark` sayfası ışık, açı, çözünürlük, WIDER FACE kartları ve boş tablo ile hazır.
- `GET /modules` yüz ve takip hazır mı diye bakıyor. Fonksiyonlar `NotImplementedError` atmeyi bırakınca panel otomatik “hazır” olur.

Kişi 1 kendi dosyalarının içini doldurur. İmza değişmezse `pipeline.py`, `main.py` ve frontend’e dokunması gerekmez.

## Kişi 1’in kalan işleri

1. `backend/face.py`  
   YuNet (veya eşdeğer yüz modeli) yükle. `detect_faces(image)` BGR görüntü alsın, `label="face"` olan `Detection` listesi dönsün. Model: `models/` altına konabilir.

2. `backend/tracking.py`  
   Lucas-Kanade optical flow veya SORT yaz. `FaceTracker.update(frame, detections)` o karenin yüzlerini alsın, takip edilmiş yüz listesi dönsün. Tespit kaçarsa önceki kutuyu taşı. Yeni videoda iç durum sıfırlanmalı; gerekirse `__init__` yeterli, pipeline her videoda yeni `FaceTracker()` açıyor.

3. `backend/benchmark.py`  
   Farklı ışık, açı ve çözünürlükte yüz tespitini ölç. WIDER FACE alt kümesi kullanılabilir. Çıktıyı `benchmarks/results/` gibi bir yere yaz. Çalıştırma: `python benchmark.py`

4. Kişi 2’ye haber ver  
   Benchmark sayfasındaki kartlar ve tablo henüz sonuç okumuyor. Ölçümler hazır olunca Kişi 2 `/benchmark` sayfasını ve `GET /modules` içindeki `benchmark` alanını bağlar.

Kişi 1 şunlara dokunmaz: `plate.py`, `filters.py`, `pipeline.py`, `main.py`, `frontend/`, `common.py`.

Kişi 2 sağlar:

- `detect_plates(image) -> list[Detection]`
- `apply_filters(image, boxes, params)`
- `pipeline.py` ve FastAPI uçları
- Next.js panel

## API

- `GET /modules` — yüz / takip / plaka / filtre / benchmark hazır mı
- `POST /jobs` — dosya + `method` + `strength`, `job_id` döner
- `GET /jobs/{id}` — durum, yüz-plaka sayısı, tespit listesi
- `GET /jobs/{id}/preview` — son işlenmiş kare
- `GET /jobs/{id}/original` — karşılaştırma için orijinal kare
- `GET /jobs/{id}/download` — çıktı

Video işi arka planda yürür. Kuyruk ve veritabanı yok.

## Çalıştırma

Backend:

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

İlk plaka tespitinde `models/plate.pt` yoksa otomatik iner.

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Panel: `http://localhost:3000`  
Stüdyo: `http://localhost:3000/studio`  
API: `http://127.0.0.1:8000`

## Kaynaklar

Viola & Jones (2004), Bradski (2000), Redmon et al. (2016), Lucas & Kanade (1981).  
Veri: WIDER FACE, UFPR-ALPR, Open Images V7.  
Araçlar: OpenCV, PyTorch, Ultralytics YOLO, YuNet, FastAPI, Next.js.
