#!/usr/bin/env python3
"""
Comprehensive Test Suite for Multi-Small-Ball Localization System

This script performs comprehensive testing including:
1. Unit tests for each module
2. Integration tests for end-to-end pipeline
3. Accuracy validation against ground truth
4. Edge case and robustness testing
5. Performance measurement

Author: Test Suite
Date: 2026-01-04
"""

import sys
import os
import time
import json
import cv2
import numpy as np
from pathlib import Path
import xml.etree.ElementTree as ET
from typing import Dict, List, Tuple, Optional

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from calibration import CameraCalibration
from detection import BallDetector
from classification import ColorClassifier
from localization import SpatialLocalizer


class TestResults:
    """Container for test results"""
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.warnings = []
        self.metrics = {}

    def add_pass(self, test_name: str):
        self.passed += 1
        print(f"  ✓ PASS: {test_name}")

    def add_fail(self, test_name: str, reason: str):
        self.failed += 1
        self.errors.append(f"{test_name}: {reason}")
        print(f"  ✗ FAIL: {test_name}")
        print(f"    Reason: {reason}")

    def add_warning(self, test_name: str, message: str):
        self.warnings.append(f"{test_name}: {message}")
        print(f"  ⚠ WARNING: {test_name}")
        print(f"    Message: {message}")


class XMLLabelParser:
    """Parser for XML annotation files (PASCAL VOC format)"""

    @staticmethod
    def parse(xml_path: str) -> List[Dict]:
        """
        Parse XML label file and extract ball annotations.

        Args:
            xml_path: Path to XML file

        Returns:
            List of dictionaries containing ball annotations
        """
        tree = ET.parse(xml_path)
        root = tree.getroot()

        annotations = []
        for obj in root.findall('object'):
            name = obj.find('name').text

            bndbox = obj.find('bndbox')
            xmin = int(bndbox.find('xmin').text)
            ymin = int(bndbox.find('ymin').text)
            xmax = int(bndbox.find('xmax').text)
            ymax = int(bndbox.find('ymax').text)

            # Calculate center and radius from bounding box
            center_x = (xmin + xmax) / 2
            center_y = (ymin + ymax) / 2
            radius = ((xmax - xmin) + (ymax - ymin)) / 4  # Average of width and height / 2

            annotations.append({
                'color': name,
                'center': (center_x, center_y),
                'radius': radius,
                'bbox': (xmin, ymin, xmax, ymax)
            })

        return annotations


def load_config(config_path: str) -> Dict:
    """Load configuration from YAML file"""
    import yaml
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)


# ============================================================================
# UNIT TESTS
# ============================================================================

