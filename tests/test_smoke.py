"""Smoke test: the environment has the right Python and OpenCV works."""

import sys

import cv2
import numpy as np


def test_python_version() -> None:
    assert sys.version_info[:2] == (3, 11)


def test_opencv_processes_an_image() -> None:
    image = np.zeros((10, 10, 3), dtype=np.uint8)
    image[:, :5] = (255, 255, 255)

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    assert gray.shape == (10, 10)
    assert gray[0, 0] == 255 and gray[0, 9] == 0
