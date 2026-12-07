# Vision-Based Quality Inspection

**PFA (Projet de Fin d'Année) — Industrial Computer Engineering (ING GII) · ENET'Com Sfax**

Real-time industrial quality inspection pipeline that detects bottle cap & label defects on a conveyor line, computes **one fail-safe OK/NOK verdict per part** inside a trigger zone, schedules time-delayed reject pulses to a PLC or microcontroller actuator, and streams live annotated frames and KPIs to a React + FastAPI supervision HMI.

[![License: MIT](https://img.shields.io/badge/License-MIT-22D3EE?style=for-the-badge)](./LICENSE)
[![Python 3.11](https://img.shields.io/badge/Python-3.11-10B981?style=for-the-badge&logo=python&logoColor=white)](./pyproject.toml)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white)](./backend/app.py)
[![React + TypeScript](https://img.shields.io/badge/React-HMI_Dashboard-38BDF8?style=for-the-badge&logo=react&logoColor=white)](./dashboard/src/App.tsx)

---

## Defect Taxonomy & Metadata

| Class | Meaning |
|---|---|
| `OK` | Cap present & straight, product label present |
| `cap_missing` | Missing cap on bottle neck |
| `cap_tilted` | Loose or misaligned cap |
| `label_missing` | Bottle detected with no overlapping label |

| Field | Value |
|---|---|
| **Student** | Rayen El Hentati |
| **Institution** | ENET'Com Sfax (ING GII) |
| **Phase** | Software Simulation, Fail-Safe Pipeline, FastAPI + SQLite & React HMI Complete (Hardware Bench Integration Next) |
| **Live Portfolio** | [rayenhentati-portfolio.vercel.app](https://rayenhentati-portfolio.vercel.app) |

---

## Architecture Overview

```text
 FrameSource                    Vision & Decision                        ActuatorDriver
┌──────────────────────┐       ┌─────────────────────────────────┐      ┌──────────────────────────────┐
│ SyntheticConveyor    │       │ Detector (YOLO / Synthetic CV)  │      │ SimActuatorDriver (default)  │
│ VideoFileSource      │──────▶│ TriggerZoneEvaluator            │─────▶│ SerialActuatorDriver (ESP32) │
│ WebcamSource         │       │ (1 verdict / part + fail-safe)  │      │ ModbusActuatorDriver (PLC)   │
└──────────────────────┘       └───────────────┬─────────────────┘      └──────────────┬───────────────┘
                                               │ verdicts + alerts                     │ ACK / No-ACK alert
                                               ▼                                       ▼
                               ┌─────────────────────────────────┐      ┌──────────────────────────────┐
                               │ FastAPI + SQLite Store          │◀────▶│ React + TypeScript HMI       │
                               │ KPIs · History · MJPEG · CSV    │      │ Live Feed · Defect Charts    │
                               └─────────────────────────────────┘      └──────────────────────────────┘
```

See [`docs/architecture.md`](docs/architecture.md) for detailed timing, interface contracts, and fail-safe guarantees.

---

## Repository Structure

```text
vision-quality-inspection/
├── vision/
│   ├── frame_source.py        # FrameSource ABC + SyntheticConveyorSource, VideoFileSource, WebcamSource
│   ├── detector.py            # Detector ABC + YoloDetector & SyntheticBottleDetector
│   ├── decision.py            # TriggerZoneEvaluator (one verdict per part + stale/low-conf fail-safe)
│   ├── annotate.py            # Trigger-zone overlay, bounding boxes & JPEG encoding
│   └── pipeline.py            # End-to-end InspectionPipeline orchestrator
├── actuator/
│   ├── driver.py              # ActuatorDriver ABC + Sim, UART Serial & Modbus TCP drivers
│   └── scheduler.py           # RejectScheduler (delay = distance / speed + missing-ACK critical alert)
├── backend/
│   ├── store.py               # SQLite inspections & alerts persistence, KPIs & CSV export
│   └── app.py                 # FastAPI REST, MJPEG stream & synthetic batch simulation API
├── dashboard/                 # React + TypeScript + Vite supervision HMI
├── firmware/
│   └── esp32_reject_servo/    # ESP32/Arduino servo ejector sketch (PING/PONG & REJ:<id> -> ACK:<id>)
├── training/
│   ├── README.md              # Dataset sources, licence notes & class mapping
│   ├── build_dataset.py       # Reproducible VisionPack + Bottle Defect dataset merger
│   └── train_yolo.py          # Ultralytics YOLO training & held-out test split evaluation CLI
├── docs/                      # Architecture notes & weekly engineering journal
└── tests/                     # Pytest suite (pipeline, trigger zone, fail-safe, drivers, FastAPI API)
```

---

## Quick Start

### 1. Python Backend, Simulation & Tests

Requires Python 3.11:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest -v
```

Start the FastAPI backend locally:

```powershell
uvicorn backend.app:app --reload --port 8000
```

### 2. React Supervision HMI

```powershell
cd dashboard
npm install
npm run dev
```

Open the dashboard, click **Simulate Conveyor Batch** to stream annotated conveyor frames, inspect OK/NOK verdicts, verify fail-safe alerts, and export CSV reports.

### 3. Dataset Merge & YOLO Training (Optional GPU Stage)

See [`training/README.md`](training/README.md) to assemble `datasets/bottles_v1/` and run [`training/train_yolo.py`](training/train_yolo.py). Note: Physical conveyor bench metrics will be reported only after live bench measurements on non-training parts.