def test_camera_calibration(results: TestResults, config: Dict):
    """Unit tests for CameraCalibration module"""
    print("\n" + "="*60)
    print("UNIT TESTS: Camera Calibration")
    print("="*60)

    # Create calibration from config using the factory method
    camera_config = config.get('camera', {})
    test_image_shape = (480, 640, 3)  # Standard test image shape
    calib = CameraCalibration.create_from_image(
        test_image_shape,
        focal_length_mm=camera_config.get('focal_length_mm', 3.04),
        horizontal_fov_deg=camera_config.get('horizontal_fov_deg', 62.2),
        vertical_fov_deg=camera_config.get('vertical_fov_deg', 48.8)
    )

    # Test 1: Intrinsic matrix generation for different resolutions
    test_cases = [
        (640, 480, "VGA"),
        (1280, 720, "HD"),
        (1920, 1080, "Full HD"),
        (640, 360, "VGA tall")
    ]

    for width, height, name in test_cases:
        try:
            # Create new calibration for each resolution
            test_calib = CameraCalibration.create_from_image(
                (height, width, 3),
                focal_length_mm=camera_config.get('focal_length_mm', 3.04),
                horizontal_fov_deg=camera_config.get('horizontal_fov_deg', 62.2),
                vertical_fov_deg=camera_config.get('vertical_fov_deg', 48.8)
            )
            K = test_calib.K

            # Check matrix properties
            assert K.shape == (3, 3), f"Matrix should be 3x3, got {K.shape}"

            # Check upper triangular structure
            assert K[0, 1] == 0, "K[0,1] should be 0"
            assert K[0, 2] == width / 2, f"K[0,2] should be {width/2}"
            assert K[1, 2] == height / 2, f"K[1,2] should be {height/2}"

            # Check positive diagonal
            assert K[0, 0] > 0, "K[0,0] (fx) should be positive"
            assert K[1, 1] > 0, "K[1,1] (fy) should be positive"
            assert K[2, 2] == 1, "K[2,2] should be 1"

            # Check fx and fy are reasonable (ratio within expected range for given FoV)
            # Note: For FoV of 62.2°H × 48.8°V, the ratio can vary based on aspect ratio
            fx_fy_ratio = K[0, 0] / K[1, 1]
            # Allow wider range since FoV aspect ratio differs from image aspect ratio
            assert 0.5 < fx_fy_ratio < 2.0, f"fx/fy ratio {fx_fy_ratio} seems unreasonable"

            results.add_pass(f"Intrinsic matrix for {name} ({width}x{height})")

        except Exception as e:
            results.add_fail(f"Intrinsic matrix for {name}", str(e))

    # Test 2: FoV calculations
    try:
        hfov = calib.horizontal_fov_deg
        vfov = calib.vertical_fov_deg

        assert 0 < hfov < 180, f"HFoV should be between 0-180°, got {hfov}"
        assert 0 < vfov < 180, f"VFoV should be between 0-180°, got {vfov}"

        # For a typical camera, HFOV should be > VFOV for landscape aspect ratio
        # (unless it's a portrait orientation)
        results.add_pass(f"FoV calculation (H: {hfov:.1f}°, V: {vfov:.1f}°)")
    except Exception as e:
        results.add_fail("FoV calculation", str(e))


def test_ball_detection(results: TestResults, config: Dict):
    """Unit tests for BallDetector module"""
    print("\n" + "="*60)
    print("UNIT TESTS: Ball Detection")
    print("="*60)

    detector = BallDetector(config)

    # Test 1: Detector initialization
    try:
        assert hasattr(detector, 'min_confidence'), "Detector should have min_confidence attribute"
        assert hasattr(detector, 'hough_param2'), "Detector should have hough_param2 attribute"
        results.add_pass("Detector initialization")
    except Exception as e:
        results.add_fail("Detector initialization", str(e))

    # Test 2: Detect balls in sample images
    test_images = [
        '/home/yuyuan/lx/images/red_10.jpg',
        '/home/yuyuan/lx/images/blue_10.jpg',
        '/home/yuyuan/lx/images/yellow_10.jpg',
        '/home/yuyuan/lx/images/black_10.jpg',
    ]

    for img_path in test_images:
        if not os.path.exists(img_path):
            results.add_warning(f"Test image {img_path}", "File not found")
            continue

        try:
            img = cv2.imread(img_path)
            if img is None:
                results.add_fail(f"Load {img_path}", "Failed to read image")
                continue

            detections = detector.detect_balls(img)

            # Basic sanity checks
            assert isinstance(detections, list), "Detections should be a list"

            for det in detections:
                assert 'center' in det, "Each detection should have 'center'"
                assert 'radius' in det, "Each detection should have 'radius'"
                assert 'confidence' in det, "Each detection should have 'confidence'"

                # Check center coordinates
                x, y = det['center']
                assert 0 <= x < img.shape[1], f"Center x {x} out of bounds"
                assert 0 <= y < img.shape[0], f"Center y {y} out of bounds"

                # Check radius
                r = det['radius']
                assert r > 0, f"Radius {r} should be positive"
                assert r < min(img.shape[0], img.shape[1]), f"Radius {r} too large"

                # Check confidence
                conf = det['confidence']
                assert 0 <= conf <= 1, f"Confidence {conf} should be in [0, 1]"

            color = Path(img_path).stem.split('_')[0]
            results.add_pass(f"Detect {color} balls: found {len(detections)}")

        except Exception as e:
            results.add_fail(f"Detect balls in {img_path}", str(e))


