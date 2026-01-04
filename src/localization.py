"""
Spatial Localization Module

This module computes the 3D spatial position of detected balls using camera geometry.

Mathematical Model:
------------------
For a sphere of known radius R, observed as a circle with radius r in the image:

1. Depth estimation (Z):
   Using the pinhole camera model and similar triangles:

       Z = (R * f) / r

   Where:
   - Z: Distance from camera to ball center (depth)
   - R: Actual ball radius (known, in mm)
   - f: Camera focal length (in pixels)
   - r: Observed ball radius in image (in pixels)

2. 3D Position (X, Y, Z):
   Once depth Z is known, we can compute X and Y using pixel coordinates:

       X = Z * (u - cx) / fx
       Y = Z * (v - cy) / fy

   Where:
   - (u, v): Pixel coordinates of ball center
   - (cx, cy): Principal point (image center)
   - fx, fy: Focal lengths in pixels

Coordinate System:
-----------------
Camera coordinate system:
- X: Horizontal (right is positive)
- Y: Vertical (down is positive in image coordinates, up is positive in camera coordinates)
- Z: Depth (forward from camera is positive)

Uncertainty Estimation:
----------------------
Uncertainty in depth estimation comes from:
1. Pixel measurement error (σ_r) in radius estimation
2. Uncertainty in focal length (σ_f)
3. Uncertainty in ball radius (σ_R)

Using error propagation:

   σ_Z = Z * sqrt((σ_f/f)² + (σ_R/R)² + (σ_r/r)²)

For practical purposes, we use a simplified model:

   σ_Z = Z * ε

Where ε is the relative uncertainty factor (typically 5-10%).

Author: Code Writer
Date: 2026-01-04
"""

import numpy as np
from typing import Dict, List, Tuple
import logging
from calibration import CameraCalibration


