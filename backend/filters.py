"""Kişi 2 — ROI üzerine gaussian / mosaic / anisotropic."""

from common import Detection, FilterParams, Image


def apply_filters(image: Image, boxes: list[Detection], params: FilterParams) -> Image:
    raise NotImplementedError