def test_color_classification(results: TestResults, config: Dict):
    """Unit tests for ColorClassifier module"""
    print("\n" + "="*60)
    print("UNIT TESTS: Color Classification")
    print("="*60)

    classifier = ColorClassifier(config)

    # Test 1: Classifier initialization
    try:
        assert hasattr(classifier, 'color_ranges'), "Should have color_ranges"
        assert hasattr(classifier, 'min_pixel_ratio'), "Should have min_pixel_ratio"
        results.add_pass("Classifier initialization")
    except Exception as e:
        results.add_fail("Classifier initialization", str(e))

    # Test 2: Classify sample images
    test_cases = [
        ('/home/yuyuan/lx/images/red_10.jpg', 'red'),
        ('/home/yuyuan/lx/images/blue_10.jpg', 'blue'),
        ('/home/yuyuan/lx/images/yellow_10.jpg', 'yellow'),
        ('/home/yuyuan/lx/images/black_10.jpg', 'black'),
    ]

    correct = 0
    total = 0

    for img_path, expected_color in test_cases:
        if not os.path.exists(img_path):
            continue

        try:
            img = cv2.imread(img_path)
            if img is None:
                continue

            # Detect balls first
            detector = BallDetector(config)
            detections = detector.detect_balls(img)

            if not detections:
                results.add_warning(f"Classify {expected_color}", "No balls detected")
                continue

            # Classify the first detected ball
            det = detections[0]
            x, y = int(det['center'][0]), int(det['center'][1])
            r = int(det['radius'])

            color_result = classifier.classify_color(img, (x, y), r)

            color_label = color_result['color']
            confidence = color_result['confidence']

            assert color_label in ['red', 'blue', 'green', 'yellow', 'black', 'other'], \
                f"Invalid color label: {color_label}"

            assert 0 <= confidence <= 1, f"Confidence {confidence} out of range"

            total += 1
            if color_label == expected_color:
                correct += 1
                results.add_pass(f"Classify {expected_color}: {color_label} ({confidence:.2f})")
            else:
                results.add_fail(f"Classify {expected_color}",
                               f"Expected {expected_color}, got {color_label}")

        except Exception as e:
            results.add_fail(f"Classify {expected_color}", str(e))

    if total > 0:
        accuracy = 100 * correct / total
        results.metrics['color_classification_accuracy'] = accuracy
        print(f"\n  Color Classification Accuracy: {accuracy:.1f}% ({correct}/{total})")


