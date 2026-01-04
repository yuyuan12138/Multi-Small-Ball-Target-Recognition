"""
Ball Detection Module

This module implements ball detection using traditional computer vision methods.
Combines Hough circle detection with contour-based methods for robustness.

Detection Pipeline:
------------------
1. Image preprocessing (blur, contrast enhancement)
2. Hough circle transform for initial detection
3. Contour-based verification and enhancement
4. Multi-ball handling with non-maximum suppression
5. Bounding box generation

Author: Code Writer
Date: 2026-01-04
"""

import cv2
import numpy as np
from typing import List, Tuple, Dict, Optional
import logging


class BallDetector:
    """
    Ball detector using traditional computer vision methods.

    Attributes:
        blur_kernel_size (int): Gaussian blur kernel size
        clahe_clip_limit (float): CLAHE contrast limiting
        clahe_tile_size (int): CLAHE tile grid size
        hough_dp (float): Hough accumulator resolution ratio
        hough_min_dist (float): Minimum distance between circle centers
        hough_param1 (float): Canny edge detector upper threshold
        hough_param2 (float): Circle center detection threshold
        hough_min_radius (int): Minimum circle radius in pixels
        hough_max_radius (int): Maximum circle radius in pixels
        min_confidence (float): Minimum confidence for valid detection
    """

    def __init__(self, config: Dict):
        """
        Initialize ball detector with configuration parameters.

        Args:
            config: Configuration dictionary from config.yaml
        """
        detection_config = config.get('detection', {})

        self.blur_kernel_size = detection_config.get('blur_kernel_size', 5)
        self.clahe_clip_limit = detection_config.get('clahe_clip_limit', 3.0)
        self.clahe_tile_size = detection_config.get('clahe_tile_size', 8)

        self.hough_dp = detection_config.get('hough_dp', 1.5)
        self.hough_min_dist = detection_config.get('hough_min_dist', 50)
        self.hough_param1 = detection_config.get('hough_param1', 100)
        self.hough_param2 = detection_config.get('hough_param2', 30)
        self.hough_min_radius = detection_config.get('hough_min_radius', 10)
        self.hough_max_radius = detection_config.get('hough_max_radius', 150)

        self.min_confidence = detection_config.get('min_confidence', 0.5)

        # Contour-based parameters
        self.contour_min_area = detection_config.get('contour_min_area', 300)
        self.contour_max_area = detection_config.get('contour_max_area', 50000)
        self.contour_circularity_threshold = detection_config.get(
            'contour_circularity_threshold', 0.6
        )

        logging.info("Ball detector initialized")

    def preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """
        Preprocess image for better circle detection.

        Steps:
        1. Convert to grayscale if needed
        2. Apply Gaussian blur to reduce noise
        3. Apply CLAHE (Contrast Limited Adaptive Histogram Equalization)

        Args:
            image: Input image (BGR or grayscale)

        Returns:
            Preprocessed grayscale image
        """
        # Convert to grayscale if needed
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()

        # Apply Gaussian blur
        if self.blur_kernel_size > 0:
            blurred = cv2.GaussianBlur(
                gray,
                (self.blur_kernel_size, self.blur_kernel_size),
                0
            )
        else:
            blurred = gray

        # Apply CLAHE for contrast enhancement
        clahe = cv2.createCLAHE(
            clipLimit=self.clahe_clip_limit,
            tileGridSize=(self.clahe_tile_size, self.clahe_tile_size)
        )
        enhanced = clahe.apply(blurred)

        return enhanced

    def detect_circles_hough(
        self,
        gray: np.ndarray
    ) -> Tuple[np.ndarray, List[Dict]]:
        """
        Detect circles using Hough circle transform.

        The Hough circle transform finds circles in an image by voting in
        a 3D parameter space (x, y, radius).

        Mathematical principle:
        ----------------------
        A circle with center (a, b) and radius r is defined by:
            (x - a)² + (y - b)² = r²

        The Hough transform accumulates votes for possible (a, b, r) triplets.

        Args:
            gray: Preprocessed grayscale image

        Returns:
            Tuple of (circles array, list of detection dicts)
            circles: N x 3 array where each row is [x, y, radius]
            detections: List of detection dictionaries
        """
        circles = cv2.HoughCircles(
            gray,
            cv2.HOUGH_GRADIENT,
            dp=self.hough_dp,
            minDist=self.hough_min_dist,
            param1=self.hough_param1,
            param2=self.hough_param2,
            minRadius=self.hough_min_radius,
            maxRadius=self.hough_max_radius
        )

        detections = []

        if circles is not None:
            circles = np.round(circles[0, :]).astype("int")

            for i, (x, y, r) in enumerate(circles):
                # Confidence estimation based on edge strength
                confidence = self._estimate_circle_confidence(gray, x, y, r)

                detections.append({
                    'center': (x, y),
                    'radius': r,
                    'confidence': confidence,
                    'method': 'hough'
                })

        return circles, detections

    def _estimate_circle_confidence(
        self,
        gray: np.ndarray,
        x: int,
        y: int,
        r: int
    ) -> float:
        """
        Estimate confidence of a circle detection.

        Confidence is based on:
        1. Edge strength along the circumference
        2. Circular symmetry

        Args:
            gray: Grayscale image
            x: Center x-coordinate
            y: Center y-coordinate
            r: Radius

        Returns:
            Confidence score between 0 and 1
        """
        height, width = gray.shape

        # Ensure circle is within image bounds
        if x - r < 0 or x + r >= width or y - r < 0 or y + r >= height:
            return 0.0

        # Extract edge strength along circumference
        num_samples = 36  # Sample every 10 degrees
        edge_strength = 0.0

        for i in range(num_samples):
            angle = 2 * np.pi * i / num_samples
            cx = int(x + r * np.cos(angle))
            cy = int(y + r * np.sin(angle))

            if 0 <= cx < width and 0 <= cy < height:
                # Compute local gradient magnitude
                if cy > 0 and cy < height - 1 and cx > 0 and cx < width - 1:
                    gx = int(gray[cy, cx + 1]) - int(gray[cy, cx - 1])
                    gy = int(gray[cy + 1, cx]) - int(gray[cy - 1, cx])
                    gradient = np.sqrt(gx**2 + gy**2)
                    edge_strength += gradient

        # Normalize edge strength
        max_edge_strength = num_samples * 255 * np.sqrt(2)
        confidence = min(1.0, edge_strength / max_edge_strength)

        return confidence

    def detect_circles_contours(
        self,
        gray: np.ndarray
    ) -> List[Dict]:
        """
        Detect circles using contour-based method.

        This method finds contours and filters them based on circularity.
        Useful as a fallback or complement to Hough transform.

        Args:
            gray: Preprocessed grayscale image

        Returns:
            List of detection dictionaries
        """
        # Apply threshold to get binary image
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

        # Find contours
        contours, _ = cv2.findContours(
            binary,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )

        detections = []

        for contour in contours:
            area = cv2.contourArea(contour)

            # Filter by area
            if not (self.contour_min_area <= area <= self.contour_max_area):
                continue

            # Compute circularity: 4*pi*area / perimeter^2
            perimeter = cv2.arcLength(contour, True)
            if perimeter == 0:
                continue

            circularity = 4 * np.pi * area / (perimeter ** 2)

            if circularity < self.contour_circularity_threshold:
                continue

            # Fit minimum enclosing circle
            (x, y), radius = cv2.minEnclosingCircle(contour)

            # Convert to integer
            x, y, r = int(x), int(y), int(radius)

            # Check radius bounds
            if not (self.hough_min_radius <= r <= self.hough_max_radius):
                continue

            # Confidence based on circularity
            confidence = min(1.0, circularity)

            detections.append({
                'center': (x, y),
                'radius': r,
                'confidence': confidence,
                'method': 'contour'
            })

        return detections

    def non_maximum_suppression(
        self,
        detections: List[Dict],
        overlap_threshold: float = 0.5
    ) -> List[Dict]:
        """
        Apply non-maximum suppression to remove duplicate detections.

        When multiple detections overlap significantly, keep only the one
        with the highest confidence.

        Args:
            detections: List of detection dictionaries
            overlap_threshold: IOU threshold for considering duplicates

        Returns:
            Filtered list of detections
        """
        if not detections:
            return []

        # Sort by confidence (descending)
        detections = sorted(detections, key=lambda x: x['confidence'], reverse=True)

        selected = []
        suppressed = set()

        for i, det1 in enumerate(detections):
            if i in suppressed:
                continue

            selected.append(det1)

            x1, y1, r1 = det1['center'][0], det1['center'][1], det1['radius']

            for j, det2 in enumerate(detections[i + 1:], start=i + 1):
                if j in suppressed:
                    continue

                x2, y2, r2 = det2['center'][0], det2['center'][1], det2['radius']

                # Compute overlap
                overlap = self._compute_overlap(x1, y1, r1, x2, y2, r2)

                if overlap > overlap_threshold:
                    suppressed.add(j)

        return selected

    def _compute_overlap(
        self,
        x1: int,
        y1: int,
        r1: int,
        x2: int,
        y2: int,
        r2: int
    ) -> float:
        """
        Compute overlap ratio between two circles.

        Args:
            x1, y1, r1: First circle center and radius
            x2, y2, r2: Second circle center and radius

        Returns:
            Overlap ratio (0 to 1)
        """
        # Distance between centers
        dist = np.sqrt((x1 - x2)**2 + (y1 - y2)**2)

        # If one circle is inside the other
        if dist + min(r1, r2) <= max(r1, r2):
            return 1.0

        # Compute intersection area
        if dist >= r1 + r2:
            return 0.0

        # Partial overlap
        d = dist
        R = max(r1, r2)
        r = min(r1, r2)

        part1 = r**2 * np.arccos((d**2 + r**2 - R**2) / (2 * d * r))
        part2 = R**2 * np.arccos((d**2 + R**2 - r**2) / (2 * d * R))
        part3 = 0.5 * np.sqrt((-d + r + R) * (d + r - R) * (d - r + R) * (d + r + R))

        intersection = part1 + part2 - part3
        union = np.pi * r1**2 + np.pi * r2**2 - intersection

        return intersection / union if union > 0 else 0.0

    def detect_balls(
        self,
        image: np.ndarray,
        use_contours: bool = True
    ) -> List[Dict]:
        """
        Detect balls in an image.

        This is the main detection method that combines Hough and contour methods.

        Args:
            image: Input image (BGR or grayscale)
            use_contours: Whether to use contour-based method as fallback

        Returns:
            List of ball detections, each containing:
                - center: (x, y) tuple
                - radius: int
                - confidence: float
                - bbox: (x1, y1, x2, y2) bounding box
                - method: detection method used
        """
        # Preprocess
        gray = self.preprocess_image(image)

        # Detect using Hough transform
        circles, hough_detections = self.detect_circles_hough(gray)

        # Detect using contours (if enabled)
        if use_contours:
            contour_detections = self.detect_circles_contours(gray)
        else:
            contour_detections = []

        # Combine detections
        all_detections = hough_detections + contour_detections

        # Apply non-maximum suppression
        final_detections = self.non_maximum_suppression(all_detections)

        # Filter by confidence
        final_detections = [
            det for det in final_detections
            if det['confidence'] >= self.min_confidence
        ]

        # Add bounding boxes
        for det in final_detections:
            x, y = det['center']
            r = det['radius']
            det['bbox'] = (
                max(0, x - r),
                max(0, y - r),
                x + r,
                y + r
            )

        logging.info(f"Detected {len(final_detections)} balls")

        return final_detections

    def draw_detections(
        self,
        image: np.ndarray,
        detections: List[Dict],
        color: Tuple[int, int, int] = (0, 255, 0),
        thickness: int = 2
    ) -> np.ndarray:
        """
        Draw detections on image.

        Args:
            image: Input image
            detections: List of detection dictionaries
            color: BGR color tuple
            thickness: Line thickness

        Returns:
            Image with drawn detections
        """
        output = image.copy()

        for det in detections:
            x, y = det['center']
            r = det['radius']

            # Draw circle
            cv2.circle(output, (x, y), r, color, thickness)

            # Draw center
            cv2.circle(output, (x, y), 2, color, thickness + 1)

            # Draw bounding box
            x1, y1, x2, y2 = det['bbox']
            cv2.rectangle(output, (x1, y1), (x2, y2), color, thickness)

        return output