class SpatialLocalizer:
    """
    Spatial localizer for computing 3D positions of detected balls.

    Attributes:
        ball_radius_mm (float): Known ball radius in millimeters
        uncertainty_factor (float): Base uncertainty factor (relative)
        include_pixel_uncertainty (bool): Whether to include pixel-based uncertainty
        include_radius_uncertainty (bool): Whether to include radius-based uncertainty
    """

    def __init__(self, config: Dict, calibration: CameraCalibration):
        """
        Initialize spatial localizer.

        Args:
            config: Configuration dictionary from config.yaml
            calibration: Camera calibration object
        """
        self.ball_radius_mm = config.get('ball', {}).get('radius_mm', 25.0)

        localization_config = config.get('localization', {})
        self.uncertainty_factor = localization_config.get('uncertainty_factor', 0.05)
        self.min_depth_mm = localization_config.get('min_depth_mm', 100)
        self.max_depth_mm = localization_config.get('max_depth_mm', 5000)
        self.include_pixel_uncertainty = localization_config.get(
            'include_pixel_uncertainty', True
        )
        self.include_radius_uncertainty = localization_config.get(
            'include_radius_uncertainty', True
        )

        self.calib = calibration

        logging.info(f"Spatial localizer initialized (ball radius: {self.ball_radius_mm} mm)")

    def compute_depth(
        self,
        radius_pixels: float,
        focal_length_pixels: float
    ) -> Tuple[float, float]:
        """
        Compute depth (Z) from observed radius.

        Mathematical derivation:
        -----------------------
        Using similar triangles in the pinhole camera model:

           R / Z = r / f

        Therefore:

           Z = (R * f) / r

        Where:
        - R: Actual ball radius (mm)
        - Z: Depth/distance from camera (mm)
        - r: Observed radius in image (pixels)
        - f: Focal length (pixels)

        Args:
            radius_pixels: Observed ball radius in pixels
            focal_length_pixels: Camera focal length in pixels

        Returns:
            Tuple of (depth_mm, uncertainty_mm)

        Raises:
            ValueError: If radius is invalid (zero or negative)
        """
        if radius_pixels <= 0:
            raise ValueError(f"Radius must be positive, got {radius_pixels}")

        # Compute depth using the pinhole model
        # Z = (R * f) / r
        depth_mm = (self.ball_radius_mm * focal_length_pixels) / radius_pixels

        # Compute uncertainty
        uncertainty_mm = self._compute_depth_uncertainty(
            depth_mm,
            radius_pixels,
            focal_length_pixels
        )

        logging.debug(
            f"Depth estimation: r={radius_pixels:.1f}px -> "
            f"Z={depth_mm:.1f}±{uncertainty_mm:.1f}mm"
        )

        return depth_mm, uncertainty_mm

    def _compute_depth_uncertainty(
        self,
        depth_mm: float,
        radius_pixels: float,
        focal_length_pixels: float
    ) -> float:
        """
        Compute depth uncertainty using error propagation.

        Uncertainty sources:
        1. Focal length uncertainty (typically small, ~1%)
        2. Ball radius uncertainty (manufacturing tolerance)
        3. Pixel measurement error (circle detection accuracy)

        Error propagation formula:
        --------------------------
        For Z = (R * f) / r:

           σ_Z = Z * sqrt((σ_f/f)² + (σ_R/R)² + (σ_r/r)²)

        Simplified model:
        -----------------
        We use a base uncertainty factor plus pixel-dependent uncertainty:

           σ_Z = Z * (ε_base + ε_pixel)

        Where ε_base accounts for calibration and physical uncertainties,
        and ε_pixel accounts for pixel measurement error.

        Args:
            depth_mm: Computed depth in mm
            radius_pixels: Observed radius in pixels
            focal_length_pixels: Focal length in pixels

        Returns:
            Uncertainty (standard deviation) in mm
        """
        # Base uncertainty (calibration, ball radius tolerance)
        base_uncertainty = self.uncertainty_factor

        # Pixel measurement uncertainty (typically 1-2 pixels)
        # Relative error: σ_r / r
        pixel_sigma = 1.5  # Assume 1.5 pixel measurement error
        relative_pixel_error = pixel_sigma / radius_pixels

        # Total relative uncertainty
        total_relative_uncertainty = base_uncertainty

        if self.include_pixel_uncertainty:
            total_relative_uncertainty += relative_pixel_error

        # Compute absolute uncertainty
        uncertainty_mm = depth_mm * total_relative_uncertainty

        return uncertainty_mm

    def compute_3d_position(
        self,
        center_pixel: Tuple[int, int],
        radius_pixels: float
    ) -> Dict:
        """
        Compute full 3D position of a ball.

        Process:
        --------
        1. Estimate depth Z from observed radius
        2. Compute X and Y using depth and pixel coordinates
        3. Estimate uncertainty for each dimension

        Mathematical model:
        ------------------
        Given pixel coordinates (u, v) and depth Z:

            X = Z * (u - cx) / fx
            Y = Z * (v - cy) / fy
            Z = (R * f) / r

        In camera coordinates:
        - X: Horizontal (right positive)
        - Y: Vertical (up positive in camera frame, but we use image convention)
        - Z: Depth (forward positive)

        Args:
            center_pixel: Ball center in pixels (u, v)
            radius_pixels: Observed radius in pixels

        Returns:
            Dictionary containing:
                - position_3d: (X, Y, Z) tuple in mm
                - position_3d_sigma: (σ_X, σ_Y, σ_Z) uncertainties in mm
                - depth_mm: Depth value
                - depth_uncertainty_mm: Depth uncertainty
        """
        u, v = center_pixel

        # Step 1: Compute depth (Z) using fx as reference
        # We use the average of fx and fy for robustness
        f_avg = (self.calib.fx + self.calib.fy) / 2.0
        depth_mm, depth_unc_mm = self.compute_depth(radius_pixels, f_avg)

        # Step 2: Compute X and Y using the pinhole model
        # X = Z * (u - cx) / fx
        # Y = Z * (v - cy) / fy

        x_mm = depth_mm * (u - self.calib.cx) / self.calib.fx
        y_mm = depth_mm * (v - self.calib.cy) / self.calib.fy
        z_mm = depth_mm

        # Step 3: Compute uncertainties
        # Uncertainty in X and Y comes from uncertainty in Z and pixel measurement
        # σ_X = |X| * (σ_Z/Z) + (Z/fx) * σ_u
        # σ_Y = |Y| * (σ_Z/Z) + (Z/fy) * σ_v

        pixel_sigma = 1.5  # Pixel measurement uncertainty

        x_unc_mm = abs(x_mm) * (depth_unc_mm / depth_mm) + \
                   (depth_mm / self.calib.fx) * pixel_sigma

        y_unc_mm = abs(y_mm) * (depth_unc_mm / depth_mm) + \
                   (depth_mm / self.calib.fy) * pixel_sigma

        z_unc_mm = depth_unc_mm

        position_3d = (x_mm, y_mm, z_mm)
        position_3d_sigma = (x_unc_mm, y_unc_mm, z_unc_mm)

        result = {
            'position_3d': position_3d,
            'position_3d_sigma': position_3d_sigma,
            'depth_mm': depth_mm,
            'depth_uncertainty_mm': depth_unc_mm
        }

        logging.debug(
            f"3D position: ({x_mm:.1f}, {y_mm:.1f}, {z_mm:.1f}) mm "
            f"± ({x_unc_mm:.1f}, {y_unc_mm:.1f}, {z_unc_mm:.1f}) mm"
        )

        return result

    def localize_batch(
        self,
        detections: List[Dict]
    ) -> List[Dict]:
        """
        Compute 3D positions for multiple detections.

        Args:
            detections: List of detection dictionaries

        Returns:
            Updated list with 3D position information added
        """
        for det in detections:
            try:
                position_info = self.compute_3d_position(
                    det['center'],
                    det['radius']
                )

                det['position_3d'] = position_info['position_3d']
                det['position_3d_sigma'] = position_info['position_3d_sigma']
                det['depth_mm'] = position_info['depth_mm']
                det['depth_uncertainty_mm'] = position_info['depth_uncertainty_mm']

                # Validate depth is within reasonable range
                if not (self.min_depth_mm <= det['depth_mm'] <= self.max_depth_mm):
                    logging.warning(
                        f"Depth {det['depth_mm']:.1f} mm outside reasonable range "
                        f"[{self.min_depth_mm}, {self.max_depth_mm}] mm"
                    )

            except Exception as e:
                logging.error(f"Error computing 3D position: {e}")
                det['position_3d'] = None
                det['position_3d_sigma'] = None
                det['depth_mm'] = None
                det['depth_uncertainty_mm'] = None

        return detections

    @staticmethod
    def format_position_output(position_3d: Tuple[float, float, float]) -> str:
        """
        Format 3D position for display.

        Args:
            position_3d: (X, Y, Z) tuple in mm

        Returns:
            Formatted string
        """
        x, y, z = position_3d
        return f"({x:.1f}, {y:.1f}, {z:.1f}) mm"


