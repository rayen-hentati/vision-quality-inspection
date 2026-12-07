"""Ultralytics YOLO training & held-out test evaluation CLI (run once dataset/GPU ready)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train or evaluate YOLO bottle inspection model")
    parser.add_argument("--data", type=Path, default=Path("datasets/bottles_v1/data.yaml"))
    parser.add_argument("--model", type=str, default="yolo11n.pt")
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--eval-only", action="store_true", help="Evaluate weights on held-out test split only")
    parser.add_argument("--report-out", type=Path, default=Path("training/reports/test_metrics.json"))
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.data.exists():
        raise FileNotFoundError(f"Dataset YAML not found: {args.data}. Run training/build_dataset.py first.")

    from ultralytics import YOLO  # type: ignore

    model = YOLO(args.model)
    if not args.eval_only:
        model.train(data=str(args.data), epochs=args.epochs, imgsz=args.imgsz, batch=args.batch)

    metrics = model.val(data=str(args.data), split="test", imgsz=args.imgsz)
    summary = {
        "model": args.model,
        "precision": float(metrics.box.mp),
        "recall": float(metrics.box.mr),
        "map50": float(metrics.box.map50),
        "map50_95": float(metrics.box.map),
    }
    args.report_out.parent.mkdir(parents=True, exist_ok=True)
    args.report_out.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
