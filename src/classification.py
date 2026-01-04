"""
Color Classification Module

This module implements color classification for detected balls using HSV color space.
HSV (Hue, Saturation, Value) is chosen because it separates color information (Hue)
from intensity (Value), making it more robust to lighting variations.

Color Space:
-----------
HSV components:
- H (Hue): 0-180°, color type (red, blue, green, etc.)
- S (Saturation): 0-255, color intensity/vividness
- V (Value): 0-255, brightness

Classification Method:
---------------------
1. Extract pixels within the detected circle region
2. Convert to HSV color space
3. Count pixels matching each color's HSV range
4. Assign color based on highest pixel ratio
5. Compute confidence based on pixel distribution

Author: Code Writer
Date: 2026-01-04
"""

import cv2
import numpy as np
from typing import Dict, List, Tuple
import logging


class ColorClassifier:
    """
    Color classifier for ball color recognition.

    Attributes:
        color_ranges (Dict): HSV color ranges for each color class
        min_pixel_ratio (float): Minimum ratio of matching pixels for classification
    """

    # Default HSV color ranges
    # Format: [(h_min, h_max, s_min, s_max, v_min, v_max), ...]
    # Note: Red has two ranges because it wraps around 180°
    DEFAULT_COLOR_RANGES = {
        'red': [
            [0, 10, 100, 255, 100, 255],      # Lower red
            [170, 180, 100, 255, 100, 255]    # Upper red
        ],
        'blue': [
            [100, 130, 100, 255, 100, 255]
        ],
        'green': [
            [40, 80, 50, 255, 50, 255]
        ],
        'yellow': [
            [20, 40, 100, 255, 150, 255]
        ],
        'black': [
            [0, 180, 0, 50, 0, 50]
        ],
        'other': []  # Catch-all for non-matching colors
    }

    def __init__(self, config: Dict):
        """
        Initialize color classifier with configuration.

        Args:
            config: Configuration dictionary from config.yaml
        """
        color_config = config.get('color', {})

        # Load color ranges from config or use defaults
        if 'red' in color_config:
            self.color_ranges = {
                'red': color_config.get('red', self.DEFAULT_COLOR_RANGES['red']),
                'blue': color_config.get('blue', self.DEFAULT_COLOR_RANGES['blue']),
                'green': color_config.get('green', self.DEFAULT_COLOR_RANGES['green']),
                'yellow': color_config.get('yellow', self.DEFAULT_COLOR_RANGES['yellow']),
                'black': color_config.get('black', self.DEFAULT_COLOR_RANGES['black'])
            }
        else:
            self.color_ranges = self.DEFAULT_COLOR_RANGES.copy()

        self.min_pixel_ratio = color_config.get('min_pixel_ratio', 0.3)
        self.confidence_method = color_config.get('confidence_method', 'pixel_ratio')

        logging.info("Color classifier initialized")

    def extract_ball_region(
        self,
        image: np.ndarray,
        center: Tuple[int, int],
        radius: int
    ) -> np.ndarray:
        """
        Extract pixels within the ball region.

        Creates a circular mask to extract only the pixels belonging to the ball,
        excluding background pixels.

        Args:
            image: Input image (BGR)
            center: Ball center (x, y)
            radius: Ball radius in pixels

        Returns:
            Masked region containing only ball pixels
        """
        x, y = center
        height, width = image.shape[:2]

        # Create circular mask
        mask = np.zeros((height, width), dtype=np.uint8)
        cv2.circle(mask, (x, y), radius, 255, -1)

        # Apply mask to image
        masked = cv2.bitwise_and(image, image, mask=mask)

        return masked

    def count_pixels_in_range(
        self,
        hsv_image: np.ndarray,
        mask: np.ndarray,
        color_range: List[Tuple[int, int, int, int, int, int]]
    ) -> int:
        """
        Count pixels matching a color range.

        Args:
            hsv_image: HSV image
            mask: Binary mask for region of interest
            color_range: List of HSV ranges [(h_min, h_max, s_min, s_max, v_min, v_max), ...]

        Returns:
            Number of pixels matching the color range
        """
        total_count = 0

        for h_min, h_max, s_min, s_max, v_min, v_max in color_range:
            # Create range mask
            lower = np.array([h_min, s_min, v_min])
            upper = np.array([h_max, s_max, v_max])

            range_mask = cv2.inRange(hsv_image, lower, upper)

            # Combine with region mask
            combined = cv2.bitwise_and(range_mask, mask)

            # Count pixels
            count = cv2.countNonZero(combined)
            total_count += count

        return total_count

    def classify_color(
        self,
        image: np.ndarray,
        center: Tuple[int, int],
        radius: int
    ) -> Dict:
        """
        Classify the color of a ball.

        Classification process:
        1. Extract ball region using circular mask
        2. Convert to HSV color space
        3. Count pixels matching each color range
        4. Determine color with highest match ratio
        5. Compute confidence score

        Args:
            image: Input image (BGR)
            center: Ball center (x, y)
            radius: Ball radius in pixels

        Returns:
            Dictionary containing:
                - color: str (color label)
                - confidence: float (0-1)
                - pixel_counts: dict (count per color)
                - pixel_ratios: dict (ratio per color)
        """
        # Extract ball region
        masked_region = self.extract_ball_region(image, center, radius)

        # Create mask for ball pixels
        height, width = image.shape[:2]
        ball_mask = np.zeros((height, width), dtype=np.uint8)
        cv2.circle(ball_mask, center, radius, 255, -1)

        # Convert to HSV
        hsv = cv2.cvtColor(masked_region, cv2.COLOR_BGR2HSV)

        # Count total ball pixels (excluding background)
        total_pixels = cv2.countNonZero(ball_mask)

        if total_pixels == 0:
            return {
                'color': 'other',
                'confidence': 0.0,
                'pixel_counts': {},
                'pixel_ratios': {}
            }

        # Count pixels for each color
        pixel_counts = {}
        for color_name, color_range in self.color_ranges.items():
            if color_name == 'other':
                continue

            count = self.count_pixels_in_range(hsv, ball_mask, color_range)
            pixel_counts[color_name] = count

        # Compute ratios
        pixel_ratios = {
            color: count / total_pixels
            for color, count in pixel_counts.items()
        }

        # Find dominant color
        max_color = max(pixel_ratios, key=pixel_ratios.get)
        max_ratio = pixel_ratios[max_color]

        # Determine if color is confident enough
        if max_ratio >= self.min_pixel_ratio:
            color_label = max_color
            confidence = max_ratio
        else:
            color_label = 'other'
            confidence = max_ratio

        # Adjust confidence based on method
        if self.confidence_method == 'pixel_ratio':
            confidence = min(1.0, confidence)
        elif self.confidence_method == 'distance':
            # Distance from second-best color
            sorted_ratios = sorted(pixel_ratios.values(), reverse=True)
            if len(sorted_ratios) > 1:
                margin = sorted_ratios[0] - sorted_ratios[1]
                confidence = min(1.0, margin + 0.5)
            else:
                confidence = 1.0

        result = {
            'color': color_label,
            'confidence': confidence,
            'pixel_counts': pixel_counts,
            'pixel_ratios': pixel_ratios
        }

        logging.debug(f"Color classification: {color_label} (confidence: {confidence:.3f})")

        return result

    def classify_batch(
        self,
        image: np.ndarray,
        detections: List[Dict]
    ) -> List[Dict]:
        """
        Classify colors for multiple ball detections.

        Args:
            image: Input image (BGR)
            detections: List of detection dictionaries

        Returns:
            Updated list with color information added to each detection
        """
        for det in detections:
            color_info = self.classify_color(
                image,
                det['center'],
                det['radius']
            )

            det['color'] = color_info['color']
            det['color_confidence'] = color_info['confidence']
            det['color_pixel_counts'] = color_info['pixel_counts']
            det['color_pixel_ratios'] = color_info['pixel_ratios']

        return detections

    @staticmethod
    def get_color_bgr(color_name: str) -> Tuple[int, int, int]:
        """
        Get BGR color tuple for visualization.

        Args:
            color_name: Color label string

        Returns:
            BGR tuple (blue, green, red)
        """
        color_map = {
            'red': (0, 0, 255),
            'blue': (255, 0, 0),
            'green': (0, 255, 0),
            'yellow': (0, 255, 255),
            'black': (0, 0, 0),
            'other': (128, 128, 128)
        }

        return color_map.get(color_name, (128, 128, 128))


