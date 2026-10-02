"""Merge the public bottle datasets into one YOLO dataset with our own classes.

Sources (see training/README.md), extracted under datasets/raw/:
  - visionpack-v1     VisionPack "bottle-cap" v1 (MIT)
  - bottle-defect-v2  "Bottle Defect Detection" v2 (CC BY 4.0)

An image that contains a dropped class is skipped entirely: deleting only its box would
leave an unlabelled object in the picture, which teaches the model it is background.
The original train / valid / test splits are kept as they are.

Usage:  python training/build_dataset.py [--force]
"""

from __future__ import annotations

import argparse
import ast
import shutil
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "datasets" / "raw"
OUT_DIR = ROOT / "datasets" / "bottles_v1"

CLASSES = ["cap_ok", "cap_missing", "cap_tilted", "label", "bottle"]
SPLITS = ("train", "valid", "test")
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}


@dataclass(frozen=True)
class Source:
    prefix: str  # added to output file names, so two sources never collide
    folder: str  # folder under datasets/raw
    class_map: dict[str, str | None]  # original class -> our class; None = skip the image


SOURCES = [
    Source(
        "vp",
        "visionpack-v1",
        {
            "Good Cap": "cap_ok",
            "No Cap": "cap_missing",
            "Loose Cap": "cap_tilted",
            "Broken Cap": None,
            "Broken Ring": None,
        },
    ),
    Source(
        "bd",
        "bottle-defect-v2",
        {
            "cap": "cap_ok",
            "no-cap": "cap_missing",
            "label": "label",
            "not-crumbled": "bottle",
            "crumbled": "bottle",
        },
    ),
]


@dataclass
class Stats:
    images: Counter  # (split, source prefix) -> images kept
    skipped: Counter  # (split, source prefix) -> images skipped
    boxes: Counter  # (split, class name) -> boxes


def read_names(data_yaml: Path) -> list[str]:
    """Class names from a Roboflow data.yaml (one-line `names: [...]`)."""
    for line in data_yaml.read_text(encoding="utf-8").splitlines():
        if line.startswith("names:"):
            return list(ast.literal_eval(line.split(":", 1)[1].strip()))
    raise ValueError(f"no 'names:' line in {data_yaml}")


def remap_label(text: str, names: list[str], class_map: dict[str, str | None]) -> list[str] | None:
    """Label lines rewritten with our class ids, or None if the image must be skipped."""
    lines = []
    for line in text.splitlines():
        parts = line.split()
        if not parts:
            continue
        target = class_map[names[int(parts[0])]]
        if target is None:
            return None
        lines.append(" ".join([str(CLASSES.index(target)), *parts[1:]]))
    return lines


def check_source(source: Source, names: list[str]) -> None:
    """Refuse a source whose classes do not match the mapping exactly."""
    if set(names) != set(source.class_map):
        raise ValueError(
            f"{source.folder}: classes {sorted(names)} do not match the mapping "
            f"{sorted(source.class_map)}"
        )
    unknown = {v for v in source.class_map.values() if v is not None} - set(CLASSES)
    if unknown:
        raise ValueError(f"{source.folder}: mapped to unknown classes {sorted(unknown)}")


def build(raw_dir: Path, out_dir: Path, sources: list[Source]) -> Stats:
    stats = Stats(Counter(), Counter(), Counter())
    for split in SPLITS:
        (out_dir / split / "images").mkdir(parents=True, exist_ok=True)
        (out_dir / split / "labels").mkdir(parents=True, exist_ok=True)

    for source in sources:
        src_root = raw_dir / source.folder
        names = read_names(src_root / "data.yaml")
        check_source(source, names)
        for split in SPLITS:
            images_dir = src_root / split / "images"
            if not images_dir.is_dir():
                continue
            for image in sorted(images_dir.iterdir()):
                if image.suffix.lower() not in IMAGE_SUFFIXES:
                    continue
                label_file = src_root / split / "labels" / f"{image.stem}.txt"
                text = label_file.read_text(encoding="utf-8") if label_file.exists() else ""
                lines = remap_label(text, names, source.class_map)
                if lines is None:
                    stats.skipped[split, source.prefix] += 1
                    continue
                stem = f"{source.prefix}_{image.stem}"
                shutil.copy2(image, out_dir / split / "images" / f"{stem}{image.suffix}")
                (out_dir / split / "labels" / f"{stem}.txt").write_text(
                    "\n".join(lines) + ("\n" if lines else ""), encoding="utf-8"
                )
                stats.images[split, source.prefix] += 1
                for line in lines:
                    stats.boxes[split, CLASSES[int(line.split()[0])]] += 1

    (out_dir / "data.yaml").write_text(
        "# Generated by training/build_dataset.py -- do not edit by hand.\n"
        "train: train/images\n"
        "val: valid/images\n"
        "test: test/images\n"
        f"nc: {len(CLASSES)}\n"
        f"names: {CLASSES}\n",
        encoding="utf-8",
    )
    return stats


def print_report(stats: Stats, sources: list[Source]) -> None:
    print(f"{'split':<6} " + " ".join(f"{s.prefix + ' kept':>8} {s.prefix + ' skip':>8}" for s in sources))
    for split in SPLITS:
        row = " ".join(
            f"{stats.images[split, s.prefix]:>8} {stats.skipped[split, s.prefix]:>8}" for s in sources
        )
        print(f"{split:<6} {row}")
    print()
    print(f"{'class':<12} " + " ".join(f"{split:>6}" for split in SPLITS) + f" {'total':>6}")
    for name in CLASSES:
        counts = [stats.boxes[split, name] for split in SPLITS]
        print(f"{name:<12} " + " ".join(f"{c:>6}" for c in counts) + f" {sum(counts):>6}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--force", action="store_true", help=f"rebuild {OUT_DIR.name} if it exists")
    args = parser.parse_args()

    if OUT_DIR.exists():
        if not args.force:
            print(f"{OUT_DIR} already exists; use --force to rebuild it.", file=sys.stderr)
            return 1
        shutil.rmtree(OUT_DIR)

    stats = build(RAW_DIR, OUT_DIR, SOURCES)
    print_report(stats, SOURCES)
    print(f"\nWritten to {OUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
