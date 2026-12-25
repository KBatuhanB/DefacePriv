"""Shared types used by detection, tracking and filtering."""

from dataclasses import dataclass
from typing import Literal

import numpy as np

Image = np.ndarray
Label = Literal["face", "plate"]
Method = Literal["gaussian", "mosaic", "anisotropic"]


@dataclass
class Detection:
    x: int
    y: int
    w: int
    h: int
    score: float
    label: Label


@dataclass
class FilterParams:
    method: Method = "gaussian"
    strength: int = 15
