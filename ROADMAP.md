# Roadmap

Weeks are relative (W1 = first working week). Adjust once the deadline is known.
Tick a box only when the item works **and** is committed.

## Sprint 0 — Setup and decisions (W1)

- [x] Repository created (private), README, roadmap, journal
- [ ] Fill in deadline, team and supervisor in the README
- [ ] Validate the scope with the supervisor (what counts as a "defect", which parts)
- [ ] Choose the part and the defect types (e.g. bottle caps: missing / tilted; printed parts: crack / missing hole)
- [ ] Decide dashboard tech: React or Streamlit
- [ ] Decide simulation tool: recorded videos only, Factory I/O (check licence / trial), OpenPLC
- [ ] Python 3.11 venv, `requirements.txt`, pytest running on an empty test

## Sprint 1 — Dataset (W2–W3)

- [ ] Collect images: own photos of real parts and/or a public dataset (note licence in `training/README.md`)
- [ ] Label OK / defect classes (Roboflow, CVAT or Label Studio)
- [ ] Train / val / test split, fixed and documented
- [ ] Record 3+ test videos of parts passing (the repeatable "simulation")

## Sprint 2 — Model (W3–W4)

- [ ] Baseline YOLO training (smallest model first, e.g. `yolo11n`)
- [ ] Metrics on the test set: precision / recall on NOK, confusion matrix, saved in `training/reports/`
- [ ] Choose the confidence threshold (missing a defect costs more than a false reject — justify the choice)
- [ ] Measure inference time on the PC (and later on the Raspberry Pi)

## Sprint 3 — Vision pipeline (W5)

- [ ] `FrameSource` interface: webcam, video file
- [ ] Inference loop + OK/NOK decision per part (one decision per part, not per frame — tracking or a trigger zone)
- [ ] Annotated output video
- [ ] Unit tests for the decision logic

## Sprint 4 — Actuator, simulated (W6)

- [ ] `ActuatorDriver` interface + simulated driver
- [ ] Reject scheduler: delay = camera-to-ejector distance / conveyor speed
- [ ] Modbus TCP driver against OpenPLC or Factory I/O
- [ ] Fail-safe behaviour defined and tested (camera lost, model crash, actuator not answering)

## Sprint 5 — Backend and history (W7)

- [ ] SQLite schema: inspections (time, result, class, confidence, image path), alerts
- [ ] FastAPI: KPIs, history (filter by date / result), alerts, health
- [ ] Live stream (MJPEG or WebSocket) of annotated frames
- [ ] API tests

## Sprint 6 — Dashboard (W8)

- [ ] Live video
- [ ] OK / NOK counters and defect rate
- [ ] History table + CSV export
- [ ] Alerts (e.g. defect rate above threshold over the last N parts, camera lost, actuator error)

## Sprint 7 — Real hardware (W9–W10)

- [ ] Arduino/ESP32 firmware: serial protocol → servo, with acknowledgement
- [ ] Serial driver in `actuator/`
- [ ] Mechanical test bench: camera mount, lighting, conveyor or manual slide, servo pusher
- [ ] End-to-end test on real parts, latency measured
- [ ] (Optional) Run on Raspberry Pi, FPS measured

## Sprint 8 — Report and demo (W11–W12)

- [ ] Results chapter: model metrics, end-to-end latency, throughput, limits stated plainly
- [ ] Demo video
- [ ] Report written and proofread
- [ ] Presentation slides
- [ ] Repository cleaned up; make public if the supervisor agrees (add a licence then)

## Later / if time allows

- [ ] Anomaly detection model (train on OK parts only) compared with YOLO
- [ ] Several cameras / several defect types
- [ ] Docker packaging
