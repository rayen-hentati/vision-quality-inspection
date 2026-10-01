# Vision Quality Inspection — PFA

Camera + YOLO detects defective parts on a production line, sends a reject signal to a
PLC / microcontroller, and a dashboard supervises it. See `README.md`, `ROADMAP.md`,
`docs/architecture.md`.

## Rules

1. **Hardware behind interfaces.** Camera = `FrameSource`, actuator = `ActuatorDriver`.
   Only driver files talk to serial ports, Modbus or cameras. Simulated drivers are the default.
2. **One verdict per part**, not per frame.
3. **Fail-safe**: a part is never silently passed when the vision side fails or is unsure;
   failures raise an alert. Software is never presented as an emergency stop.
4. **Honest metrics**: test set never used for training or threshold tuning; report limits plainly.
5. **No large files in git**: datasets, raw videos, model weights over a few MB stay out
   (`.gitignore`); `training/README.md` says where they come from and their licence.
6. Code, comments, identifiers and commit messages in English.
7. Update `ROADMAP.md` checkboxes and `docs/journal.md` as work lands.
8. Small commits, one concern each. Repo stays **private** until the supervisor agrees.

## Stack

Python 3.11, OpenCV, Ultralytics YOLO, FastAPI, SQLite, pytest; dashboard React or Streamlit
(Sprint 0 decision); Arduino/ESP32 (serial) or OpenPLC / Factory I/O (Modbus TCP).
