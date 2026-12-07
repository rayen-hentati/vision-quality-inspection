"""One-verdict-per-part trigger zone evaluator and fail-safe decision rules."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from vision.detector import Detection


@dataclass(frozen=True)
class PartVerdict:
    """Final inspection verdict for one physical part crossing the trigger zone."""

    part_id: int
    verdict: Literal["OK", "NOK"]
    defects: tuple[str, ...]
    confidence: float
    timestamp_s: float
    fail_safe: bool = False
    reason: str = ""


class TriggerZoneEvaluator:
    """Track parts across frames and issue exactly one verdict per bottle crossing the zone."""

    def __init__(
        self,
        zone_x_min: int = 250,
        zone_x_max: int = 390,
        min_confidence: float = 0.50,
        max_frame_age_s: float = 0.50,
    ) -> None:
        self.zone_x_min = zone_x_min
        self.zone_x_max = zone_x_max
        self.min_confidence = min_confidence
        self.max_frame_age_s = max_frame_age_s
        self._next_part_id = 1
        self._active_part_decided = False

    def evaluate(
        self,
        detections: list[Detection],
        timestamp_s: float,
        frame_age_s: float = 0.0,
    ) -> PartVerdict | None:
        """Inspect detections for one frame; return PartVerdict once when a bottle is inside zone."""
        if frame_age_s > self.max_frame_age_s:
            return self.fail_safe_verdict(timestamp_s, reason=f"Stale frame ({frame_age_s:.2f}s > {self.max_frame_age_s:.2f}s)")

        bottles = [d for d in detections if d.class_name == "bottle"]
        in_zone = [b for b in bottles if self.zone_x_min <= b.center[0] <= self.zone_x_max]

        if not in_zone:
            # Part left trigger zone (or empty belt): allow next bottle to emit one verdict
            if not bottles or all(b.center[0] > self.zone_x_max or b.center[0] < self.zone_x_min for b in bottles):
                self._active_part_decided = False
            return None

        if self._active_part_decided:
            return None

        bottle = in_zone[0]
        self._active_part_decided = True
        part_id = self._next_part_id
        self._next_part_id += 1

        # Associate labels/caps spatially near the bottle bounding box
        bx1, by1, bx2, by2 = bottle.bbox
        nearby = [
            d
            for d in detections
            if d.class_name != "bottle" and (bx1 - 35) <= d.center[0] <= (bx2 + 35) and (by1 - 65) <= d.center[1] <= (by2 + 20)
        ]

        relevant_confs = [bottle.confidence] + [d.confidence for d in nearby]
        min_conf = min(relevant_confs)
        if min_conf < self.min_confidence:
            return PartVerdict(
                part_id=part_id,
                verdict="NOK",
                defects=("low_confidence",),
                confidence=round(min_conf, 3),
                timestamp_s=timestamp_s,
                fail_safe=True,
                reason=f"Confidence {min_conf:.2f} below threshold {self.min_confidence:.2f}",
            )

        defects: list[str] = []
        classes = {d.class_name for d in nearby}

        if "cap_tilted" in classes:
            defects.append("cap_tilted")
        elif "cap_missing" in classes or "cap_ok" not in classes:
            defects.append("cap_missing")

        if "label" not in classes:
            defects.append("label_missing")

        verdict: Literal["OK", "NOK"] = "NOK" if defects else "OK"
        return PartVerdict(
            part_id=part_id,
            verdict=verdict,
            defects=tuple(defects),
            confidence=round(min_conf, 3),
            timestamp_s=timestamp_s,
            fail_safe=False,
            reason="All checks passed" if verdict == "OK" else ", ".join(defects),
        )

    def fail_safe_verdict(self, timestamp_s: float, reason: str) -> PartVerdict:
        """Fail-safe NOK verdict emitted when camera, frame timing, or inference fails."""
        part_id = self._next_part_id
        self._next_part_id += 1
        return PartVerdict(
            part_id=part_id,
            verdict="NOK",
            defects=("system_failsafe",),
            confidence=0.0,
            timestamp_s=timestamp_s,
            fail_safe=True,
            reason=reason,
        )