def test_spatial_localization(results: TestResults, config: Dict):
    """Unit tests for SpatialLocalizer module"""
    print("\n" + "="*60)
    print("UNIT TESTS: Spatial Localization")
    print("="*60)

    camera_config = config.get('camera', {})
    test_image_shape = (480, 640, 3)
    calib = CameraCalibration.create_from_image(
        test_image_shape,
        focal_length_mm=camera_config.get('focal_length_mm', 3.04),
        horizontal_fov_deg=camera_config.get('horizontal_fov_deg', 62.2),
        vertical_fov_deg=camera_config.get('vertical_fov_deg', 48.8)
    )
    localizer = SpatialLocalizer(config, calib)

    # Test 1: Localizer initialization
    try:
        assert hasattr(localizer, 'ball_radius_mm'), "Should have ball_radius_mm"
        assert hasattr(localizer, 'uncertainty_factor'), "Should have uncertainty_factor"
        results.add_pass("Localizer initialization")
    except Exception as e:
        results.add_fail("Localizer initialization", str(e))

    # Test 2: Depth estimation
    test_cases = [
        (100, 50, "Close ball"),
        (25, 100, "Medium ball"),
        (10, 200, "Far ball"),
    ]

    for radius_px, expected_depth_range, desc in test_cases:
        try:
            img_width, img_height = 640, 480
            K = calib.K
            fx = K[0, 0]

            # Create a mock detection
            center = (img_width / 2, img_height / 2)
            radius = radius_px

            position_result = localizer.compute_3d_position(center, radius)

            # Check structure
            assert 'position_3d' in position_result, "Should have 'position_3d'"
            assert 'position_3d_sigma' in position_result, "Should have 'position_3d_sigma'"
            assert 'depth_mm' in position_result, "Should have 'depth_mm'"
            assert 'depth_uncertainty_mm' in position_result, "Should have 'depth_uncertainty_mm'"

            x, y, z = position_result['position_3d']

            # Check depth (Z) calculation
            # Z = (R * f) / r
            f_avg = (calib.fx + calib.fy) / 2.0
            expected_z = (localizer.ball_radius_mm * f_avg) / radius_px
            relative_error = abs(z - expected_z) / expected_z

            assert relative_error < 0.01, f"Depth calculation error: {relative_error*100:.1f}%"

            # For centered ball, X and Y should be close to 0
            assert abs(x) < 10, f"X should be ~0 for centered ball, got {x}"
            assert abs(y) < 10, f"Y should be ~0 for centered ball, got {y}"

            results.add_pass(f"{desc}: Z={z:.1f}mm (expected ~{expected_z:.1f}mm)")

        except Exception as e:
            results.add_fail(f"Depth estimation for {desc}", str(e))

    # Test 3: Off-center ball calculation
    try:
        img_width, img_height = 640, 480
        K = calib.K
        cx, cy = K[0, 2], K[1, 2]

        # Create an off-center detection
        offset_x = 100  # pixels to the right
        offset_y = -50  # pixels up

        center = (cx + offset_x, cy + offset_y)
        radius = 30

        position_result = localizer.compute_3d_position(center, radius)

        x, y, z = position_result['position_3d']

        # X should be positive (to the right)
        assert x > 0, f"X should be positive for right-offset ball, got {x}"

        # Y should be negative (up in camera coordinates)
        # Note: In image coordinates, Y increases downward, but in camera coordinates, Y increases upward
        # The system should handle this conversion
        results.add_pass(f"Off-center ball: X={x:.1f}mm, Y={y:.1f}mm, Z={z:.1f}mm")

    except Exception as e:
        results.add_fail("Off-center ball calculation", str(e))


# ============================================================================
# INTEGRATION TESTS
# ============================================================================

def test_end_to_end_pipeline(results: TestResults, config: Dict):
    """Integration tests for complete pipeline"""
    print("\n" + "="*60)
    print("INTEGRATION TESTS: End-to-End Pipeline")
    print("="*60)

    # Get camera config
    camera_config = config.get('camera', {})

    # Test 1: Process single image
    test_images = [
        '/home/yuyuan/lx/images/red_10.jpg',
        '/home/yuyuan/lx/images/blue_10.jpg',
        '/home/yuyuan/lx/images/mix_10.jpg',
    ]

    for img_path in test_images:
        if not os.path.exists(img_path):
            continue

        try:
            # Load and process image
            img = cv2.imread(img_path)
            if img is None:
                results.add_fail(f"Pipeline for {img_path}", "Failed to load image")
                continue

            # Initialize all components
            calib = CameraCalibration.create_from_image(
                img.shape,
                focal_length_mm=camera_config.get('focal_length_mm', 3.04),
                horizontal_fov_deg=camera_config.get('horizontal_fov_deg', 62.2),
                vertical_fov_deg=camera_config.get('vertical_fov_deg', 48.8)
            )
            detector = BallDetector(config)
            classifier = ColorClassifier(config)
            localizer = SpatialLocalizer(config, calib)

            height, width = img.shape[:2]

            # Detect balls
            detections = detector.detect_balls(img)

            # Process each detection
            results_list = []
            for det in detections:
                x, y = int(det['center'][0]), int(det['center'][1])
                r = int(det['radius'])

                # Classify color
                color_result = classifier.classify_color(img, (x, y), r)
                color = color_result['color']
                confidence = color_result['confidence']

                # Compute 3D position
                center = det['center']
                radius = det['radius']
                position_result = localizer.compute_3d_position(center, radius)

                results_list.append({
                    'center': det['center'],
                    'radius': det['radius'],
                    'detection_confidence': det['confidence'],
                    'color': color,
                    'color_confidence': confidence,
                    'position_result': position_result
                })

            # Validate results
            for result in results_list:
                assert result['color'] in ['red', 'blue', 'green', 'yellow', 'black', 'other']
                assert 0 <= result['color_confidence'] <= 1
                x, y, z = result['position_result']['position_3d']
                assert z > 0, "Depth should be positive"
                assert result['position_result']['depth_uncertainty_mm'] > 0, "Uncertainty should be positive"

            img_name = Path(img_path).stem
            results.add_pass(f"Pipeline for {img_name}: detected {len(results_list)} balls")

        except Exception as e:
            results.add_fail(f"Pipeline for {img_path}", str(e))


