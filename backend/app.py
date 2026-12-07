"""FastAPI supervision server exposing KPIs, history, CSV export, MJPEG stream, and simulation."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterator

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, Response, StreamingResponse
from pydantic import BaseModel

from actuator.driver import SimActuatorDriver
from actuator.scheduler import RejectScheduler
from backend.store import InspectionStore
from vision.decision import TriggerZoneEvaluator
from vision.detector import SyntheticBottleDetector
from vision.frame_source import SyntheticConveyorSource
from vision.pipeline import InspectionPipeline


class SimulateRequest(BaseModel):
    scenario: list[str] | None = None
    simulate_actuator_failure: bool = False


def create_app(db_path: str | Path | None = None) -> FastAPI:
    app = FastAPI(title="Vision Quality Inspection API", version="0.2.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    store = InspectionStore(db_path or os.getenv("INSPECTION_DB_PATH", "./inspections.db"))
    state: dict[str, bytes] = {"latest_jpeg": b""}

    def _run_simulation(scenario: list[str] | None = None, fail_ack: bool = False) -> dict[str, object]:
        source = SyntheticConveyorSource(scenario=scenario)
        detector = SyntheticBottleDetector()
        evaluator = TriggerZoneEvaluator()
        driver = SimActuatorDriver(should_ack=not fail_ack)
        scheduler = RejectScheduler(driver=driver, distance_m=0.10, conveyor_speed_mps=0.50)
        pipeline = InspectionPipeline(source, detector, evaluator, scheduler, store)
        summary = pipeline.run_all()
        if summary.latest_frame_jpeg:
            state["latest_jpeg"] = summary.latest_frame_jpeg
        return {
            "frames_processed": summary.frames_processed,
            "parts_evaluated": len(summary.verdicts),
            "rejected_parts": driver.rejected_parts,
            "alerts_raised": summary.alerts_raised,
            "kpis": store.get_kpis(),
        }

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/kpis")
    def kpis() -> dict[str, object]:
        return store.get_kpis()

    @app.get("/api/inspections")
    def inspections(verdict: str | None = Query(default=None), limit: int = Query(default=100, ge=1, le=1000)) -> dict[str, object]:
        return {"items": store.list_inspections(verdict=verdict, limit=limit)}

    @app.get("/api/alerts")
    def alerts(limit: int = Query(default=50, ge=1, le=500)) -> dict[str, object]:
        return {"items": store.list_alerts(limit=limit)}

    @app.post("/api/simulate")
    def simulate(req: SimulateRequest | None = None) -> dict[str, object]:
        payload = req or SimulateRequest()
        return _run_simulation(scenario=payload.scenario, fail_ack=payload.simulate_actuator_failure)

    @app.get("/api/frame.jpg")
    def frame_jpg() -> Response:
        if not state["latest_jpeg"]:
            _run_simulation(scenario=("OK",))
        return Response(content=state["latest_jpeg"], media_type="image/jpeg")

    @app.get("/api/stream.mjpeg")
    def stream_mjpeg() -> StreamingResponse:
        if not state["latest_jpeg"]:
            _run_simulation(scenario=("OK",))

        def _frames() -> Iterator[bytes]:
            jpg = state["latest_jpeg"]
            yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpg + b"\r\n"

        return StreamingResponse(_frames(), media_type="multipart/x-mixed-replace; boundary=frame")

    @app.get("/api/export.csv")
    def export_csv() -> PlainTextResponse:
        return PlainTextResponse(
            content=store.export_csv(),
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="inspections.csv"'},
        )

    return app


app = create_app()
