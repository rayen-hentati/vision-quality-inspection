"""Frame acquisition behind the FrameSource interface (camera, video file, synthetic conveyor)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import cv2
import numpy as np


@dataclass(frozen=True)
class Frame:
    """Single timestamped camera or simulation frame."""

    image: np.ndarray
    timestamp_s: float
    index: int


class FrameSource(ABC):
    """Hardware-agnostic interface for frame acquisition."""

    @abstractmethod
    def read(self) -> Frame | None:
        """Return the next Frame, or None when the stream ends or fails."""

    @abstractmethod
    def close(self) -> None:
        """Release underlying capture resources."""

    def __enter__(self) -> "FrameSource":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


class _OpenCVVideoSource(FrameSource):
    """Shared OpenCV VideoCapture wrapper for files and USB webcams."""

    def __init__(self, source: str | int, is_live: bool = False) -> None:
        self._cap = cv2.VideoCapture(source)
        self._is_live = is_live
        self._index = 0
        self._fps = float(self._cap.get(cv2.CAP_PROP_FPS) or 30.0)

    def read(self) -> Frame | None:
        if not self._cap.isOpened():
            return None
        ok, img = self._cap.read()
        if not ok or img is None:
            return None
        ts = self._index / self._fps if self._fps > 0 else 0.0
        frame = Frame(image=img, timestamp_s=ts, index=self._index)
        self._index += 1
        return frame

    def close(self) -> None:
        if self._cap.isOpened():
            self._cap.release()


class VideoFileSource(_OpenCVVideoSource):
    """Repeatable video-file frame source."""

    def __init__(self, path: str | Path) -> None:
        super().__init__(str(path), is_live=False)


class WebcamSource(_OpenCVVideoSource):
    """USB webcam frame source."""

    def __init__(self, device_index: int = 0) -> None:
        super().__init__(device_index, is_live=True)


class SyntheticConveyorSource(FrameSource):
    """Deterministic OpenCV bottle-conveyor generator for offline simulation and testing."""

    DEFAULT_SCENARIO: tuple[str, ...] = ("OK", "cap_missing", "OK", "cap_tilted", "label_missing")

    def __init__(
        self,
        scenario: Sequence[str] | None = None,
        width: int = 640,
        height: int = 360,
        fps: float = 30.0,
        frames_per_bottle: int = 12,
    ) -> None:
        self._scenario = list(scenario or self.DEFAULT_SCENARIO)
        self._width = width
        self._height = height
        self._fps = fps
        self._frames_per_bottle = max(6, frames_per_bottle)
        self._index = 0
        self._total_frames = len(self._scenario) * self._frames_per_bottle

    def read(self) -> Frame | None:
        if self._index >= self._total_frames:
            return None

        slot = self._index // self._frames_per_bottle
        local_idx = self._index % self._frames_per_bottle
        kind = self._scenario[slot]

        img = np.full((self._height, self._width, 3), (26, 30, 38), dtype=np.uint8)
        # Conveyor belt rails
        cv2.rectangle(img, (0, 275), (self._width, 315), (52, 58, 70), -1)
        cv2.line(img, (0, 275), (self._width, 275), (90, 102, 120), 2)

        # Leave blank gap frames at slot boundaries so tracker cleanly sees part separation
        if 1 <= local_idx <= self._frames_per_bottle - 2:
            progress = (local_idx - 1) / max(1, self._frames_per_bottle - 3)
            cx = int(110 + progress * (self._width - 220))
            self._draw_bottle(img, cx, kind)

        frame = Frame(image=img, timestamp_s=round(self._index / self._fps, 4), index=self._index)
        self._index += 1
        return frame

    @staticmethod
    def _draw_bottle(img: np.ndarray, cx: int, kind: str) -> None:
        # Bottle body (blue-cyan PET bottle)
        bx1, by1, bx2, by2 = cx - 34, 145, cx + 34, 275
        cv2.rectangle(img, (bx1, by1), (bx2, by2), (185, 130, 40), -1)
        # Neck
        cv2.rectangle(img, (cx - 14, 122), (cx + 14, 145), (185, 130, 40), -1)

        # White/orange product label unless label_missing
        if kind != "label_missing":
            cv2.rectangle(img, (cx - 32, 185), (cx + 32, 235), (245, 245, 245), -1)

        # Cap unless cap_missing
        if kind == "OK" or kind == "label_missing":
            cv2.rectangle(img, (cx - 18, 100), (cx + 18, 122), (40, 210, 80), -1)
        elif kind == "cap_tilted":
            pts = np.array([[cx - 20, 114], [cx + 16, 94], [cx + 24, 110], [cx - 12, 126]], dtype=np.int32)
            cv2.fillPoly(img, [pts], (40, 150, 245))

    def close(self) -> None:
        return None
