# Vision-Based Quality Inspection

PFA (Projet de Fin d'Année) — ING GII.

A camera watches parts passing on a production line. An AI model (YOLO) classifies each
part as **OK** or **NOK** (defective) in real time. For a NOK part, the system sends a
**reject signal** to a PLC / microcontroller, which drives an actuator (servo / pusher)
that ejects the part. A web **supervision dashboard** shows the live video, OK/NOK counts,
defect rate, inspection history and alerts.

**Inspected part**: small plastic bottles (~33 cl) with a cap. Defect types (to confirm
with the supervisor):

| Class | Meaning |
|---|---|
| OK | cap present and straight, label present |
| `cap_missing` | no cap |
| `cap_tilted` | cap loose / not straight |
| `label_missing` | no label |

Simulation first (recorded videos of real bottles + OpenPLC), real hardware at the end.

| | |
|---|---|
| Student | Rayen El Hentati |
| Team | _[alone / with …]_ |
| Supervisor | _[name]_ |
| Deadline | to be decided |
| Status | Sprint 0 — project setup |

## Architecture (overview)

```
 Frame source            Vision service                     Actuator side
┌──────────────┐   ┌───────────────────────────┐   ┌─────────────────────────────┐
│ USB webcam   │   │ capture → YOLO inference  │   │ ActuatorDriver interface:   │
│ video file   │──▶│ → decision (OK / NOK)     │──▶│  sim | serial (Arduino/ESP32)│
│ Factory I/O  │   │ → reject scheduler        │   │  | Modbus TCP (OpenPLC /     │
└──────────────┘   │   (camera→ejector delay)  │   │    Factory I/O)  → servo     │
                   └────────────┬──────────────┘   └─────────────────────────────┘
                                │ results + annotated frames
                                ▼
                   ┌───────────────────────────┐      ┌───────────────────────┐
                   │ FastAPI backend + SQLite  │◀────▶│ Dashboard (browser)   │
                   │ REST + WebSocket + MJPEG  │      │ live video, KPIs,     │
                   └───────────────────────────┘      │ history, alerts       │
                                                      └───────────────────────┘
```

Details: [docs/architecture.md](docs/architecture.md).

## Stack

| Layer | Choice |
|---|---|
| Vision | Python 3.11, OpenCV, Ultralytics YOLO |
| Compute | Laptop with NVIDIA RTX 4050 (6 GB) for training and inference; Raspberry Pi as an option at the end (to be measured) |
| Camera | USB webcam (+ recorded videos for repeatable tests) |
| Actuator | Simulation: OpenPLC over Modbus TCP. Hardware: Arduino/ESP32 over serial; servo pusher |
| Backend | FastAPI, SQLite (inspection history) |
| Dashboard | React (Vite) + TypeScript |
| Tests | pytest |

## Repository layout (planned)

```
.
├── README.md  ROADMAP.md  CLAUDE.md  pyproject.toml  requirements*.txt
├── docs/            architecture.md, journal.md (weekly progress), report material
├── vision/          capture, inference, decision, reject scheduler
├── actuator/        ActuatorDriver interface + sim / serial / modbus drivers
├── firmware/        Arduino / ESP32 sketch (serial protocol → servo)
├── backend/         FastAPI app, SQLite models, API
├── dashboard/       web UI
├── training/        dataset notes, training scripts, metrics (no raw datasets committed)
└── tests/
```

Folders are created as each sprint needs them.

## Progress

- Plan and checkboxes: [ROADMAP.md](ROADMAP.md)
- Weekly journal: [docs/journal.md](docs/journal.md)

## Running

Requires Python 3.11 (Windows / PowerShell shown).

```
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest
```

Only a smoke test exists so far (Sprint 0).
