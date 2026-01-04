"""
Camera Calibration Module

This module computes camera intrinsic parameters from hardware specifications.
Follows the pinhole camera model for geometric computations.

Mathematical Model:
------------------
The camera intrinsic matrix K is defined as:

    K = [[fx,  0,  cx],
         [ 0, fy,  cy],
         [ 0,  0,   1]]

Where:
- fx, fy: Focal length in pixels
- cx, cy: Principal point (image center)

Focal length in pixels is computed from physical focal length and sensor dimensions:

Given FoV (field of view) and image width/height:
    fx = (image_width / 2) / tan(horizontal_fov / 2)
    fy = (image_height / 2) / tan(vertical_fov / 2)

Alternatively, given physical focal length (f_mm) and pixel size (s_mm):
    fx = f_mm / s_mm

Author: Code Writer
Date: 2026-01-04
"""

import numpy as np
from typing import Tuple, Dict
import logging


class CameraCalibration:
    """
    Camera calibration class for computing intrinsic parameters.

    Attributes:
        focal_length_mm (float): Physical focal length in millimeters
        horizontal_fov_deg (float): Horizontal field of view in degrees
        vertical_fov_deg (float): Vertical field of view in degrees
        fx (float): Focal length in pixels (x-direction)
        fy (float): Focal length in pixels (y-direction)
        cx (float): Principal point x-coordinate (pixels)
        cy (float): Principal point y-coordinate (pixels)
        K (np.ndarray): 3x3 camera intrinsic matrix
        image_width (int): Image width in pixels
        image_height (int): Image height in pixels
    """

    def __init__(
        self,
        focal_length_mm: float,
        horizontal_fov_deg: float,
        vertical_fov_deg: float,
        image_width: int,
        image_height: int
    ):
        """
        Initialize camera calibration parameters.

        Args:
            focal_length_mm: Physical focal length in millimeters
            horizontal_fov_deg: Horizontal field of view in degrees
            vertical_fov_deg: Vertical field of view in degrees
            image_width: Image width in pixels
            image_height: Image height in pixels

        Raises:
            ValueError: If any parameter is invalid (non-positive or out of range)
        """
        self._validate_inputs(
            focal_length_mm, horizontal_fov_deg, vertical_fov_deg,
            image_width, image_height
        )

        self.focal_length_mm = focal_length_mm
        self.horizontal_fov_deg = horizontal_fov_deg
        self.vertical_fov_deg = vertical_fov_deg
        self.image_width = image_width
        self.image_height = image_height

        # Compute intrinsic parameters
        self.fx, self.fy = self._compute_focal_lengths()
        self.cx, self.cy = self._compute_principal_point()
        self.K = self._compute_intrinsic_matrix()

        logging.info(f"Camera calibrated: fx={self.fx:.2f}, fy={self.fy:.2f}, "
                    f"cx={self.cx:.2f}, cy={self.cy:.2f}")

    def _validate_inputs(
        self,
        focal_length_mm: float,
        horizontal_fov_deg: float,
        vertical_fov_deg: float,
        image_width: int,
        image_height: int
    ) -> None:
        """
        Validate input parameters.

        Args:
            All parameters from __init__

        Raises:
            ValueError: If any parameter is invalid
        """
        if focal_length_mm <= 0:
            raise ValueError(f"Focal length must be positive, got {focal_length_mm}")

        if not (0 < horizontal_fov_deg < 180):
            raise ValueError(f"Horizontal FoV must be in (0, 180), got {horizontal_fov_deg}")

        if not (0 < vertical_fov_deg < 180):
            raise ValueError(f"Vertical FoV must be in (0, 180), got {vertical_fov_deg}")

        if image_width <= 0 or image_height <= 0:
            raise ValueError(f"Image dimensions must be positive, got {image_width}x{image_height}")

    def _compute_focal_lengths(self) -> Tuple[float, float]:
        """
        Compute focal length in pixels from field of view.

        Mathematical derivation:
        -----------------------
        For a pinhole camera, the relationship between FoV and focal length is:

            tan(fov/2) = (image_dimension / 2) / f

        Therefore:
            f = (image_dimension / 2) / tan(fov/2)

        This gives us fx and fy in pixels.

        Returns:
            Tuple of (fx, fy) focal lengths in pixels
        """
        # Convert degrees to radians
        h_fov_rad = np.deg2rad(self.horizontal_fov_deg)
        v_fov_rad = np.deg2rad(self.vertical_fov_deg)

        # Compute focal lengths in pixels
        # Formula: f = (image_dim / 2) / tan(fov / 2)
        fx = (self.image_width / 2.0) / np.tan(h_fov_rad / 2.0)
        fy = (self.image_height / 2.0) / np.tan(v_fov_rad / 2.0)

        logging.debug(f"Computed focal lengths: fx={fx:.2f} px, fy={fy:.2f} px")

        return fx, fy

    def _compute_principal_point(self) -> Tuple[float, float]:
        """
        Compute principal point (image center).

        For most modern cameras, the principal point is at the image center.
        This is the point where the optical axis intersects the image plane.

        Returns:
            Tuple of (cx, cy) principal point coordinates in pixels
        """
        cx = self.image_width / 2.0
        cy = self.image_height / 2.0

        logging.debug(f"Principal point: cx={cx:.2f}, cy={cy:.2f}")

        return cx, cy

    def _compute_intrinsic_matrix(self) -> np.ndarray:
        """
        Compute the camera intrinsic matrix K.

        The intrinsic matrix transforms 3D camera coordinates to 2D pixel coordinates:
            [u]   [fx  0  cx] [X/Z]
            [v] = [ 0 fy  cy] [Y/Z]
            [1]   [ 0  0   1] [ 1 ]

        Returns:
            3x3 numpy array representing the camera intrinsic matrix
        """
        K = np.array([
            [self.fx, 0, self.cx],
            [0, self.fy, self.cy],
            [0, 0, 1]
        ], dtype=np.float64)

        logging.debug(f"Intrinsic matrix K:\n{K}")

        return K

    def get_calibration_dict(self) -> Dict[str, any]:
        """
        Get calibration parameters as a dictionary.

        Returns:
            Dictionary containing all calibration parameters
        """
        return {
            "focal_length_mm": self.focal_length_mm,
            "horizontal_fov_deg": self.horizontal_fov_deg,
            "vertical_fov_deg": self.vertical_fov_deg,
            "fx_pixels": self.fx,
            "fy_pixels": self.fy,
            "cx_pixels": self.cx,
            "cy_pixels": self.cy,
            "image_width": self.image_width,
            "image_height": self.image_height,
            "intrinsic_matrix": self.K.tolist()
        }

    def pixel_to_ray(self, u: float, v: float) -> np.ndarray:
        """
        Convert pixel coordinates to a 3D ray direction in camera coordinates.

        Given a pixel (u, v), this computes the corresponding 3D ray direction
        from the camera center through that pixel.

        Mathematical model:
        ------------------
        Ray direction in camera coordinates:
            [X]     [(u - cx) / fx]
            [Y] = K^-1 * [v] = [(v - cy) / fy]
            [Z]     [    1    ]     [    1    ]

        Args:
            u: Pixel x-coordinate
            v: Pixel y-coordinate

        Returns:
            3D numpy array representing the ray direction (unit vector)
        """
        # Convert pixel to normalized image coordinates
        x_norm = (u - self.cx) / self.fx
        y_norm = (v - self.cy) / self.fy

        # Ray direction in camera coordinates
        ray = np.array([x_norm, y_norm, 1.0])

        # Normalize to unit vector
        ray = ray / np.linalg.norm(ray)

        return ray

    @staticmethod
    def create_from_image(
        image_shape: Tuple[int, int, int],
        focal_length_mm: float = 3.04,
        horizontal_fov_deg: float = 62.2,
        vertical_fov_deg: float = 48.8
    ) -> 'CameraCalibration':
        """
        Factory method to create calibration from image shape.

        Convenience method for creating camera calibration from an image array.

        Args:
            image_shape: Image shape as (height, width, channels)
            focal_length_mm: Physical focal length in mm
            horizontal_fov_deg: Horizontal field of view in degrees
            vertical_fov_deg: Vertical field of view in degrees

        Returns:
            CameraCalibration instance
        """
        height, width = image_shape[:2]
        return CameraCalibration(
            focal_length_mm=focal_length_mm,
            horizontal_fov_deg=horizontal_fov_deg,
            vertical_fov_deg=vertical_fov_deg,
            image_width=width,
            image_height=height
        )


def test_calibration():
    """
    Test function for camera calibration module.

    This function demonstrates the usage and validates the calibration computations.
    """
    logging.basicConfig(level=logging.INFO)

    # Example: Standard 640x480 image
    print("Testing camera calibration...")
    print("-" * 50)

    calib = CameraCalibration(
        focal_length_mm=3.04,
        horizontal_fov_deg=62.2,
        vertical_fov_deg=48.8,
        image_width=640,
        image_height=480
    )

    print(f"\nCalibration Results:")
    print(f"  Focal length: {calib.fx:.2f} x {calib.fy:.2f} pixels")
    print(f"  Principal point: ({calib.cx:.2f}, {calib.cy:.2f})")
    print(f"  Intrinsic matrix:\n{calib.K}")

    # Test pixel to ray conversion
    print(f"\nPixel to Ray Conversion Test:")
    for pixel in [(320, 240), (0, 0), (640, 480)]:
        ray = calib.pixel_to_ray(pixel[0], pixel[1])
        print(f"  Pixel {pixel} -> Ray direction: [{ray[0]:.4f}, {ray[1]:.4f}, {ray[2]:.4f}]")

    print("\nCalibration module test completed successfully!")


if __name__ == "__main__":
    test_calibration()
