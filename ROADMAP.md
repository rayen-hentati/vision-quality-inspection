# Roadmap

Weeks are relative (W1 = first working week, starting 2026-10-01). Deadline to be decided;
adjust the weeks once it is known.
Tick a box only when the item works **and** is committed.

## Sprint 0 — Setup and decisions (W1)

- [x] Repository created, README, roadmap, journal
- [x] Student & institution details updated in README
- [ ] Validate physical bench scope with the supervisor (camera mount, lighting, final bottle batch)
- [x] Choose the part and the defect types: small bottles with cap — `cap_missing`, `cap_tilted`, `label_missing`
- [x] Decide dashboard tech: React (Vite + TypeScript) — live stream and real-time alerts are simpler than in Streamlit
- [x] Decide simulation tool: synthetic conveyor + recorded videos of real bottles for vision + OpenPLC (Modbus TCP) for reject
- [x] Python 3.11 venv, `requirements.txt`, pytest running

## Sprint 1 — Dataset (W2–W3)

- [x] Public datasets merged into our 5 classes (`cap_ok`, `cap_missing`, `cap_tilted`, `label`, `bottle`): VisionPack + Bottle Defect Detection, see `training/README.md`
- [ ] Buy / collect bottles (~10–20 of the same model) and set up a fixed photo spot (same background, same lighting)
- [ ] Collect images: a few hundred photos per class, varied positions (note any public data and its licence in `training/README.md`)
- [ ] Label the classes (Roboflow, CVAT or Label Studio)
- [ ] Train / val / test split, fixed and documented
- [ ] Record 3+ test videos of parts passing (the repeatable "simulation")

## Sprint 2 — Model (W3–W4)

- [x] YOLO training & held-out test evaluation CLI (`training/train_yolo.py`)
- [ ] Baseline YOLO training & test-set metrics (`yolo11n`) saved in `training/reports/` once local bottle photos are labelled
- [ ] Choose the confidence threshold justified on real validation data
- [ ] Measure inference time on the PC (and later on the Raspberry Pi)

## Sprint 3 — Vision pipeline (W5)

- [x] `FrameSource` interface: synthetic conveyor, webcam, video file (`vision/frame_source.py`)
- [x] Inference loop + OK/NOK decision per part (`TriggerZoneEvaluator`, one decision per bottle crossing the trigger zone)
- [x] Annotated output frames (`vision/annotate.py`)
- [x] Unit tests for the decision logic and fail-safe guards (`tests/test_decision_and_failsafe.py`)

## Sprint 4 — Actuator, simulated (W6)

- [x] `ActuatorDriver` interface + simulated driver (`actuator/driver.py`)
- [x] Reject scheduler: delay = camera-to-ejector distance / conveyor speed (`actuator/scheduler.py`)
- [x] Modbus TCP (`ModbusActuatorDriver`) & serial driver code implemented (live bench / OpenPLC integration next)
- [x] Fail-safe behaviour defined and tested (`ACTUATOR_NO_ACK` alert + `system_failsafe` NOK on stale/failed frames)

## Sprint 5 — Backend and history (W7)

- [x] SQLite schema: inspections (time, result, defect classes, confidence, reject sent/ack), alerts (`backend/store.py`)
- [x] FastAPI: KPIs, history (filter by verdict), alerts, CSV export, simulation trigger, health (`backend/app.py`)
- [x] Live stream (JPEG frame + MJPEG multipart endpoint) of annotated frames
- [x] API tests (`tests/test_pipeline_and_api.py`)

## Sprint 6 — Dashboard (W8)

- [x] Live annotated feed & simulation trigger (`dashboard/src/App.tsx`)
- [x] OK / NOK counters and defect rate KPI cards
- [x] History table + verdict filters + CSV export
- [x] Fail-safe alerts panel

## Sprint 7 — Real hardware (W9–W10)

- [x] Arduino/ESP32 firmware: serial protocol → servo, with `ACK:<id>` & `PING`/`PONG` (`firmware/esp32_reject_servo/esp32_reject_servo.ino`)
- [x] Serial driver implemented in `actuator/driver.py` (`SerialActuatorDriver`)
- [ ] Mechanical test bench: camera mount, lighting, conveyor or manual slide, servo pusher
- [ ] End-to-end test on real parts, latency measured
- [ ] (Optional) Run on Raspberry Pi, FPS measured

## Sprint 8 — Report and demo (W11–W12)

- [ ] Results chapter: model metrics, end-to-end latency, throughput, limits stated plainly
- [ ] Demo video
- [ ] Report written and proofread
- [ ] Presentation slides
- [x] Repository cleaned up, documented, MIT licensed, and published

## Later / if time allows

- [ ] Anomaly detection model (train on OK parts only) compared with YOLO
- [ ] Several cameras / several defect types
- [ ] Docker packaging
