"""
Multi-Small-Ball Target Recognition and Spatial Localization System

This package provides a complete pipeline for detecting and localizing colored balls
in images using traditional computer vision methods.

Modules:
--------
- calibration: Camera intrinsic calibration
- detection: Ball detection using Hough transform and contours
- classification: Color classification in HSV space
- localization: 3D spatial position estimation
- main: Main processing pipeline

Author: Code Writer
Date: 2026-01-04
"""

__version__ = "1.0.0"
__author__ = "Code Writer"

from .calibration import CameraCalibration
from .detection import BallDetector
from .classification import ColorClassifier
from .localization import SpatialLocalizer

__all__ = [
    'CameraCalibration',
    'BallDetector',
    'ColorClassifier',
    'SpatialLocalizer'
]