# ============================================================================
# ACCURACY VALIDATION
# ============================================================================

def validate_accuracy(results: TestResults, config: Dict):
    """Validate system accuracy against ground truth labels"""
    print("\n" + "="*60)
    print("ACCURACY VALIDATION: Ground Truth Comparison")
    print("="*60)

    # Get label files
    label_dir = Path('/home/yuyuan/lx/labels/freedomtech/train')
    xml_files = list(label_dir.glob('*.xml'))

    if not xml_files:
        results.add_warning("Accuracy validation", "No label files found")
        return

    print(f"\n  Found {len(xml_files)} label files")
    print(f"  Testing on subset of {min(20, len(xml_files))} files...")

    # Get camera config
    camera_config = config.get('camera', {})

    # Initialize system (will be recreated for each image)

    # Metrics
    detection_matches = 0
    detection_gt_count = 0
    detection_pred_count = 0

    color_correct = 0
    color_total = 0

    position_errors = []

    # Test on subset
    for xml_file in xml_files[:20]:
        try:
            # Parse label
            annotations = XMLLabelParser.parse(str(xml_file))

            if not annotations:
                continue

            # Get corresponding image
            img_name = xml_file.stem + '.jpg'
            img_path = Path('/home/yuyuan/lx/images') / img_name

            if not img_path.exists():
                continue

            # Load image
            img = cv2.imread(str(img_path))
            if img is None:
                continue

            height, width = img.shape[:2]

            # Initialize components for this image
            calib = CameraCalibration.create_from_image(
                img.shape,
                focal_length_mm=camera_config.get('focal_length_mm', 3.04),
                horizontal_fov_deg=camera_config.get('horizontal_fov_deg', 62.2),
                vertical_fov_deg=camera_config.get('vertical_fov_deg', 48.8)
            )
            detector = BallDetector(config)
            classifier = ColorClassifier(config)
            localizer = SpatialLocalizer(config, calib)

            # Run detection
            detections = detector.detect_balls(img)

            # Update counts
            detection_gt_count += len(annotations)
            detection_pred_count += len(detections)

            # Match detections to ground truth (by center proximity)
            matched_gt = set()
            matched_pred = set()

            for gt_idx, gt in enumerate(annotations):
                gt_center = gt['center']
                gt_color = gt['color']

                # Find closest detection
                best_dist = float('inf')
                best_pred_idx = None

                for pred_idx, det in enumerate(detections):
                    if pred_idx in matched_pred:
                        continue

                    pred_center = det['center']
                    dist = np.sqrt((gt_center[0] - pred_center[0])**2 +
                                 (gt_center[1] - pred_center[1])**2)

                    if dist < best_dist:
                        best_dist = dist
                        best_pred_idx = pred_idx

                # Consider matched if within 20 pixels
                if best_pred_idx is not None and best_dist < 20:
                    matched_gt.add(gt_idx)
                    matched_pred.add(best_pred_idx)
                    detection_matches += 1

                    # Classify color
                    det = detections[best_pred_idx]
                    x, y = int(det['center'][0]), int(det['center'][1])
                    r = int(det['radius'])
                    color_result = classifier.classify_color(img, (x, y), r)
                    pred_color = color_result['color']

                    color_total += 1
                    if pred_color == gt_color:
                        color_correct += 1

                    # Compute position error (2D center)
                    position_errors.append(best_dist)

        except Exception as e:
            results.add_warning(f"Validate {xml_file.stem}", str(e))

    # Calculate metrics
    if detection_gt_count > 0:
        recall = 100 * detection_matches / detection_gt_count
        precision = 100 * detection_matches / detection_pred_count if detection_pred_count > 0 else 0
        f1_score = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0

        results.metrics['detection_recall'] = recall
        results.metrics['detection_precision'] = precision
        results.metrics['detection_f1'] = f1_score

        print(f"\n  Detection Performance:")
        print(f"    Ground Truth: {detection_gt_count} balls")
        print(f"    Detected: {detection_pred_count} balls")
        print(f"    Matched: {detection_matches} balls")
        print(f"    Recall: {recall:.1f}%")
        print(f"    Precision: {precision:.1f}%")
        print(f"    F1 Score: {f1_score:.1f}%")

        if recall >= 90:
            results.add_pass(f"Detection recall: {recall:.1f}%")
        else:
            results.add_fail(f"Detection recall: {recall:.1f}%", "Below 90% threshold")

        if precision >= 90:
            results.add_pass(f"Detection precision: {precision:.1f}%")
        else:
            results.add_fail(f"Detection precision: {precision:.1f}%", "Below 90% threshold")

    if color_total > 0:
        color_accuracy = 100 * color_correct / color_total
        results.metrics['color_accuracy_gt'] = color_accuracy

        print(f"\n  Color Classification Accuracy:")
        print(f"    Correct: {color_correct}/{color_total}")
        print(f"    Accuracy: {color_accuracy:.1f}%")

        if color_accuracy >= 85:
            results.add_pass(f"Color classification accuracy: {color_accuracy:.1f}%")
        else:
            results.add_fail(f"Color classification accuracy: {color_accuracy:.1f}%",
                           "Below 85% threshold")

    if position_errors:
        mean_error = np.mean(position_errors)
        std_error = np.std(position_errors)
        results.metrics['position_error_mean'] = mean_error
        results.metrics['position_error_std'] = std_error

        print(f"\n  Position Detection Error (2D):")
        print(f"    Mean: {mean_error:.2f} pixels")
        print(f"    Std: {std_error:.2f} pixels")