def test_localization():
    """
    Test function for spatial localization module.
    """
    from .calibration import CameraCalibration

    logging.basicConfig(level=logging.INFO)

    print("Testing spatial localization...")
    print("-" * 50)

    # Create camera calibration
    calib = CameraCalibration(
        focal_length_mm=3.04,
        horizontal_fov_deg=62.2,
        vertical_fov_deg=48.8,
        image_width=640,
        image_height=480
    )

    print(f"\nCamera Calibration:")
    print(f"  fx = {calib.fx:.2f} pixels")
    print(f"  fy = {calib.fy:.2f} pixels")
    print(f"  cx = {calib.cx:.2f} pixels")
    print(f"  cy = {calib.cy:.2f} pixels")

    # Create localizer
    config = {
        'ball': {'radius_mm': 25.0},
        'localization': {
            'uncertainty_factor': 0.05,
            'min_depth_mm': 100,
            'max_depth_mm': 5000,
            'include_pixel_uncertainty': True,
            'include_radius_uncertainty': True
        }
    }

    localizer = SpatialLocalizer(config, calib)

    # Test cases: balls at different positions and sizes
    test_cases = [
        # (center_x, center_y, radius_pixels, description)
        (320, 240, 50, "Ball at image center"),
        (160, 120, 100, "Ball close to camera (large radius)"),
        (480, 360, 25, "Ball far from camera (small radius)"),
        (100, 240, 40, "Ball on the left"),
        (540, 240, 40, "Ball on the right"),
    ]

    print(f"\nBall radius: {localizer.ball_radius_mm} mm")
    print(f"\nLocalization results:")
    print("-" * 80)

    for x, y, r, desc in test_cases:
        result = localizer.compute_3d_position((x, y), r)

        pos = result['position_3d']
        sigma = result['position_3d_sigma']

        print(f"\n{desc}:")
        print(f"  Image: center=({x}, {y}), radius={r}px")
        print(f"  3D Position:")
        print(f"    X = {pos[0]:.1f} ± {sigma[0]:.1f} mm")
        print(f"    Y = {pos[1]:.1f} ± {sigma[1]:.1f} mm")
        print(f"    Z = {pos[2]:.1f} ± {sigma[2]:.1f} mm")
        print(f"  Depth: {result['depth_mm']:.1f} mm "
              f"(±{result['depth_uncertainty_mm']:.1f} mm, "
              f"{100*result['depth_uncertainty_mm']/result['depth_mm']:.1f}%)")

    print("\n" + "-" * 80)
    print("Spatial localization test completed!")


if __name__ == "__main__":
    test_localization()
