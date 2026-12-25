"""Gaussian, mosaic and anisotropic filters applied only inside detected boxes.

The filters do not call OpenCV blur functions. Pixels are computed in NumPy.
Only the given boxes change. The rest of the image stays the same.
"""

import numpy as np
import cv2
from common import Detection, FilterParams, Image

REF_ROI_SIZE = 120

def apply_filters(image: Image, boxes: list[Detection], params: FilterParams) -> Image:
    # Work on a copy to keep the original image intact
    out = image.copy()
    h, w = out.shape[:2]

    for box in boxes:
        x1, y1, x2, y2 = _clip_box(box, w, h)
        if x2 <= x1 or y2 <= y1:
            continue

        roi = out[y1:y2, x1:x2]
        rh, rw = roi.shape[:2]
        min_side = min(rh, rw)

        # Downscale large ROIs to reference size for consistent strength and speed
        if min_side > REF_ROI_SIZE:
            scale = REF_ROI_SIZE / min_side
            work_roi = cv2.resize(
                roi,
                (max(1, int(round(rw * scale))), max(1, int(round(rh * scale)))),
                interpolation=cv2.INTER_AREA,
            )
            filtered = _apply_method(work_roi, params)
            out[y1:y2, x1:x2] = cv2.resize(
                filtered, (rw, rh), interpolation=cv2.INTER_LINEAR
            )
        else:
            out[y1:y2, x1:x2] = _apply_method(roi, params)

    return out


def _apply_method(roi: Image, params: FilterParams) -> Image:
    if params.method == "gaussian":
        return _gaussian(roi, params.strength)
    if params.method == "mosaic":
        return _mosaic(roi, params.strength)
    return _anisotropic(roi, params.strength)


def _clip_box(box: Detection, width: int, height: int) -> tuple[int, int, int, int]:
    # Keep the box inside the image borders.
    x1 = max(0, box.x)
    y1 = max(0, box.y)
    x2 = min(width, box.x + box.w)
    y2 = min(height, box.y + box.h)
    return x1, y1, x2, y2


def _gaussian(roi: Image, strength: int) -> Image:
    # Larger strength increases kernel size and blur radius
    k = max(3, strength if strength % 2 == 1 else strength + 1)
    sigma = max(0.8, k / 3.0)
    kernel_1d = _gaussian_kernel_1d(k, sigma)
    return _convolve_separable(roi, kernel_1d)


def _gaussian_kernel_1d(size: int, sigma: float) -> np.ndarray:
    ax = np.arange(size, dtype=np.float32) - size // 2
    kernel = np.exp(-(ax**2) / (2.0 * sigma**2))
    return kernel / kernel.sum()


def _convolve_separable(roi: Image, kernel_1d: np.ndarray) -> Image:
    pad = len(kernel_1d) // 2
    rh, rw = roi.shape[:2]
    img = roi.astype(np.float32)

    # Horizontal 1D pass
    padded_x = np.pad(img, ((0, 0), (pad, pad), (0, 0)), mode="edge")
    temp = np.zeros_like(img)
    for i, weight in enumerate(kernel_1d):
        temp += weight * padded_x[:, i : i + rw, :]

    # Vertical 1D pass
    padded_y = np.pad(temp, ((pad, pad), (0, 0), (0, 0)), mode="edge")
    acc = np.zeros_like(img)
    for i, weight in enumerate(kernel_1d):
        acc += weight * padded_y[i : i + rh, :, :]

    return np.clip(acc, 0, 255).astype(np.uint8)


def _mosaic(roi: Image, strength: int) -> Image:
    # Average each small block and paint the whole block with that color.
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
    # Perona-Malik: smooth flat areas and slow down at edges. Strength sets the number of rounds.
    img = roi.astype(np.float32)
    kappa = 40.0
    step = 0.25
    # Edges are kept, so a few rounds leave plate text readable. Strength increases the rounds.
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

        # A large difference means an edge, so less smoothing is applied.
        cn = np.exp(-(north / kappa) ** 2)
        cs = np.exp(-(south / kappa) ** 2)
        ce = np.exp(-(east / kappa) ** 2)
        cw = np.exp(-(west / kappa) ** 2)

        img = img + step * (cn * north + cs * south + ce * east + cw * west)

    return np.clip(img, 0, 255).astype(np.uint8)
