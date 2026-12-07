"""Frame annotation helpers for trigger zone, detections, verdicts, and JPEG encoding."""

from __future__ import annotations

import cv2
import numpy as np

from vision.decision import PartVerdict
from vision.detector import Detection

COLORS = {
    "bottle": (235, 195, 50),
    "label": (245, 245, 245),
    "cap_ok": (75, 220, 100),
    "cap_tilted": (40, 155, 255),
    "cap_missing": (65, 65, 240),
}


def annotate_frame(
    image: np.ndarray,
    detections: list[Detection],
    zone_x_min: int,
    zone_x_max: int,
    last_verdict: PartVerdict | None = None,
    ok_count: int = 0,
    nok_count: int = 0,
) -> np.ndarray:
    """Draw trigger zone boundaries, bounding boxes, and HUD counters onto a copy of image."""
    canvas = image.copy()
    h, _ = canvas.shape[:2]

    # Trigger zone guides
    cv2.line(canvas, (zone_x_min, 0), (zone_x_min, h), (34, 211, 238), 1)
    cv2.line(canvas, (zone_x_max, 0), (zone_x_max, h), (34, 211, 238), 1)
    cv2.putText(canvas, "TRIGGER ZONE", (zone_x_min + 6, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (34, 211, 238), 1)

    for det in detections:
        x1, y1, x2, y2 = det.bbox
        color = COLORS.get(det.class_name, (200, 200, 200))
        cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 2)
        cv2.putText(
            canvas,
            f"{det.class_name} {det.confidence:.2f}",
            (x1, max(16, y1 - 5)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.42,
            color,
            1,
        )

    cv2.putText(canvas, f"OK: {ok_count}  NOK: {nok_count}", (12, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (240, 244, 248), 2)
    if last_verdict is not None:
        badge_color = (75, 220, 100) if last_verdict.verdict == "OK" else (60, 80, 245)
        label = f"PART #{last_verdict.part_id}: {last_verdict.verdict}"
        if last_verdict.defects:
            label += f" ({', '.join(last_verdict.defects)})"
        cv2.putText(canvas, label, (12, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.52, badge_color, 2)

    return canvas


def encode_jpeg(image: np.ndarray, quality: int = 85) -> bytes:
    """Encode a BGR image into JPEG bytes for REST / MJPEG streaming."""
    ok, buf = cv2.imencode(".jpg", image, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    return bytes(buf) if ok else b""
