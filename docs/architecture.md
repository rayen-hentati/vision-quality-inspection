# Architecture

Draft — refined as sprints go.

## Data flow

1. **Frame source** gives frames with a timestamp (`FrameSource`: webcam, video file,
   Factory I/O camera).
2. **Inference**: YOLO detects the part and any defect on each frame.
3. **Decision**: one verdict per *part*, not per frame. A part is decided when it crosses a
   trigger zone in the image (or by tracking it across frames). Verdict = NOK if a defect
   is detected above the confidence threshold.
4. **Reject scheduler**: the ejector is downstream of the camera, so the reject command is
   sent after `delay = distance(camera → ejector) / conveyor speed`.
5. **Actuator driver** (`ActuatorDriver`): `sim` (logs only), `serial` (Arduino / ESP32),
   `modbus` (OpenPLC / Factory I/O coil). Every command expects an acknowledgement.
6. **Storage**: each inspection is written to SQLite (time, verdict, class, confidence,
   snapshot path, reject sent / acknowledged).
7. **Backend** (FastAPI) serves KPIs, history, alerts and a live annotated stream.
8. **Dashboard** displays them.

## Interfaces (one per piece of hardware)

| Interface | Implementations | Chosen by |
|---|---|---|
| `FrameSource` | webcam, video file, (Factory I/O) | config |
| `ActuatorDriver` | sim, serial, modbus | config |

Switching from simulation to real hardware = change the config, not the code.

## Safety and fail-safe (to decide in Sprint 4)

- The software never replaces a real **emergency stop**: on a real line it is hard-wired.
- If the vision side is unsure or broken (camera lost, model error, frame too late),
  the part must not pass silently. Default proposal: treat the part as NOK (reject) and
  raise an alert; if the actuator does not acknowledge, raise an alert and ask the line to stop.
- A heartbeat between the vision service and the PLC / microcontroller detects a dead link.

## Metrics the report will need

- Model: precision and recall on NOK, confusion matrix (test set never used for training).
- System: end-to-end latency (frame captured → reject command acknowledged), FPS,
  parts per minute, false reject rate, missed defect rate on the test videos.
