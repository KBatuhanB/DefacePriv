"""Kişi 2 — yüz, plaka ve filtreyi birleştirir.

Görsel: detect_faces + detect_plates -> apply_filters
Video:  FaceTracker.update + detect_plates -> apply_filters
"""

from pathlib import Path

from common import FilterParams, Image


def process_image(image: Image, params: FilterParams) -> Image:
    raise NotImplementedError


def process_video(src: Path, dst: Path, params: FilterParams) -> Path:
    raise NotImplementedError
