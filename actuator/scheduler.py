"""Time-delayed reject scheduler compensating for camera-to-ejector conveyor travel."""

from __future__ import annotations

from dataclasses import dataclass

from actuator.driver import ActuatorAck, ActuatorDriver


@dataclass(frozen=True)
class ScheduledReject:
    part_id: int
    due_time_s: float


@dataclass(frozen=True)
class RejectOutcome:
    part_id: int
    fired_at_s: float
    ack: ActuatorAck
    alert_reason: str | None = None


class RejectScheduler:
    """Compute delay = distance / conveyor_speed and fire due ejector pulses safely."""

    def __init__(self, driver: ActuatorDriver, distance_m: float = 0.30, conveyor_speed_mps: float = 0.25) -> None:
        if conveyor_speed_mps <= 0:
            raise ValueError("conveyor_speed_mps must be > 0")
        if distance_m < 0:
            raise ValueError("distance_m must be >= 0")
        self.driver = driver
        self.delay_s = distance_m / conveyor_speed_mps
        self._pending: list[ScheduledReject] = []

    def schedule(self, part_id: int, now_s: float) -> ScheduledReject:
        item = ScheduledReject(part_id=part_id, due_time_s=now_s + self.delay_s)
        self._pending.append(item)
        self._pending.sort(key=lambda x: x.due_time_s)
        return item

    @property
    def pending_count(self) -> int:
        return len(self._pending)

    def tick(self, now_s: float) -> list[RejectOutcome]:
        """Fire all reject commands whose due_time_s <= now_s and surface missing ACKs as alerts."""
        outcomes: list[RejectOutcome] = []
        still_waiting: list[ScheduledReject] = []
        for item in self._pending:
            if item.due_time_s > now_s:
                still_waiting.append(item)
                continue
            try:
                ack = self.driver.reject(item.part_id)
                alert = None if ack.ok else f"ACTUATOR_NO_ACK for part #{item.part_id}: {ack.detail}"
                outcomes.append(RejectOutcome(part_id=item.part_id, fired_at_s=now_s, ack=ack, alert_reason=alert))
            except Exception as exc:  # pragma: no cover - defensive driver boundary
                outcomes.append(
                    RejectOutcome(
                        part_id=item.part_id,
                        fired_at_s=now_s,
                        ack=ActuatorAck(ok=False, latency_ms=0.0, detail=str(exc)),
                        alert_reason=f"ACTUATOR_ERROR for part #{item.part_id}: {exc}",
                    )
                )
        self._pending = still_waiting
        return outcomes

    def flush_all(self, final_time_s: float) -> list[RejectOutcome]:
        """Drain remaining due rejects cleanly at batch completion."""
        if not self._pending:
            return []
        max_due = max(item.due_time_s for item in self._pending)
        return self.tick(max(final_time_s, max_due))
