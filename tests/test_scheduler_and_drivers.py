"""Unit tests for reject delay calculation and fail-safe actuator acknowledgement handling."""

from __future__ import annotations

import pytest

from actuator.driver import SimActuatorDriver
from actuator.scheduler import RejectScheduler


def test_reject_scheduler_fires_after_exact_delay() -> None:
    driver = SimActuatorDriver(should_ack=True)
    scheduler = RejectScheduler(driver=driver, distance_m=0.50, conveyor_speed_mps=0.50)
    assert scheduler.delay_s == pytest.approx(1.0)

    scheduler.schedule(part_id=7, now_s=2.0)
    assert scheduler.tick(2.8) == []
    assert driver.rejected_parts == []

    outcomes = scheduler.tick(3.05)
    assert len(outcomes) == 1
    assert outcomes[0].part_id == 7
    assert outcomes[0].ack.ok is True
    assert outcomes[0].alert_reason is None
    assert driver.rejected_parts == [7]


def test_missing_actuator_ack_raises_failsafe_alert() -> None:
    driver = SimActuatorDriver(should_ack=False)
    scheduler = RejectScheduler(driver=driver, distance_m=0.10, conveyor_speed_mps=1.0)

    scheduler.schedule(part_id=3, now_s=0.0)
    outcomes = scheduler.flush_all(0.5)
    assert len(outcomes) == 1
    assert outcomes[0].ack.ok is False
    assert outcomes[0].alert_reason is not None and "ACTUATOR_NO_ACK" in outcomes[0].alert_reason