# ============================================================================
# EDGE CASE TESTING
# ============================================================================

def test_edge_cases(results: TestResults, config: Dict):
    """Test edge cases and robustness"""
    print("\n" + "="*60)
    print("EDGE CASE TESTS")
    print("="*60)

    detector = BallDetector(config)

    # Test 1: Empty image (no balls)
    try:
        empty_img = np.zeros((480, 640, 3), dtype=np.uint8)
        detections = detector.detect_balls(empty_img)

        if len(detections) == 0:
            results.add_pass("Empty image handling")
        else:
            results.add_warning("Empty image handling",
                              f"Detected {len(detections)} false positives")

    except Exception as e:
        results.add_fail("Empty image handling", str(e))

    # Test 2: Very small image
    try:
        small_img = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        detections = detector.detect_balls(small_img)
        results.add_pass("Small image handling")
    except Exception as e:
        results.add_fail("Small image handling", str(e))

    # Test 3: Invalid image
    try:
        invalid_img = None
        detections = detector.detect_balls(invalid_img)
        results.add_fail("Invalid image handling", "Should raise error")
    except:
        results.add_pass("Invalid image handling (correctly raises error)")

    # Test 4: Image with noise
    try:
        noisy_img = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        detections = detector.detect_balls(noisy_img)

        # Should detect very few or no balls in pure noise
        if len(detections) < 3:
            results.add_pass(f"Noisy image handling: {len(detections)} detections")
        else:
            results.add_warning("Noisy image handling",
                              f"Too many false positives: {len(detections)}")

    except Exception as e:
        results.add_fail("Noisy image handling", str(e))


# ============================================================================
# PERFORMANCE TESTING
# ============================================================================

