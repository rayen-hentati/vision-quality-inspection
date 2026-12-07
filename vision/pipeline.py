"""End-to-end inspection pipeline uniting FrameSource, Detector, Evaluator, Scheduler, and Store."""

from __future__ import annotations

from dataclasses import dataclass

from actuator.scheduler import RejectScheduler
from backend.store import InspectionStore
from vision.annotate import annotate_frame, encode_jpeg
from vision.decision import PartVerdict, TriggerZoneEvaluator
from vision.detector import Detector
from vision.frame_source import FrameSource


@dataclass(frozen=True)
class PipelineSummary:
    """Result summary after running a FrameSource batch to completion."""

    frames_processed: int
    verdicts: tuple[PartVerdict, ...]
    alerts_raised: int
    latest_frame_jpeg: bytes


class InspectionPipeline:
    """Runs frame capture, detection, one-verdict-per-part evaluation, and fail-safe rejection."""

    def __init__(
        self,
        source: FrameSource,
        detector: Detector,
        evaluator: TriggerZoneEvaluator,
        scheduler: RejectScheduler,
        store: InspectionStore,
    ) -> None:
        self.source = source
        self.detector = detector
        self.evaluator = evaluator
        self.scheduler = scheduler
        self.store = store

    def run_all(self) -> PipelineSummary:
        verdicts: list[PartVerdict] = []
        row_ids: dict[int, int] = {}
        ok_count = 0
        nok_count = 0
        frames_processed = 0
        alerts_raised = 0
        last_ts = 0.0
        latest_jpeg = b""

        try:
            while True:
                frame = self.source.read()
                if frame is None:
                    break
                frames_processed += 1
                last_ts = frame.timestamp_s

                try:
                    detections = self.detector.detect(frame.image)
                    verdict = self.evaluator.evaluate(detections, timestamp_s=frame.timestamp_s)
                except Exception as exc:
                    detections = []
                    verdict = self.evaluator.fail_safe_verdict(frame.timestamp_s, reason=f"Inference failure: {exc}")

                if verdict is not None:
                    verdicts.append(verdict)
                    if verdict.verdict == "OK":
                        ok_count += 1
                    else:
                        nok_count += 1
                        self.scheduler.schedule(verdict.part_id, now_s=frame.timestamp_s)
                    row_id = self.store.record_inspection(
                        part_id=verdict.part_id,
                        verdict=verdict.verdict,
                        defects=verdict.defects,
                        confidence=verdict.confidence,
                        timestamp_s=verdict.timestamp_s,
                        fail_safe=verdict.fail_safe,
                        reason=verdict.reason,
                    )
                    row_ids[verdict.part_id] = row_id
                    if verdict.fail_safe:
                        self.store.record_alert("CRITICAL", "VISION_FAILSAFE", verdict.reason, part_id=verdict.part_id)
                        alerts_raised += 1

                for outcome in self.scheduler.tick(frame.timestamp_s):
                    rid = row_ids.get(outcome.part_id)
                    if rid is not None:
                        self.store.mark_reject_status(rid, reject_sent=True, reject_acked=outcome.ack.ok)
                    if outcome.alert_reason:
                        self.store.record_alert("CRITICAL", "ACTUATOR_FAIL", outcome.alert_reason, part_id=outcome.part_id)
                        alerts_raised += 1

                annotated = annotate_frame(
                    frame.image,
                    detections,
                    zone_x_min=self.evaluator.zone_x_min,
                    zone_x_max=self.evaluator.zone_x_max,
                    last_verdict=verdicts[-1] if verdicts else None,
                    ok_count=ok_count,
                    nok_count=nok_count,
                )
                latest_jpeg = encode_jpeg(annotated)

            for outcome in self.scheduler.flush_all(last_ts + self.scheduler.delay_s + 0.1):
                rid = row_ids.get(outcome.part_id)
                if rid is not None:
                    self.store.mark_reject_status(rid, reject_sent=True, reject_acked=outcome.ack.ok)
                if outcome.alert_reason:
                    self.store.record_alert("CRITICAL", "ACTUATOR_FAIL", outcome.alert_reason, part_id=outcome.part_id)
                    alerts_raised += 1
        finally:
            self.source.close()

        return PipelineSummary(
            frames_processed=frames_processed,
            verdicts=tuple(verdicts),
            alerts_raised=alerts_raised,
            latest_frame_jpeg=latest_jpeg,
        )