def test_detection():
    """
    Test function for ball detection module.
    """
    import os

    logging.basicConfig(level=logging.INFO)

    print("Testing ball detection...")
    print("-" * 50)

    # Create a simple test image with synthetic circles
    test_image = np.zeros((480, 640, 3), dtype=np.uint8)
    test_image[:] = (100, 100, 100)  # Gray background

    # Draw some circles
    cv2.circle(test_image, (200, 200), 40, (0, 0, 255), -1)  # Red ball
    cv2.circle(test_image, (400, 300), 50, (255, 0, 0), -1)  # Blue ball

    # Save test image
    test_path = "/tmp/test_balls.jpg"
    cv2.imwrite(test_path, test_image)

    # Load config (use defaults)
    config = {
        'detection': {
            'blur_kernel_size': 5,
            'clahe_clip_limit': 3.0,
            'clahe_tile_size': 8,
            'hough_dp': 1.5,
            'hough_min_dist': 50,
            'hough_param1': 100,
            'hough_param2': 30,
            'hough_min_radius': 10,
            'hough_max_radius': 150,
            'min_confidence': 0.3,
            'contour_min_area': 300,
            'contour_max_area': 50000,
            'contour_circularity_threshold': 0.6
        }
    }

    # Create detector
    detector = BallDetector(config)

    # Detect
    detections = detector.detect_balls(test_image)

    print(f"\nDetected {len(detections)} balls:")
    for i, det in enumerate(detections):
        print(f"  Ball {i + 1}:")
        print(f"    Center: {det['center']}")
        print(f"    Radius: {det['radius']}")
        print(f"    Confidence: {det['confidence']:.3f}")
        print(f"    Method: {det['method']}")

    # Draw detections
    result = detector.draw_detections(test_image, detections)

    # Save result
    result_path = "/tmp/test_balls_result.jpg"
    cv2.imwrite(result_path, result)
    print(f"\nVisualization saved to {result_path}")

    print("\nBall detection test completed!")


if __name__ == "__main__":
    test_detection()