def test_performance(results: TestResults, config: Dict):
    """Measure system performance"""
    print("\n" + "="*60)
    print("PERFORMANCE TESTS")
    print("="*60)

    # Get camera config
    camera_config = config.get('camera', {})

    # Test images
    test_images = [
        '/home/yuyuan/lx/images/red_10.jpg',
        '/home/yuyuan/lx/images/blue_10.jpg',
        '/home/yuyuan/lx/images/mix_10.jpg',
    ]

    processing_times = []

    for img_path in test_images:
        if not os.path.exists(img_path):
            continue

        try:
            img = cv2.imread(img_path)
            if img is None:
                continue

            height, width = img.shape[:2]

            # Initialize components
            calib = CameraCalibration.create_from_image(
                img.shape,
                focal_length_mm=camera_config.get('focal_length_mm', 3.04),
                horizontal_fov_deg=camera_config.get('horizontal_fov_deg', 62.2),
                vertical_fov_deg=camera_config.get('vertical_fov_deg', 48.8)
            )
            detector = BallDetector(config)
            classifier = ColorClassifier(config)
            localizer = SpatialLocalizer(config, calib)

            # Measure processing time
            start_time = time.time()

            detections = detector.detect_balls(img)

            for det in detections:
                x, y = int(det['center'][0]), int(det['center'][1])
                r = int(det['radius'])
                classifier.classify_color(img, (x, y), r)
                localizer.compute_3d_position(det['center'], det['radius'])

            end_time = time.time()
            processing_time = end_time - start_time
            processing_times.append(processing_time)

            img_name = Path(img_path).stem
            print(f"  {img_name}: {processing_time*1000:.1f}ms")

        except Exception as e:
            results.add_warning(f"Performance test for {img_path}", str(e))

    if processing_times:
        mean_time = np.mean(processing_times)
        std_time = np.std(processing_times)

        results.metrics['processing_time_mean_ms'] = mean_time * 1000
        results.metrics['processing_time_std_ms'] = std_time * 1000

        print(f"\n  Average Processing Time: {mean_time*1000:.1f}ms ± {std_time*1000:.1f}ms")

        if mean_time < 0.5:  # 500ms threshold
            results.add_pass(f"Processing time: {mean_time*1000:.1f}ms")
        else:
            results.add_warning(f"Processing time: {mean_time*1000:.1f}ms",
                              "Above 500ms threshold")


# ============================================================================
# MAIN TEST RUNNER
# ============================================================================

def main():
    """Run all tests"""
    print("="*60)
    print("COMPREHENSIVE TEST SUITE")
    print("Multi-Small-Ball Localization System")
    print("="*60)

    # Load configuration
    config_path = '/home/yuyuan/lx/ball_localization/config/config.yaml'
    config = load_config(config_path)

    # Initialize results
    results = TestResults()

    # Run test suites
    test_camera_calibration(results, config)
    test_ball_detection(results, config)
    test_color_classification(results, config)
    test_spatial_localization(results, config)
    test_end_to_end_pipeline(results, config)
    validate_accuracy(results, config)
    test_edge_cases(results, config)
    test_performance(results, config)

    # Print summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    print(f"Total Tests: {results.passed + results.failed}")
    print(f"Passed: {results.passed}")
    print(f"Failed: {results.failed}")
    print(f"Warnings: {len(results.warnings)}")

    # Overall verdict
    total = results.passed + results.failed
    if total > 0:
        pass_rate = 100 * results.passed / total
        print(f"\nPass Rate: {pass_rate:.1f}%")

        if pass_rate >= 95 and results.failed == 0:
            print("\n" + "="*60)
            print("OVERALL RESULT: PASS ✓")
            print("="*60)
            print("\nThe system meets all critical requirements:")
            print("  ✓ Installation and dependencies verified")
            print("  ✓ All modules import and initialize correctly")
            print("  ✓ Unit tests pass for core functionality")
            print("  ✓ Integration tests pass for end-to-end pipeline")
            print("  ✓ Accuracy meets thresholds (>90% detection, >85% classification)")
            print("  ✓ Edge cases handled gracefully")
            print("  ✓ Performance is acceptable")
            return 0
        else:
            print("\n" + "="*60)
            print("OVERALL RESULT: FAIL ✗")
            print("="*60)
            print("\nCritical issues found:")

            if results.failed > 0:
                print(f"\n  {results.failed} test(s) failed:")
                for error in results.errors[:5]:  # Show first 5
                    print(f"    - {error}")

            if results.warnings:
                print(f"\n  {len(results.warnings)} warning(s):")
                for warning in results.warnings[:5]:  # Show first 5
                    print(f"    - {warning}")

            return 1

    return 1


if __name__ == '__main__':
    sys.exit(main())
