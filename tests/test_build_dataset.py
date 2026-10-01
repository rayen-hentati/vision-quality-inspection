"""Tests for the dataset merge script (class remapping and skipped images)."""

from pathlib import Path

import pytest

from training.build_dataset import CLASSES, Source, build, check_source, read_names, remap_label

NAMES = ["Good Cap", "Broken Cap", "No Cap"]
CLASS_MAP = {"Good Cap": "cap_ok", "Broken Cap": None, "No Cap": "cap_missing"}


def test_remap_label_rewrites_class_ids_and_keeps_coordinates() -> None:
    lines = remap_label("0 0.5 0.5 0.2 0.2\n2 0.1 0.2 0.3 0.4\n", NAMES, CLASS_MAP)

    assert lines == [
        f"{CLASSES.index('cap_ok')} 0.5 0.5 0.2 0.2",
        f"{CLASSES.index('cap_missing')} 0.1 0.2 0.3 0.4",
    ]


def test_remap_label_skips_image_with_a_dropped_class() -> None:
    assert remap_label("0 0.5 0.5 0.2 0.2\n1 0.1 0.2 0.3 0.4\n", NAMES, CLASS_MAP) is None


def test_remap_label_keeps_an_empty_label_as_background() -> None:
    assert remap_label("", NAMES, CLASS_MAP) == []


def test_check_source_refuses_a_class_missing_from_the_mapping() -> None:
    source = Source("x", "x", {"Good Cap": "cap_ok"})

    with pytest.raises(ValueError, match="do not match"):
        check_source(source, ["Good Cap", "Other"])


def test_check_source_refuses_an_unknown_target_class() -> None:
    source = Source("x", "x", {"Good Cap": "cap_perfect"})

    with pytest.raises(ValueError, match="unknown classes"):
        check_source(source, ["Good Cap"])


def _make_source(root: Path) -> None:
    root.mkdir(parents=True)
    (root / "data.yaml").write_text(f"nc: 3\nnames: {NAMES}\n", encoding="utf-8")
    for split, stem, label in [
        ("train", "a", "0 0.5 0.5 0.2 0.2\n"),
        ("train", "b", "1 0.5 0.5 0.2 0.2\n"),
        ("test", "c", "2 0.5 0.5 0.2 0.2\n"),
    ]:
        (root / split / "images").mkdir(parents=True, exist_ok=True)
        (root / split / "labels").mkdir(parents=True, exist_ok=True)
        (root / split / "images" / f"{stem}.jpg").write_bytes(b"fake")
        (root / split / "labels" / f"{stem}.txt").write_text(label, encoding="utf-8")


def test_build_copies_kept_images_with_prefix_and_skips_dropped(tmp_path: Path) -> None:
    raw, out = tmp_path / "raw", tmp_path / "out"
    _make_source(raw / "src")

    stats = build(raw, out, [Source("s", "src", CLASS_MAP)])

    assert sorted(p.name for p in (out / "train" / "images").iterdir()) == ["s_a.jpg"]
    assert (out / "test" / "labels" / "s_c.txt").read_text() == f"{CLASSES.index('cap_missing')} 0.5 0.5 0.2 0.2\n"
    assert stats.skipped["train", "s"] == 1
    assert stats.boxes["train", "cap_ok"] == 1
    assert read_names(out / "data.yaml") == CLASSES
