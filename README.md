# Vision-Based Quality Inspection

PFA (Projet de Fin d'Année) — ING GII.

A camera watches parts passing on a production line. An AI model (YOLO) classifies each
part as **OK** or **NOK** (defective) in real time. For a NOK part, the system sends a
**reject signal** to a PLC / microcontroller, which drives an actuator (servo / pusher)
that ejects the part. A web **supervision dashboard** shows the live video, OK/NOK counts,
defect rate, inspection history and alerts.

Simulation first (recorded videos, Factory I/O, OpenPLC), real hardware at the end.

| | |
|---|---|
| Student | Rayen El Hentati |
| Team | _[alone / with …]_ |
| Supervisor | _[name]_ |
| Deadline | _[date]_ |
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
| Compute | PC first, Raspberry Pi as an option at the end (to be measured) |
| Camera | USB webcam (+ recorded videos for repeatable tests) |
| Actuator | Arduino/ESP32 over serial, or OpenPLC / Factory I/O over Modbus TCP; servo |
| Backend | FastAPI, SQLite (inspection history) |
| Dashboard | React (Vite) — or Streamlit, decided in Sprint 0 |
| Tests | pytest |

## Repository layout (planned)

```
.
├── README.md  ROADMAP.md  CLAUDE.md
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

Nothing to run yet (Sprint 0). Instructions are added here as soon as there is code.
