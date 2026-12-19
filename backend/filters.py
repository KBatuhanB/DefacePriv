"""Kişi 2 — ROI üzerine gaussian / mosaic / anisotropic.

Filtreler hazır OpenCV fonksiyonu kullanmaz; pikseller elle hesaplanır.
Sadece verilen kutular değişir, arka plan aynı kalır.
"""

import numpy as np

from common import Detection, FilterParams, Image


def apply_filters(image: Image, boxes: list[Detection], params: FilterParams) -> Image:
    # Orijinali bozmamak için kopya üzerinde çalış
    out = image.copy()
    h, w = out.shape[:2]

    for box in boxes:
        x1, y1, x2, y2 = _clip_box(box, w, h)
        if x2 <= x1 or y2 <= y1:
            continue

        roi = out[y1:y2, x1:x2]
        if params.method == "gaussian":
            out[y1:y2, x1:x2] = _gaussian(roi, params.strength)
        elif params.method == "mosaic":
            out[y1:y2, x1:x2] = _mosaic(roi, params.strength)
        else:
            out[y1:y2, x1:x2] = _anisotropic(roi, params.strength)

    return out


def _clip_box(box: Detection, width: int, height: int) -> tuple[int, int, int, int]:
    # Kutuyu görüntü sınırları içine al
    x1 = max(0, box.x)
    y1 = max(0, box.y)
    x2 = min(width, box.x + box.w)
    y2 = min(height, box.y + box.h)
    return x1, y1, x2, y2


def _gaussian(roi: Image, strength: int) -> Image:
    # Şiddet arttıkça çekirdek büyür, görüntü daha çok bulanıklaşır
    k = max(3, strength if strength % 2 == 1 else strength + 1)
    sigma = max(0.8, k / 3.0)
    kernel = _gaussian_kernel(k, sigma)
    return _convolve(roi, kernel)


def _gaussian_kernel(size: int, sigma: float) -> np.ndarray:
    # 2B Gauss çekirdeği: merkeze yakın pikseller daha ağır basar
    ax = np.arange(size) - size // 2
    xx, yy = np.meshgrid(ax, ax)
    kernel = np.exp(-(xx**2 + yy**2) / (2 * sigma**2))
    kernel = kernel / kernel.sum()
    return kernel


def _convolve(roi: Image, kernel: np.ndarray) -> Image:
    # Her pikseli komşularının ağırlıklı ortalaması yap
    pad = kernel.shape[0] // 2
    padded = np.pad(roi.astype(np.float32), ((pad, pad), (pad, pad), (0, 0)), mode="edge")
    rh, rw = roi.shape[:2]
    acc = np.zeros((rh, rw, roi.shape[2]), dtype=np.float32)

    for i in range(kernel.shape[0]):
        for j in range(kernel.shape[1]):
            acc += kernel[i, j] * padded[i : i + rh, j : j + rw]

    return np.clip(acc, 0, 255).astype(np.uint8)


def _mosaic(roi: Image, strength: int) -> Image:
    # Küçük karelerin ortalamasını alıp aynı rengi bloğa yaz (pikselleme)
    block = max(2, strength)
    out = roi.copy()
    rh, rw = roi.shape[:2]

    for y in range(0, rh, block):
        for x in range(0, rw, block):
            patch = roi[y : y + block, x : x + block]
            color = patch.mean(axis=(0, 1))
            out[y : y + block, x : x + block] = color

    return out.astype(np.uint8)


def _anisotropic(roi: Image, strength: int) -> Image:
    # Perona-Malik: düz yerde yayıl, kenarda dur. Tur sayısı şiddettir.
    img = roi.astype(np.float32)
    kappa = 40.0
    step = 0.25
    # Kenar korunduğu için az turda plaka okunur kalır; şiddet tur sayısını büyütür
    rounds = max(20, strength * 12)

    for _ in range(rounds):
        north = np.zeros_like(img)
        south = np.zeros_like(img)
        east = np.zeros_like(img)
        west = np.zeros_like(img)

        north[1:] = img[:-1] - img[1:]
        south[:-1] = img[1:] - img[:-1]
        west[:, 1:] = img[:, :-1] - img[:, 1:]
        east[:, :-1] = img[:, 1:] - img[:, :-1]

        # Fark büyükse (kenar) iletim azalır
        cn = np.exp(-(north / kappa) ** 2)
        cs = np.exp(-(south / kappa) ** 2)
        ce = np.exp(-(east / kappa) ** 2)
        cw = np.exp(-(west / kappa) ** 2)

        img = img + step * (cn * north + cs * south + ce * east + cw * west)

    return np.clip(img, 0, 255).astype(np.uint8)