def test_classification():
    """
    Test function for color classification module.
    """
    import os

    logging.basicConfig(level=logging.INFO)

    print("Testing color classification...")
    print("-" * 50)

    # Create test image with colored circles
    test_image = np.zeros((480, 640, 3), dtype=np.uint8)
    test_image[:] = (200, 200, 200)  # Light gray background

    # Draw colored circles
    cv2.circle(test_image, (150, 200), 40, (0, 0, 255), -1)  # Red
    cv2.circle(test_image, (320, 200), 40, (255, 0, 0), -1)  # Blue
    cv2.circle(test_image, (490, 200), 40, (0, 255, 0), -1)  # Green
    cv2.circle(test_image, (150, 350), 40, (0, 255, 255), -1)  # Yellow
    cv2.circle(test_image, (320, 350), 40, (0, 0, 0), -1)  # Black

    # Save test image
    test_path = "/tmp/test_colors.jpg"
    cv2.imwrite(test_path, test_image)

    # Load config (use defaults)
    config = {
        'color': {
            'min_pixel_ratio': 0.3,
            'confidence_method': 'pixel_ratio'
        }
    }

    # Create classifier
    classifier = ColorClassifier(config)

    # Test each color
    test_cases = [
        ('Red', (150, 200), 40),
        ('Blue', (320, 200), 40),
        ('Green', (490, 200), 40),
        ('Yellow', (150, 350), 40),
        ('Black', (320, 350), 40)
    ]

    print("\nColor classification results:")
    for expected_color, center, radius in test_cases:
        result = classifier.classify_color(test_image, center, radius)
        print(f"\nExpected: {expected_color}")
        print(f"  Detected: {result['color']}")
        print(f"  Confidence: {result['confidence']:.3f}")
        print(f"  Pixel ratios: {result['pixel_ratios']}")

    print("\nColor classification test completed!")


if __name__ == "__main__":
    test_classification()
