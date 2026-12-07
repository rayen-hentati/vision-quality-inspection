# Weekly journal

One entry per week, newest at the top. Keep it short and honest: it is the raw material
for the report and for supervisor meetings.

Template:

```
## Week N — YYYY-MM-DD

**Done**
-
**Problems / blockers**
-
**Decisions** (and why)
-
**Next week**
-
**Hours spent**: ~
```

---

## Week 2 — 2026-12-07

**Done**
- Implemented full end-to-end software architecture across `vision/`, `actuator/`, `backend/`, `firmware/`, and `dashboard/`:
  - `FrameSource` (`SyntheticConveyorSource`, `VideoFileSource`, `WebcamSource`) & `Detector` (`SyntheticBottleDetector`, `YoloDetector`).
  - `TriggerZoneEvaluator` guaranteeing one OK/NOK verdict per bottle plus fail-safe NOK alerts on stale/low-confidence/broken inference.
  - `ActuatorDriver` (`SimActuatorDriver`, `SerialActuatorDriver`, `ModbusActuatorDriver`), `RejectScheduler`, and ESP32 servo firmware sketch.
  - FastAPI + SQLite backend (`backend/app.py`, `backend/store.py`) and React + TypeScript supervision HMI (`dashboard/`).
  - Unit and API integration test suite covering trigger zone hysteresis, reject scheduling, fail-safe alerts, and HTTP/CSV/JPEG endpoints.

**Decisions**
- Built a deterministic OpenCV `SyntheticConveyorSource` + `SyntheticBottleDetector` pair so the complete supervision loop, HMI dashboard, and CI tests work cleanly without requiring GPU weights or physical hardware.

**Next**
- Capture local bottle photos on fixed bench lighting, fine-tune YOLO (`training/train_yolo.py`), and measure real bench latency & confusion matrix on held-out parts.

---

## Week 1 — 2026-10-02 (in progress)

**Done**
- Two public datasets found on Roboflow Universe and downloaded (VisionPack bottle-cap,
  MIT; Bottle Defect Detection, CC BY 4.0).
- `training/build_dataset.py` merges them into our 5 classes; documented in
  `training/README.md`.

**Problems / blockers**
- VisionPack had no downloadable version: forked into our workspace and exported.
- Bottle Defect's "716 images" are 262 originals + augmented copies.
- `cap_tilted` has only 66 training boxes; validation is tiny for `label` / `bottle`.

**Decisions** (and why)
- Merge on the PC with a script rather than in Roboflow: free, repeatable, explainable.
- Five classes: `cap_ok`, `cap_missing`, `cap_tilted`, `label`, `bottle`. "Label
  missing" = a bottle with no label inside it (no source labels it directly).
- Images with a dropped class are skipped entirely; `crumbled` mapped to `bottle`
  instead of dropped (dropping it removed almost half of that dataset).

**Next**
- Get bottles, photograph them (tilted caps first).
- Sprint 2: first YOLO training on the merged dataset.

---

## Week 0 — 2026-10-01

**Done**
- Topic defined: vision-based quality inspection with an AI model, reject signal to a
  PLC / microcontroller, supervision dashboard.
- Private GitHub repository created with README, roadmap and this journal.

- Python 3.11 environment and pytest smoke test working.

**Problems / blockers**
- Deadline not fixed yet; team and supervisor still to fill in.
- Scope and defect types still to be confirmed by the supervisor.

**Decisions** (and why)
- Part: small plastic bottles with a cap; defects `cap_missing`, `cap_tilted`,
  `label_missing`. Cheap, defects are easy to make on purpose and clearly visible, and a
  servo can push a bottle off easily.
- Dashboard: React (Vite + TypeScript) rather than Streamlit: live video and real-time
  alerts are much simpler.
- Simulation: recorded videos of the real bottles for the vision side (the model sees the
  same parts it was trained on) + OpenPLC over Modbus TCP for the reject signal (free).
  Factory I/O optional, only to illustrate a conveyor in the demo (paid, and its sensors
  do not give real camera images).
- Training on the laptop GPU (RTX 4050, 6 GB).
- Simulation first, real hardware at the end: the model and the software can be tested
  without the bench.
- Every hardware piece (camera, actuator) sits behind an interface, so switching from
  simulation to real hardware means adding one driver, not rewriting the code.

**Next week**
- Meet the supervisor: validate scope, part and defect types.
- Get the bottles, set up the photo spot, start collecting images.

**Hours spent**: ~2
