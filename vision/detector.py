"""Object detection abstraction supporting Ultralytics YOLO and synthetic conveyor inspection."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np


@dataclass(frozen=True)
class Detection:
    """Single bounding-box detection produced by a vision model."""

    class_name: str
    confidence: float
    bbox: tuple[int, int, int, int]  # (x1, y1, x2, y2)

    @property
    def center(self) -> tuple[float, float]:
        x1, y1, x2, y2 = self.bbox
        return ((x1 + x2) / 2.0, (y1 + y2) / 2.0)


class Detector(ABC):
    """Model interface returning raw detections for a single BGR image."""

    @abstractmethod
    def detect(self, image: np.ndarray) -> list[Detection]:
        """Run inference on an image and return detected objects."""


class YoloDetector(Detector):
    """Ultralytics YOLO inference backend (lazy-imported when weights are provided)."""

    def __init__(self, weights_path: str | Path, conf_threshold: float = 0.25) -> None:
        from ultralytics import YOLO  # type: ignore

        self._model = YOLO(str(weights_path))
        self._conf = conf_threshold

    def detect(self, image: np.ndarray) -> list[Detection]:
        results = self._model.predict(source=image, conf=self._conf, verbose=False)
        detections: list[Detection] = []
        for res in results:
            names = res.names
            for box in res.boxes:
                cls_id = int(box.cls.item())
                conf = float(box.conf.item())
                x1, y1, x2, y2 = [int(v) for v in box.xyxy[0].tolist()]
                detections.append(Detection(class_name=str(names[cls_id]), confidence=conf, bbox=(x1, y1, x2, y2)))
        return detections


class SyntheticBottleDetector(Detector):
    """OpenCV color-contour detector calibrated for SyntheticConveyorSource frames."""

    @staticmethod
    def _find_boxes(mask: np.ndarray, min_area: int = 180) -> list[tuple[int, int, int, int]]:
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        boxes: list[tuple[int, int, int, int]] = []
        for cnt in contours:
            if cv2.contourArea(cnt) < min_area:
                continue
            x, y, w, h = cv2.boundingRect(cnt)
            boxes.append((x, y, x + w, y + h))
        return boxes

    def detect(self, image: np.ndarray) -> list[Detection]:
        detections: list[Detection] = []

        # Bottle body (blue-cyan BGR ~ (185, 130, 40))
        bottle_mask = cv2.inRange(image, (150, 100, 10), (230, 165, 85))
        for box in self._find_boxes(bottle_mask, min_area=1200):
            detections.append(Detection(class_name="bottle", confidence=0.96, bbox=box))

        # Label strip (near-white BGR >= 220)
        label_mask = cv2.inRange(image, (220, 220, 220), (255, 255, 255))
        for box in self._find_boxes(label_mask, min_area=500):
            detections.append(Detection(class_name="label", confidence=0.94, bbox=box))

        # Straight OK cap (green BGR ~ (40, 210, 80))
        ok_cap_mask = cv2.inRange(image, (10, 175, 45), (90, 255, 120))
        for box in self._find_boxes(ok_cap_mask, min_area=200):
            detections.append(Detection(class_name="cap_ok", confidence=0.95, bbox=box))

        # Tilted cap (orange-amber BGR ~ (40, 150, 245))
        tilted_mask = cv2.inRange(image, (10, 120, 200), (90, 195, 255))
        for box in self._find_boxes(tilted_mask, min_area=200):
            detections.append(Detection(class_name="cap_tilted", confidence=0.91, bbox=box))

        return detections
