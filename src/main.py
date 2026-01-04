"""
Main Pipeline Module

This module integrates all components into a complete processing pipeline for
multi-ball target recognition and spatial localization.

Pipeline Stages:
---------------
1. Configuration loading
2. Camera calibration initialization
3. Image loading and preprocessing
4. Ball detection
5. Color classification
6. Spatial localization (3D position estimation)
7. Result visualization and export

Author: Code Writer
Date: 2026-01-04
"""

import os
import sys
import cv2
import numpy as np
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import argparse
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from calibration import CameraCalibration
from detection import BallDetector
from classification import ColorClassifier
from localization import SpatialLocalizer


class BallLocalizationPipeline:
    """
    Main pipeline for ball detection and localization.

    Attributes:
        config (Dict): Configuration dictionary
        calibration (CameraCalibration): Camera calibration object
        detector (BallDetector): Ball detector
        classifier (ColorClassifier): Color classifier
        localizer (SpatialLocalizer): Spatial localizer
    """

    def __init__(self, config_path: str):
        """
        Initialize pipeline with configuration.

        Args:
            config_path: Path to configuration YAML file
        """
        self.config = self._load_config(config_path)

        # Setup logging
        self._setup_logging()

        # Initialize components
        self.calibration = None
        self.detector = None
        self.classifier = None
        self.localizer = None

        logging.info("Pipeline initialized")

    def _load_config(self, config_path: str) -> Dict:
        """
        Load configuration from YAML file.

        Args:
            config_path: Path to config.yaml

        Returns:
            Configuration dictionary

        Raises:
            FileNotFoundError: If config file doesn't exist
        """
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"Config file not found: {config_path}")

        import yaml

        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)

        logging.info(f"Configuration loaded from {config_path}")

        return config

    def _setup_logging(self):
        """Setup logging configuration."""
        log_config = self.config.get('logging', {})
        log_level = log_config.get('level', 'INFO')
        log_file = log_config.get('log_file')
        save_logs = log_config.get('save_logs', True)

        # Configure root logger
        logging.basicConfig(
            level=getattr(logging, log_level),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )

        # Add file handler if needed
        if save_logs and log_file:
            log_dir = os.path.dirname(log_file)
            if log_dir and not os.path.exists(log_dir):
                os.makedirs(log_dir, exist_ok=True)

            file_handler = logging.FileHandler(log_file)
            file_handler.setLevel(logging.DEBUG)
            file_handler.setFormatter(
                logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            )
            logging.getLogger().addHandler(file_handler)

    def initialize_for_image(self, image: np.ndarray):
        """
        Initialize pipeline components for a specific image.

        Args:
            image: Input image
        """
        # Camera calibration
        camera_config = self.config.get('camera', {})
        self.calibration = CameraCalibration.create_from_image(
            image.shape,
            focal_length_mm=camera_config.get('focal_length_mm', 3.04),
            horizontal_fov_deg=camera_config.get('horizontal_fov_deg', 62.2),
            vertical_fov_deg=camera_config.get('vertical_fov_deg', 48.8)
        )

        # Ball detector
        self.detector = BallDetector(self.config)

        # Color classifier
        self.classifier = ColorClassifier(self.config)

        # Spatial localizer
        self.localizer = SpatialLocalizer(self.config, self.calibration)

        logging.info("Pipeline components initialized")

    def process_image(
        self,
        image: np.ndarray,
        image_name: str = "unknown"
    ) -> Dict:
        """
        Process a single image through the complete pipeline.

        Pipeline stages:
        ----------------
        1. Initialize components (if not already done)
        2. Detect balls
        3. Classify colors
        4. Compute 3D positions
        5. Generate visualization
        6. Format results

        Args:
            image: Input image (BGR)
            image_name: Name of the image (for logging/saving)

        Returns:
            Dictionary containing:
                - image_name: str
                - image_shape: tuple
                - num_balls: int
                - detections: list of ball dictionaries
                - calibration: dict
        """
        logging.info(f"Processing image: {image_name}")

        # Initialize if needed
        if self.calibration is None:
            self.initialize_for_image(image)

        # Stage 1: Detect balls
        logging.info("Stage 1: Detecting balls...")
        detections = self.detector.detect_balls(image)

        if not detections:
            logging.warning("No balls detected")
            return {
                'image_name': image_name,
                'image_shape': image.shape,
                'num_balls': 0,
                'detections': [],
                'calibration': self.calibration.get_calibration_dict()
            }

        # Stage 2: Classify colors
        logging.info("Stage 2: Classifying colors...")
        detections = self.classifier.classify_batch(image, detections)

        # Stage 3: Compute 3D positions
        logging.info("Stage 3: Computing 3D positions...")
        detections = self.localizer.localize_batch(detections)

        # Compile results
        result = {
            'image_name': image_name,
            'image_shape': image.shape,
            'num_balls': len(detections),
            'detections': [],
            'calibration': self.calibration.get_calibration_dict()
        }

        # Format detections for output
        for i, det in enumerate(detections):
            detection_dict = {
                'id': i + 1,
                'color': det.get('color', 'unknown'),
                'color_confidence': float(det.get('color_confidence', 0.0)),
                'bbox': list(det.get('bbox', [0, 0, 0, 0])),
                'center': list(det.get('center', [0, 0])),
                'radius_pixels': int(det.get('radius', 0)),
                'depth_mm': float(det.get('depth_mm', 0.0)),
                'depth_uncertainty_mm': float(det.get('depth_uncertainty_mm', 0.0)),
                'position_3d': [
                    float(x) for x in det.get('position_3d', [0, 0, 0])
                ],
                'position_3d_sigma': [
                    float(x) for x in det.get('position_3d_sigma', [0, 0, 0])
                ],
                'detection_confidence': float(det.get('confidence', 0.0))
            }
            result['detections'].append(detection_dict)

        logging.info(f"Processing complete: {len(detections)} balls detected")

        return result

    def visualize_results(
        self,
        image: np.ndarray,
        result: Dict
    ) -> np.ndarray:
        """
        Create visualization of detection results.

        Draws:
        - Bounding boxes
        - Circle outlines
        - Color labels
        - Depth information
        - 3D positions

        Args:
            image: Original image
            result: Processing result dictionary

        Returns:
            Annotated image
        """
        vis_config = self.config.get('output', {}).get('visualization', {})

        output = image.copy()

        for det in result['detections']:
            # Extract information
            color_name = det['color']
            bbox = det['bbox']
            center = tuple(map(int, det['center']))
            radius = det['radius_pixels']
            depth = det['depth_mm']
            position_3d = det['position_3d']
            confidence = det['detection_confidence']

            # Get color for visualization
            color = ColorClassifier.get_color_bgr(color_name)

            # Draw bounding box
            bbox_thickness = vis_config.get('bbox_thickness', 2)
            cv2.rectangle(
                output,
                (int(bbox[0]), int(bbox[1])),
                (int(bbox[2]), int(bbox[3])),
                color,
                bbox_thickness
            )

            # Draw circle
            cv2.circle(output, center, radius, color, 2)
            cv2.circle(output, center, 2, color, 3)

            # Prepare label text
            label_lines = []

            # Color label
            label_lines.append(f"{color_name.upper()}")

            # Confidence
            if vis_config.get('show_confidence', True):
                label_lines.append(f"conf: {confidence:.2f}")

            # Depth
            if vis_config.get('show_depth', True):
                label_lines.append(f"depth: {depth:.0f}mm")

            # 3D position
            if vis_config.get('show_3d_position', True):
                pos_str = f"({position_3d[0]:.0f}, {position_3d[1]:.0f}, {position_3d[2]:.0f})"
                label_lines.append(f"3D: {pos_str}")

            # Draw label
            y_offset = 0
            text_scale = vis_config.get('text_scale', 0.6)
            text_thickness = vis_config.get('text_thickness', 2)
            text_color = tuple(vis_config.get('text_color', [255, 255, 255]))

            for line in label_lines:
                y_pos = int(bbox[1]) - 10 - y_offset

                # Draw text with background for better visibility
                (text_width, text_height), _ = cv2.getTextSize(
                    line, cv2.FONT_HERSHEY_SIMPLEX, text_scale, text_thickness
                )

                cv2.rectangle(
                    output,
                    (int(bbox[0]), y_pos - text_height - 5),
                    (int(bbox[0]) + text_width + 10, y_pos + 5),
                    color,
                    -1
                )

                cv2.putText(
                    output,
                    line,
                    (int(bbox[0]) + 5, y_pos),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    text_scale,
                    text_color,
                    text_thickness
                )

                y_offset += text_height + 15

        return output

    def save_results(
        self,
        result: Dict,
        output_dir: str,
        image: Optional[np.ndarray] = None
    ):
        """
        Save results to JSON and optionally save visualization.

        Args:
            result: Processing result dictionary
            output_dir: Output directory path
            image: Original image (if visualization should be saved)
        """
        os.makedirs(output_dir, exist_ok=True)

        # Convert NumPy types to Python native types for JSON serialization
        def convert_to_serializable(obj):
            """Convert NumPy types to Python native types."""
            if isinstance(obj, dict):
                return {k: convert_to_serializable(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_to_serializable(item) for item in obj]
            elif isinstance(obj, tuple):
                return tuple(convert_to_serializable(item) for item in obj)
            elif isinstance(obj, (np.integer, np.int64, np.int32)):
                return int(obj)
            elif isinstance(obj, (np.floating, np.float64, np.float32)):
                return float(obj)
            elif isinstance(obj, np.ndarray):
                return obj.tolist()
            else:
                return obj

        serializable_result = convert_to_serializable(result)

        # Save JSON results
        json_path = os.path.join(output_dir, f"{result['image_name']}_results.json")
        with open(json_path, 'w') as f:
            json.dump(serializable_result, f, indent=2)

        logging.info(f"Results saved to {json_path}")

        # Save visualization if enabled and image provided
        output_config = self.config.get('output', {})

        if output_config.get('save_visualizations', True) and image is not None:
            vis_image = self.visualize_results(image, result)
            vis_path = os.path.join(output_dir, f"{result['image_name']}_annotated.jpg")
            cv2.imwrite(vis_path, vis_image)
            logging.info(f"Visualization saved to {vis_path}")


def process_single_image(
    config_path: str,
    image_path: str,
    output_dir: Optional[str] = None
) -> Dict:
    """
    Convenience function to process a single image.

    Args:
        config_path: Path to configuration file
        image_path: Path to input image
        output_dir: Output directory (optional)

    Returns:
        Processing result dictionary
    """
    # Load image
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")

    image = cv2.imread(image_path)
    if image is None:
        raise ValueError(f"Failed to load image: {image_path}")

    # Create pipeline
    pipeline = BallLocalizationPipeline(config_path)

    # Process
    result = pipeline.process_image(image, os.path.basename(image_path))

    # Save results
    if output_dir is None:
        output_dir = pipeline.config.get('processing', {}).get('output_dir', './output')

    pipeline.save_results(result, output_dir, image)

    return result


def process_directory(
    config_path: str,
    input_dir: str,
    output_dir: Optional[str] = None
) -> List[Dict]:
    """
    Process all images in a directory.

    Args:
        config_path: Path to configuration file
        input_dir: Input directory containing images
        output_dir: Output directory (optional)

    Returns:
        List of processing result dictionaries
    """
    pipeline = BallLocalizationPipeline(config_path)

    if output_dir is None:
        output_dir = pipeline.config.get('processing', {}).get('output_dir', './output')

    # Get supported image formats
    supported_formats = pipeline.config.get('processing', {}).get(
        'supported_formats', ['.jpg', '.jpeg', '.png', '.bmp']
    )

    # Find all images
    image_paths = []
    for ext in supported_formats:
        image_paths.extend(Path(input_dir).glob(f"*{ext}"))

    if not image_paths:
        logging.warning(f"No images found in {input_dir}")
        return []

    logging.info(f"Found {len(image_paths)} images to process")

    # Process each image
    results = []
    for i, image_path in enumerate(image_paths, 1):
        logging.info(f"Processing image {i}/{len(image_paths)}: {image_path.name}")

        try:
            image = cv2.imread(str(image_path))
            if image is None:
                logging.warning(f"Failed to load {image_path}")
                continue

            result = pipeline.process_image(image, image_path.stem)
            pipeline.save_results(result, output_dir, image)

            results.append(result)

        except Exception as e:
            logging.error(f"Error processing {image_path}: {e}")
            continue

    # Save summary
    summary = {
        'total_images': len(image_paths),
        'processed_images': len(results),
        'total_balls_detected': sum(r['num_balls'] for r in results),
        'timestamp': datetime.now().isoformat()
    }

    summary_path = os.path.join(output_dir, 'processing_summary.json')
    with open(summary_path, 'w') as f:
        json.dump(summary, f, indent=2)

    logging.info(f"Processing complete: {len(results)}/{len(image_paths)} images")
    logging.info(f"Summary saved to {summary_path}")

    return results


def main():
    """
    Main entry point for command-line usage.
    """
    parser = argparse.ArgumentParser(
        description='Multi-Small-Ball Target Recognition and Spatial Localization System',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process a single image
  python main.py --image /path/to/image.jpg

  # Process all images in a directory
  python main.py --directory /path/to/images/

  # Use custom config and output directory
  python main.py --image /path/to/image.jpg --config custom_config.yaml --output /path/to/output/

  # Run without saving visualizations
  python main.py --image /path/to/image.jpg --no-visualization
        """
    )

    parser.add_argument(
        '--config', '-c',
        type=str,
        default='/home/yuyuan/lx/ball_localization/config/config.yaml',
        help='Path to configuration file (default: config/config.yaml)'
    )

    parser.add_argument(
        '--image', '-i',
        type=str,
        help='Path to single input image'
    )

    parser.add_argument(
        '--directory', '-d',
        type=str,
        help='Path to input directory containing images'
    )

    parser.add_argument(
        '--output', '-o',
        type=str,
        help='Output directory (default: from config or ./output)'
    )

    parser.add_argument(
        '--no-visualization',
        action='store_true',
        help='Do not save visualization images'
    )

    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose output'
    )

    args = parser.parse_args()

    # Validate arguments
    if not args.image and not args.directory:
        parser.error("Either --image or --directory must be specified")

    if args.image and args.directory:
        parser.error("Cannot specify both --image and --directory")

    # Set logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    try:
        if args.image:
            # Process single image
            print(f"Processing single image: {args.image}")
            result = process_single_image(args.config, args.image, args.output)

            # Print summary
            print(f"\nResults:")
            print(f"  Image: {result['image_name']}")
            print(f"  Balls detected: {result['num_balls']}")

            for det in result['detections']:
                print(f"\n  Ball #{det['id']}:")
                print(f"    Color: {det['color']} (confidence: {det['color_confidence']:.3f})")
                print(f"    Depth: {det['depth_mm']:.1f} ± {det['depth_uncertainty_mm']:.1f} mm")
                print(f"    3D Position: {det['position_3d']} mm")

        else:
            # Process directory
            print(f"Processing directory: {args.directory}")
            results = process_directory(args.config, args.directory, args.output)

            # Print summary
            total_balls = sum(r['num_balls'] for r in results)
            print(f"\nProcessing complete:")
            print(f"  Images processed: {len(results)}")
            print(f"  Total balls detected: {total_balls}")

    except Exception as e:
        logging.error(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
