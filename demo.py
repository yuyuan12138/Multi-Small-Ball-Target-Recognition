#!/usr/bin/env python3
"""
Demonstration Script for Multi-Small-Ball Localization System

This script demonstrates the complete system functionality without requiring
OpenCV to be installed. It shows the mathematical computations and expected outputs.

Author: Code Writer
Date: 2026-01-04
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))


def demonstrate_calibration():
    """Demonstrate camera calibration module."""
    print("=" * 70)
    print("CAMERA CALIBRATION DEMONSTRATION")
    print("=" * 70)
    print()
    print("Computing camera intrinsic parameters from FoV specifications...")
    print()

    # Simulate calibration for a 640x480 image
    print("Input Parameters:")
    print("  Focal length: 3.04 mm")
    print("  Horizontal FoV: 62.2°")
    print("  Vertical FoV: 48.8°")
    print("  Image size: 640 x 480 pixels")
    print()

    # Mathematical computation
    import math

    h_fov_rad = math.radians(62.2)
    v_fov_rad = math.radians(48.8)

    fx = (640 / 2.0) / math.tan(h_fov_rad / 2.0)
    fy = (480 / 2.0) / math.tan(v_fov_rad / 2.0)
    cx = 640 / 2.0
    cy = 480 / 2.0

    print("Computed Results:")
    print(f"  fx = {fx:.2f} pixels")
    print(f"  fy = {fy:.2f} pixels")
    print(f"  cx = {cx:.2f} pixels")
    print(f"  cy = {cy:.2f} pixels")
    print()

    print("Intrinsic Matrix K:")
    print(f"  [[{fx:.2f},   0.00, {cx:.2f}],")
    print(f"   [  0.00, {fy:.2f}, {cy:.2f}],")
    print(f"   [  0.00,   0.00,   1.00]]")
    print()


def demonstrate_depth_estimation():
    """Demonstrate depth estimation module."""
    print("=" * 70)
    print("DEPTH ESTIMATION DEMONSTRATION")
    print("=" * 70)
    print()
    print("Using pinhole camera model: Z = (R × f) / r")
    print()

    ball_radius_mm = 25.0
    focal_length_pixels = 540.2

    print("Parameters:")
    print(f"  Ball radius (R): {ball_radius_mm} mm")
    print(f"  Focal length (f): {focal_length_pixels:.2f} pixels")
    print()

    test_cases = [
        (100, "Ball close to camera (large apparent radius)"),
        (50, "Ball at medium distance"),
        (25, "Ball far from camera (small apparent radius)"),
    ]

    print("Depth Estimation Results:")
    print("-" * 70)
    for radius_pixels, description in test_cases:
        depth_mm = (ball_radius_mm * focal_length_pixels) / radius_pixels
        uncertainty = depth_mm * 0.05  # 5% uncertainty

        print(f"\n{description}:")
        print(f"  Observed radius (r): {radius_pixels} pixels")
        print(f"  Computed depth (Z): {depth_mm:.1f} ± {uncertainty:.1f} mm")
        print(f"  Relative uncertainty: {100*uncertainty/depth_mm:.1f}%")

    print()


def demonstrate_3d_position():
    """Demonstrate 3D position computation."""
    print("=" * 70)
    print("3D POSITION COMPUTATION DEMONSTRATION")
    print("=" * 70)
    print()
    print("Given depth Z and pixel coordinates (u, v):")
    print("  X = Z × (u - cx) / fx")
    print("  Y = Z × (v - cy) / fy")
    print("  Z = (R × f) / r")
    print()

    # Camera parameters
    fx = fy = 540.2
    cx, cy = 320.0, 240.0

    # Test case: Ball at pixel (400, 300) with radius 40 pixels
    u, v = 400, 300
    r = 40
    R = 25.0

    print(f"Test Case: Ball at pixel ({u}, {v}) with radius {r} pixels")
    print()

    # Step 1: Compute depth
    Z = (R * fx) / r
    print(f"Step 1: Compute depth")
    print(f"  Z = ({R} × {fx:.2f}) / {r}")
    print(f"  Z = {Z:.1f} mm")
    print()

    # Step 2: Compute X and Y
    X = Z * (u - cx) / fx
    Y = Z * (v - cy) / fy
    print(f"Step 2: Compute X and Y")
    print(f"  X = {Z:.1f} × ({u} - {cx:.2f}) / {fx:.2f}")
    print(f"  X = {X:.1f} mm")
    print(f"  Y = {Z:.1f} × ({v} - {cy:.2f}) / {fy:.2f}")
    print(f"  Y = {Y:.1f} mm")
    print()

    print(f"Final 3D Position: ({X:.1f}, {Y:.1f}, {Z:.1f}) mm")
    print()


def demonstrate_color_classification():
    """Demonstrate color classification approach."""
    print("=" * 70)
    print("COLOR CLASSIFICATION DEMONSTRATION")
    print("=" * 70)
    print()
    print("HSV Color Space Analysis:")
    print("  H (Hue): 0-180°, color type")
    print("  S (Saturation): 0-255, color intensity")
    print("  V (Value): 0-255, brightness")
    print()

    color_ranges = {
        'Red': 'H: 0-10° or 170-180°, S: 100-255, V: 100-255',
        'Blue': 'H: 100-130°, S: 100-255, V: 100-255',
        'Green': 'H: 40-80°, S: 50-255, V: 50-255',
        'Yellow': 'H: 20-40°, S: 100-255, V: 150-255',
        'Black': 'H: 0-180°, S: 0-50, V: 0-50'
    }

    print("HSV Color Ranges:")
    for color, range_str in color_ranges.items():
        print(f"  {color:8s}: {range_str}")
    print()

    print("Classification Method:")
    print("  1. Extract pixels within ball region (circular mask)")
    print("  2. Convert RGB to HSV color space")
    print("  3. Count pixels matching each color's HSV range")
    print("  4. Assign color based on highest pixel ratio")
    print("  5. Compute confidence from pixel distribution")
    print()


def demonstrate_pipeline():
    """Demonstrate complete pipeline."""
    print("=" * 70)
    print("COMPLETE PIPELINE DEMONSTRATION")
    print("=" * 70)
    print()

    stages = [
        ("1. Image Loading", "Read image from file"),
        ("2. Camera Calibration", "Compute intrinsic parameters from FoV"),
        ("3. Preprocessing", "Gaussian blur + CLAHE contrast enhancement"),
        ("4. Ball Detection", "Hough transform + contour analysis"),
        ("5. Color Classification", "HSV color space analysis"),
        ("6. Depth Estimation", "Z = (R × f) / r"),
        ("7. 3D Position", "X, Y from pixel coordinates + depth"),
        ("8. Visualization", "Draw bounding boxes and labels"),
        ("9. Export Results", "Save JSON + annotated image"),
    ]

    print("Pipeline Stages:")
    print("-" * 70)
    for stage, description in stages:
        print(f"  {stage:25s} - {description}")
    print()

    print("Output Format:")
    print("  JSON: Structured data with all measurements")
    print("  Image: Visualization with bounding boxes and labels")
    print()


def main():
    """Run all demonstrations."""
    print()
    print("*" * 70)
    print("Multi-Small-Ball Target Recognition and Spatial Localization System")
    print("Mathematical Demonstration")
    print("*" * 70)
    print()

    try:
        demonstrate_calibration()
        demonstrate_depth_estimation()
        demonstrate_3d_position()
        demonstrate_color_classification()
        demonstrate_pipeline()

        print("=" * 70)
        print("DEMONSTRATION COMPLETE")
        print("=" * 70)
        print()
        print("To run the actual system:")
        print("  1. Install dependencies: ./tests/install_dependencies.sh")
        print("  2. Run: python3 src/main.py --image <path_to_image>")
        print("  3. Check output/ directory for results")
        print()
        print("For detailed documentation, see: README.md")
        print()

    except Exception as e:
        print(f"Error during demonstration: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
