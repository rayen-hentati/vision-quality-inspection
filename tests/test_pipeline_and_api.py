"""End-to-end tests for synthetic conveyor pipeline, SQLite store, and FastAPI endpoints."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from actuator.driver import SimActuatorDriver
from actuator.scheduler import RejectScheduler
from backend.app import create_app
from backend.store import InspectionStore
from vision.decision import TriggerZoneEvaluator
from vision.detector import SyntheticBottleDetector
from vision.frame_source import SyntheticConveyorSource
from vision.pipeline import InspectionPipeline


def test_synthetic_pipeline_evaluates_all_bottle_classes(tmp_path: Path) -> None:
    store = InspectionStore(tmp_path / "pipe.db")
    driver = SimActuatorDriver(should_ack=True)
    pipeline = InspectionPipeline(
        source=SyntheticConveyorSource(scenario=("OK", "cap_missing", "cap_tilted", "label_missing")),
        detector=SyntheticBottleDetector(),
        evaluator=TriggerZoneEvaluator(),
        scheduler=RejectScheduler(driver=driver, distance_m=0.10, conveyor_speed_mps=0.50),
        store=store,
    )
    summary = pipeline.run_all()
    assert len(summary.verdicts) == 4
    assert summary.verdicts[0].verdict == "OK"
    assert summary.verdicts[1].defects == ("cap_missing",)
    assert summary.verdicts[2].defects == ("cap_tilted",)
    assert summary.verdicts[3].defects == ("label_missing",)
    assert driver.rejected_parts == [2, 3, 4]


def test_fastapi_endpoints_simulate_export_and_actuator_alert(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "api.db")
    client = TestClient(app)

    assert client.get("/api/health").json() == {"status": "ok"}

    sim_ok = client.post("/api/simulate", json={"scenario": ["OK", "cap_missing", "label_missing"]})
    assert sim_ok.status_code == 200
    body = sim_ok.json()
    assert body["parts_evaluated"] == 3
    assert body["kpis"]["ok_count"] == 1
    assert body["kpis"]["nok_count"] == 2

    nok_only = client.get("/api/inspections?verdict=NOK").json()["items"]
    assert len(nok_only) == 2

    jpg = client.get("/api/frame.jpg")
    assert jpg.status_code == 200 and jpg.headers["content-type"] == "image/jpeg" and len(jpg.content) > 500

    csv_res = client.get("/api/export.csv")
    assert csv_res.status_code == 200 and "cap_missing" in csv_res.text

    # Trigger actuator failure -> must persist critical alert
    fail_sim = client.post("/api/simulate", json={"scenario": ["cap_tilted"], "simulate_actuator_failure": True})
    assert fail_sim.json()["alerts_raised"] >= 1
    alerts = client.get("/api/alerts").json()["items"]
    assert len(alerts) >= 1 and alerts[0]["code"] == "ACTUATOR_FAIL"
