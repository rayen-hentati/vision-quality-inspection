"""Unit tests for per-part trigger zone decisions, defect derivations, and fail-safe guards."""

from __future__ import annotations

from vision.decision import TriggerZoneEvaluator
from vision.detector import Detection


def _det(name: str, x1: int, y1: int, x2: int, y2: int, conf: float = 0.95) -> Detection:
    return Detection(class_name=name, confidence=conf, bbox=(x1, y1, x2, y2))


def test_single_verdict_per_part_across_multiple_frames() -> None:
    evaluator = TriggerZoneEvaluator(zone_x_min=250, zone_x_max=390)

    # Frame 1..3: same bottle traverses inside trigger zone -> must emit ONE verdict total
    ok_detections = [
        _det("bottle", 280, 120, 350, 275),
        _det("label", 284, 185, 346, 235),
        _det("cap_ok", 295, 100, 335, 122),
    ]
    v1 = evaluator.evaluate(ok_detections, timestamp_s=0.10)
    v2 = evaluator.evaluate(ok_detections, timestamp_s=0.13)
    assert v1 is not None and v1.verdict == "OK" and v1.part_id == 1
    assert v2 is None

    # Bottle exits zone -> zone resets -> next bottle gets part_id=2
    assert evaluator.evaluate([], timestamp_s=0.30) is None
    v3 = evaluator.evaluate(ok_detections, timestamp_s=0.50)
    assert v3 is not None and v3.part_id == 2


def test_defect_rules_cap_tilted_cap_missing_and_label_missing() -> None:
    evaluator = TriggerZoneEvaluator()
    tilted = evaluator.evaluate(
        [_det("bottle", 280, 120, 350, 275), _det("label", 284, 185, 346, 235), _det("cap_tilted", 295, 96, 335, 124)],
        timestamp_s=0.1,
    )
    assert tilted is not None and tilted.verdict == "NOK" and tilted.defects == ("cap_tilted",)

    evaluator.evaluate([], timestamp_s=0.2)
    no_cap_no_label = evaluator.evaluate([_det("bottle", 280, 120, 350, 275)], timestamp_s=0.3)
    assert no_cap_no_label is not None
    assert no_cap_no_label.verdict == "NOK"
    assert set(no_cap_no_label.defects) == {"cap_missing", "label_missing"}


def test_fail_safe_on_stale_frame_and_low_confidence() -> None:
    evaluator = TriggerZoneEvaluator(min_confidence=0.60, max_frame_age_s=0.25)

    stale = evaluator.evaluate([_det("bottle", 280, 120, 350, 275)], timestamp_s=1.0, frame_age_s=0.80)
    assert stale is not None and stale.verdict == "NOK" and stale.fail_safe is True

    low_conf = evaluator.evaluate(
        [_det("bottle", 280, 120, 350, 275, conf=0.95), _det("cap_ok", 295, 100, 335, 122, conf=0.32)],
        timestamp_s=1.2,
    )
    assert low_conf is not None and low_conf.verdict == "NOK" and low_conf.fail_safe is True
