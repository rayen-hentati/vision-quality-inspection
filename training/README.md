# Training data

The images are not committed (`datasets/` is in `.gitignore`). This file says where they
come from, under which licence, and how the training set is rebuilt.

## Sources

| Dataset | Author | Link | Licence | Original images |
|---|---|---|---|---|
| bottle-cap v1 | VisionPack | https://universe.roboflow.com/visionpack/bottle-cap-iuzcs-szcov | MIT | 639 (409 train / 116 valid / 114 test, no augmentation) |
| Bottle Defect Detection v2 | Object detections YOLO | https://universe.roboflow.com/object-detections-yolo/bottle-defect-detection-xmsco/dataset/2 | CC BY 4.0 | 262 (the 716 in the export include 454 augmented copies, train split only) |

VisionPack has no downloadable version on Roboflow Universe: it was forked into our
workspace and exported as version 1 (no preprocessing, no augmentation), 2026-10-01.
Bottle Defect Detection v2 was exported as published by its author (grayscale, stretched
to 640x640, train images x3 with rotation ±15°, brightness ±25 %, blur up to 3.8 px).

## Class mapping

| Source | Original class | Our class |
|---|---|---|
| VisionPack | Good Cap | `cap_ok` |
| VisionPack | No Cap | `cap_missing` |
| VisionPack | Loose Cap | `cap_tilted` |
| VisionPack | Broken Cap | dropped (whole image skipped) |
| VisionPack | Broken Ring | dropped (whole image skipped) |
| Bottle Defect | cap | `cap_ok` |
| Bottle Defect | no-cap | `cap_missing` |
| Bottle Defect | label | `label` |
| Bottle Defect | not-crumbled | `bottle` |
| Bottle Defect | crumbled | `bottle` |

- An image containing a dropped class is skipped entirely: removing only its box would
  leave an unlabelled object in the picture, which teaches the model it is background.
- `crumbled` (crushed bottle) is mapped to `bottle`, not dropped: most Bottle Defect
  images show several bottles and at least one crushed one, so dropping it removed 322 of
  716 images. A crushed bottle is still a bottle whose cap and label are checked; crushing
  itself is not one of our defects.
- There is no "label missing" box in any source. The verdict is derived: a `bottle`
  without a `label` inside it = label missing.

## Build

Extract the two Roboflow zips (YOLOv8 format) into `datasets/raw/visionpack-v1` and
`datasets/raw/bottle-defect-v2`, then:

    python training\build_dataset.py --force

Output: `datasets/bottles_v1/` with `data.yaml`, original splits kept, file names
prefixed `vp_` / `bd_` by source.

## Result

Images kept / skipped:

    split   vp kept  vp skip  bd kept  bd skip
    train       336       73      681        0
    valid        93       23       10        0
    test         77       37       25        0

Boxes per class:

    class         train  valid   test  total
    cap_ok          630     50     42    722
    cap_missing     491     37     32    560
    cap_tilted       66     17     35    118
    label           684      8     30    722
    bottle          843     11     31    885

## Known limits

- **Grayscale images**, while our webcam is in colour: either train and infer in
  grayscale, or add enough colour photos of our own. To decide in Sprint 2.
- **`cap_tilted` is weak**: 66 training boxes against 600+ for the other classes. Our own
  photos of tilted caps are the priority.
- **Small validation set** for `label` (8 boxes) and `bottle` (11): the Bottle Defect
  dataset only has 10 validation images.
- **Not our bottles, not our bench.** Two different cameras (VisionPack: cap close-ups;
  Bottle Defect: whole bottles). Numbers measured on these test splits do not say how the
  model performs on our line: the results reported in the PFA come from our own photos,
  never used for training.
- Bottle Defect's 262 originals appear 3 times in train (augmentation), so the train
  count overstates the variety of the data.
