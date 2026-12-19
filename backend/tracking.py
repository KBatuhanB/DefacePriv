"""Kişi 1 — video yüz takibi (Lucas-Kanade veya SORT)."""

from common import Detection, Image


class FaceTracker:
    def update(self, frame: Image, detections: list[Detection]) -> list[Detection]:
        raise NotImplementedError
