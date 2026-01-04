# Developer Guide
## Multi-Small-Ball Target Recognition and Spatial Localization System

**Version:** 1.0.0
**Date:** 2026-01-04
**Target Audience:** Contributors and Developers

---

## Table of Contents

1. [Introduction](#introduction)
2. [Development Environment Setup](#development-environment-setup)
3. [Code Organization](#code-organization)
4. [Coding Standards](#coding-standards)
5. [Testing](#testing)
6. [Debugging](#debugging)
7. [Adding Features](#adding-features)
8. [Performance Optimization](#performance-optimization)
9. [Documentation](#documentation)
10. [Contributing](#contributing)

---

## Introduction

### Purpose of This Guide

This guide helps developers and contributors understand the codebase, make modifications, add features, and maintain code quality. It complements the technical documentation by focusing on implementation details rather than algorithms.

### System Overview

The system is built as a **modular pipeline** with clear separation of concerns:

```
Input → Calibration → Detection → Classification → Localization → Output
```

Each module is independently testable and can be modified without affecting others (as long as the interface is maintained).

### Key Design Principles

1. **Modularity**: Each module has a single, well-defined responsibility
2. **Configurability**: All parameters externalized to `config.yaml`
3. **Testability**: Individual modules can be tested in isolation
4. **Maintainability**: Clear code structure, comprehensive comments
5. **Robustness**: Error handling, input validation, logging
6. **Mathematical Rigor**: All algorithms derived from first principles

---

## Development Environment Setup

### Prerequisites

**System Requirements:**
- Python 3.7 or higher
- 4 GB RAM minimum (8 GB recommended)
- 500 MB disk space

**Operating Systems:**
- Linux (Ubuntu 20.04+ recommended)
- macOS 10.15+
- Windows 10/11 with WSL2

### Installation Steps

#### 1. Clone Repository

```bash
cd /home/yuyuan/lx/ball_localization
```

#### 2. Create Virtual Environment (Recommended)

```bash
# Using venv
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Or using conda
conda create -n ball_localization python=3.11
conda activate ball_localization
```

#### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

**Dependencies:**
- `numpy >= 1.21.0` - Numerical computations
- `opencv-python >= 4.5.0` - Computer vision operations
- `PyYAML >= 6.0` - Configuration file parsing

#### 4. Verify Installation

```bash
python -c "import cv2; import numpy; import yaml; print('All dependencies installed!')"
```

#### 5. Run Tests

```bash
# Run all tests
python tests/test_comprehensive.py

# Run individual module tests
python src/calibration.py
python src/detection.py
python src/classification.py
python src/localization.py
```

### Development Tools

#### Recommended IDEs

1. **PyCharm Professional** (Best for Python)
   - Built-in debugger
   - Code completion
   - Version control integration

2. **VS Code** (Free, Lightweight)
   - Python extension
   - YAML extension
   - Integrated terminal

3. **Jupyter Lab** (For experimentation)
   - Interactive development
   - Visualization support

#### Useful Python Packages for Development

```bash
# Code quality
pip install pylint black isort

# Testing
pip install pytest pytest-cov

# Documentation
pip install sphinx sphinx-rtd-theme

# Profiling
pip install line_profiler memory_profiler
```

---

## Code Organization

### Directory Structure

```
ball_localization/
├── src/                      # Source code
│   ├── __init__.py          # Package initialization
│   ├── calibration.py       # Camera calibration (279 lines)
│   ├── detection.py         # Ball detection (474 lines)
│   ├── classification.py    # Color classification (257 lines)
│   ├── localization.py      # 3D localization (329 lines)
│   └── main.py             # Main pipeline (478 lines)
│
├── config/                   # Configuration files
│   └── config.yaml          # Main configuration
│
├── tests/                    # Test files
│   ├── test_comprehensive.py # Integration tests
│   └── install_dependencies.sh
│
├── docs/                     # Documentation
│   ├── TECHNICAL_DOCUMENTATION.md
│   ├── DEVELOPER_GUIDE.md   # This file
│   ├── VALIDATION_REPORT.md
│   └── QUICK_REFERENCE.md
│
├── output/                   # Generated output (created at runtime)
│   ├── *_results.json      # JSON results
│   ├── *_annotated.jpg     # Visualizations
│   └── system.log          # Log files
│
├── README.md                 # User documentation
├── PROJECT_SUMMARY.md        # Implementation summary
├── requirements.txt          # Python dependencies
└── demo.py                   # Mathematical demonstration
```

### Module Responsibilities

#### calibration.py

**Responsibility:** Compute camera intrinsic parameters

**Key Classes:**
- `CameraCalibration`: Main calibration class

**Key Functions:**
- `_compute_focal_lengths()`: Calculate fx, fy from FoV
- `_compute_principal_point()`: Calculate cx, cy
- `_compute_intrinsic_matrix()`: Build intrinsic matrix
- `pixel_to_ray()`: Convert pixel to 3D ray

**Dependencies:**
- `numpy` for array operations
- `typing` for type hints
- `logging` for debug output

#### detection.py

**Responsibility:** Detect circular shapes in images

**Key Classes:**
- `BallDetector`: Main detector class

**Key Functions:**
- `preprocess_image()`: Blur + CLAHE enhancement
- `detect_circles_hough()`: Hough circle transform
- `detect_circles_contours()`: Contour-based detection
- `non_maximum_suppression()`: Remove duplicates
- `detect_balls()`: Main detection interface

**Dependencies:**
- `cv2` for image processing
- `numpy` for numerical operations

#### classification.py

**Responsibility:** Classify ball colors using HSV analysis

**Key Classes:**
- `ColorClassifier`: Main classifier class

**Key Functions:**
- `extract_ball_region()`: Mask circular region
- `count_pixels_in_range()`: Count matching pixels
- `classify_color()`: Single ball classification
- `classify_batch()`: Multiple ball classification

**Dependencies:**
- `cv2` for color space conversion
- `numpy` for array masking

#### localization.py

**Responsibility:** Compute 3D positions from 2D detections

**Key Classes:**
- `SpatialLocalizer`: Main localizer class

**Key Functions:**
- `compute_depth()`: Estimate Z from radius
- `compute_3d_position()`: Full (X, Y, Z) calculation
- `localize_batch()`: Process multiple detections

**Dependencies:**
- `numpy` for arithmetic
- `calibration` for camera parameters

#### main.py

**Responsibility:** Integrate all modules into complete pipeline

**Key Classes:**
- `BallLocalizationPipeline`: Main pipeline class

**Key Functions:**
- `process_image()`: Single image processing
- `process_directory()`: Batch processing
- `save_results()`: JSON and visualization export
- `visualize_results()`: Annotate images

**Dependencies:**
- All other modules
- `yaml` for config loading
- `argparse` for CLI

### Import Dependencies

```
main.py
  ├─→ calibration.py
  │    └─→ numpy, logging
  │
  ├─→ detection.py
  │    └─→ cv2, numpy, logging
  │
  ├─→ classification.py
  │    └─→ cv2, numpy, logging
  │
  └─→ localization.py
       └─→ numpy, logging, calibration.py
```

**Note:** There are no circular dependencies. Each module can be imported and tested independently.

---

## Coding Standards

### Python Style Guide

The codebase follows **PEP 8** guidelines with some modifications:

#### Naming Conventions

```python
# Classes: PascalCase
class CameraCalibration:
    pass

# Functions and variables: snake_case
def compute_focal_length():
    pixel_count = 100

# Constants: UPPER_SNAKE_CASE
DEFAULT_COLOR_RANGES = {...}

# Private methods: leading underscore
def _compute_focal_lengths(self):
    pass
```

#### Type Hints

All functions should have type hints:

```python
from typing import Tuple, Dict, List, Optional

def compute_depth(
    self,
    radius_pixels: float,
    focal_length_pixels: float
) -> Tuple[float, float]:
    """
    Compute depth from observed radius.

    Args:
        radius_pixels: Observed ball radius in pixels
        focal_length_pixels: Camera focal length in pixels

    Returns:
        Tuple of (depth_mm, uncertainty_mm)
    """
    depth_mm = (self.ball_radius_mm * focal_length_pixels) / radius_pixels
    return depth_mm, uncertainty_mm
```

#### Docstrings

All functions, classes, and modules should have Google-style docstrings:

```python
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

    Raises:
        ValueError: If center or radius is invalid

    Example:
        >>> classifier = ColorClassifier(config)
        >>> result = classifier.classify_color(image, (100, 100), 50)
        >>> print(result['color'])
        'red'
    """
```

#### Code Formatting

```bash
# Use Black for automatic formatting
pip install black
black src/

# Use isort for import sorting
pip install isort
isort src/
```

### Error Handling Standards

#### Input Validation

All public functions should validate inputs:

```python
def compute_depth(self, radius_pixels: float, focal_length_pixels: float) -> Tuple[float, float]:
    """Compute depth from observed radius."""
    # Validate inputs
    if radius_pixels <= 0:
        raise ValueError(f"Radius must be positive, got {radius_pixels}")

    if focal_length_pixels <= 0:
        raise ValueError(f"Focal length must be positive, got {focal_length_pixels}")

    # Compute...
```

#### Exception Handling

```python
try:
    # Risky operation
    result = risky_operation()
except SpecificException as e:
    logging.error(f"Operation failed: {e}")
    # Handle gracefully
    return None
except Exception as e:
    logging.critical(f"Unexpected error: {e}")
    raise  # Re-raise for caller to handle
```

#### Logging Standards

```python
import logging

# DEBUG: Detailed information for diagnosing problems
logging.debug(f"Computed focal lengths: fx={fx:.2f}, fy={fy:.2f}")

# INFO: Confirmation that things are working as expected
logging.info(f"Detected {len(detections)} balls")

# WARNING: Something unexpected happened, but software still works
logging.warning(f"Depth {depth_mm:.1f} outside reasonable range")

# ERROR: Serious problem, software didn't perform a function
logging.error(f"Failed to load image: {image_path}")

# CRITICAL: Serious error, program itself may be unable to continue
logging.critical(f"Camera calibration failed: {e}")
```

### Configuration Standards

#### Adding New Configuration Parameters

1. **Add to config.yaml:**

```yaml
# New parameter
detection:
  new_parameter: value
```

2. **Add to module __init__:**

```python
def __init__(self, config: Dict):
    detection_config = config.get('detection', {})
    self.new_parameter = detection_config.get('new_parameter', default_value)
```

3. **Document in TECHNICAL_DOCUMENTATION.md**

---

## Testing

### Testing Strategy

The system uses a **multi-level testing approach**:

1. **Unit Tests**: Test individual functions and classes
2. **Integration Tests**: Test module interactions
3. **Accuracy Tests**: Validate against ground truth
4. **Performance Tests**: Measure speed and resource usage

### Test Structure

```python
# tests/test_comprehensive.py

import unittest
import sys
sys.path.insert(0, '/home/yuyuan/lx/ball_localization')

from src.calibration import CameraCalibration
from src.detection import BallDetector
from src.classification import ColorClassifier
from src.localization import SpatialLocalizer

class TestCalibration(unittest.TestCase):
    """Test camera calibration module."""

    def setUp(self):
        """Set up test fixtures."""
        self.calib = CameraCalibration(
            focal_length_mm=3.04,
            horizontal_fov_deg=62.2,
            vertical_fov_deg=48.8,
            image_width=640,
            image_height=480
        )

    def test_focal_length_computation(self):
        """Test that focal lengths are computed correctly."""
        self.assertAlmostEqual(self.calib.fx, 530.47, places=1)
        self.assertAlmostEqual(self.calib.fy, 529.08, places=1)

    def test_principal_point(self):
        """Test that principal point is at image center."""
        self.assertEqual(self.calib.cx, 320.0)
        self.assertEqual(self.calib.cy, 240.0)

# ... more tests ...
```

### Running Tests

#### Run All Tests

```bash
python tests/test_comprehensive.py
```

#### Run Specific Test Class

```bash
python -m pytest tests/test_comprehensive.py::TestCalibration
```

#### Run with Coverage

```bash
pip install pytest pytest-cov
pytest --cov=src --cov-report=html
```

### Writing New Tests

#### Unit Test Template

```python
import unittest
import numpy as np
import cv2

class TestNewFeature(unittest.TestCase):
    """Test new feature."""

    def setUp(self):
        """Set up test fixtures before each test."""
        # Create test data
        self.test_image = np.zeros((480, 640, 3), dtype=np.uint8)

    def tearDown(self):
        """Clean up after each test."""
        pass

    def test_basic_functionality(self):
        """Test that basic functionality works."""
        result = function_to_test(self.test_image)
        self.assertIsNotNone(result)
        self.assertEqual(result['expected_field'], expected_value)

    def test_edge_cases(self):
        """Test edge cases."""
        # Empty input
        result = function_to_test(None)
        self.assertIsNone(result)

        # Invalid input
        with self.assertRaises(ValueError):
            function_to_test(invalid_input)

    def test_performance(self):
        """Test performance requirements."""
        import time
        start = time.time()
        result = function_to_test(large_input)
        elapsed = time.time() - start
        self.assertLess(elapsed, 1.0)  # Should complete in <1 second
```

### Test Data

#### Creating Synthetic Test Images

```python
def create_synthetic_ball_image(
    background_color=(100, 100, 100),
    balls=[((200, 200), 40, (0, 0, 255))]  # (center, radius, color)
):
    """Create synthetic image with colored balls."""
    image = np.zeros((480, 640, 3), dtype=np.uint8)
    image[:] = background_color

    for (x, y), radius, color in balls:
        cv2.circle(image, (x, y), radius, color, -1)

    return image
```

#### Using Real Test Data

Place test images in:
```
tests/test_images/
├── red_balls/
├── blue_balls/
└── mixed/
```

### Continuous Integration

#### GitHub Actions Example

```yaml
# .github/workflows/test.yml

name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v2
    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: 3.11
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install pytest pytest-cov
    - name: Run tests
      run: |
        pytest --cov=src --cov-report=xml
    - name: Upload coverage
      uses: codecov/codecov-action@v2
```

---

## Debugging

### Debugging Tools

#### 1. Logging

Enable verbose logging:

```python
import logging

# Set logging level
logging.basicConfig(level=logging.DEBUG)

# Or in code
logging.getLogger().setLevel(logging.DEBUG)
```

#### 2. Print Statements (Quick Debugging)

```python
def debug_function(image):
    print(f"Image shape: {image.shape}")
    print(f"Image dtype: {image.dtype}")
    print(f"Image range: [{image.min()}, {image.max()}]")
```

#### 3. Python Debugger (pdb)

```python
import pdb

def function_with_bug():
    result = some_computation()
    pdb.set_trace()  # Execution stops here
    another_computation(result)
```

**Common pdb commands:**
- `n` (next): Execute next line
- `s` (step): Step into function
- `c` (continue): Continue execution
- `p variable` (print): Print variable value
- `l` (list): Show current code
- `q` (quit): Quit debugger

#### 4. IDE Debuggers

**PyCharm:**
1. Set breakpoints by clicking line number
2. Click Debug button (or Shift+F9)
3. Use debug panel to inspect variables

**VS Code:**
1. Set breakpoints (click left of line number)
2. Press F5 or click "Run and Debug"
3. Use debug toolbar

### Common Debugging Scenarios

#### Scenario 1: No Balls Detected

**Debug Steps:**

1. **Check preprocessing output:**

```python
detector = BallDetector(config)
gray = detector.preprocess_image(image)

# Save preprocessed image
cv2.imwrite('debug_preprocessed.jpg', gray)
```

2. **Check Hough parameters:**

```python
# Lower threshold to see if any circles detected
config['detection']['hough_param2'] = 20
detector = BallDetector(config)
detections = detector.detect_balls(image)
print(f"Detected {len(detections)} with param2=20")
```

3. **Visualize edge detection:**

```python
import cv2
gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
edges = cv2.Canny(gray, 50, 100)
cv2.imwrite('debug_edges.jpg', edges)
```

#### Scenario 2: Wrong Color Classification

**Debug Steps:**

1. **Check HSV values:**

```python
hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

# Extract ball region
mask = np.zeros(image.shape[:2], dtype=np.uint8)
cv2.circle(mask, center, radius, 255, -1)
ball_hsv = hsv[mask > 0]

# Print HSV statistics
print(f"H range: [{ball_hsv[:, 0].min()}, {ball_hsv[:, 0].max()}]")
print(f"S range: [{ball_hsv[:, 1].min()}, {ball_hsv[:, 1].max()}]")
print(f"V range: [{ball_hsv[:, 2].min()}, {ball_hsv[:, 2].max()}]")
```

2. **Visualize color masks:**

```python
# Create mask for red color
lower_red1 = np.array([0, 100, 100])
upper_red1 = np.array([10, 255, 255])
mask1 = cv2.inRange(hsv, lower_red1, upper_red1)

# Save visualization
cv2.imwrite('debug_red_mask.jpg', mask1)
```

#### Scenario 3: Incorrect Depth Estimates

**Debug Steps:**

1. **Check calibration:**

```python
calib = CameraCalibration.create_from_image(image.shape)
print(f"fx: {calib.fx}, fy: {calib.fy}")
print(f"cx: {calib.cx}, cy: {calib.cy}")
```

2. **Check radius measurement:**

```python
print(f"Detected radius: {detection['radius']} pixels")

# Manually verify
annotated = cv2.circle(image.copy(), center, radius, (0, 255, 0), 2)
cv2.imwrite('debug_radius.jpg', annotated)
```

3. **Calculate expected depth:**

```python
ball_radius_mm = 25.0
focal_length_px = calib.fx
observed_radius_px = detection['radius']

expected_depth = (ball_radius_mm * focal_length_px) / observed_radius_px
print(f"Expected depth: {expected_depth:.1f} mm")
```

### Performance Profiling

#### Profile Execution Time

```python
import line_profiler

%load_ext line_profiler

# Profile a function
%lprun -f BallDetector.detect_balls detector.detect_balls(image)
```

#### Profile Memory Usage

```python
from memory_profiler import profile

@profile
def detect_balls_memory_intensive(self, image):
    # ... code ...
    pass

# Run with
python -m memory_profiler script.py
```

---

## Adding Features

### Feature Development Workflow

1. **Design Phase**
   - Define feature requirements
   - Design interface/API
   - Consider impact on existing code

2. **Implementation Phase**
   - Create new module or extend existing
   - Follow coding standards
   - Add type hints and docstrings

3. **Testing Phase**
   - Write unit tests
   - Write integration tests
   - Test on real data

4. **Documentation Phase**
   - Update technical documentation
   - Update user guide
   - Add examples

5. **Review Phase**
   - Code review (if team)
   - Performance testing
   - Final validation

### Example: Adding a New Detection Method

#### Step 1: Define Interface

```python
# In src/detection.py

class BallDetector:
    def detect_circles_edge_based(self, gray: np.ndarray) -> List[Dict]:
        """
        Detect circles using edge-based method.

        Args:
            gray: Grayscale image

        Returns:
            List of detection dictionaries
        """
        # Implementation here
        pass
```

#### Step 2: Implement

```python
def detect_circles_edge_based(self, gray: np.ndarray) -> List[Dict]:
    """Detect circles using edge-based method."""
    # Detect edges
    edges = cv2.Canny(gray, 50, 150)

    # Find contours
    contours, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)

    detections = []
    for contour in contours:
        # Fit circle to contour
        (x, y), radius = cv2.minEnclosingCircle(contour)

        # Compute confidence
        confidence = self._estimate_circle_confidence(gray, int(x), int(y), int(radius))

        detections.append({
            'center': (int(x), int(y)),
            'radius': int(radius),
            'confidence': confidence,
            'method': 'edge'
        })

    return detections
```

#### Step 3: Integrate

```python
def detect_balls(self, image: np.ndarray, use_edge_method: bool = False) -> List[Dict]:
    """Detect balls in an image."""
    gray = self.preprocess_image(image)

    if use_edge_method:
        detections = self.detect_circles_edge_based(gray)
    else:
        detections = self.detect_circles_hough(gray)

    # Rest of pipeline...
```

#### Step 4: Add Configuration

```yaml
# In config/config.yaml
detection:
  method: "hough"  # or "edge"
  edge_threshold: 50
```

#### Step 5: Add Tests

```python
def test_edge_detection(self):
    """Test edge-based detection."""
    detector = BallDetector(config)
    image = load_test_image()
    detections = detector.detect_circles_edge_based(image)
    self.assertGreater(len(detections), 0)
```

#### Step 6: Update Documentation

```markdown
# In docs/TECHNICAL_DOCUMENTATION.md

### Detection Methods

#### Method A: Hough Circle Transform
...

#### Method B: Edge-Based Detection (New)
...
```

### Example: Supporting Multiple Ball Sizes

#### Step 1: Update Configuration

```yaml
# In config/config.yaml
ball:
  radius_mm: 25.0
  # OR
  possible_radii_mm: [20.0, 25.0, 30.0]  # Multiple sizes
```

#### Step 2: Update Localization

```python
# In src/localization.py

class SpatialLocalizer:
    def __init__(self, config: Dict, calibration: CameraCalibration):
        # Existing code...
        self.possible_radii = config.get('ball', {}).get('possible_radii_mm', [25.0])

    def compute_3d_position_with_size_estimation(
        self,
        center_pixel: Tuple[int, int],
        radius_pixels: float
    ) -> Dict:
        """Compute 3D position and estimate ball size."""
        results = []

        for ball_radius in self.possible_radii:
            # Compute depth for this size
            depth_mm = (ball_radius * self.calib.fx) / radius_pixels

            # Evaluate likelihood based on depth prior
            likelihood = self._evaluate_depth_likelihood(depth_mm)

            results.append({
                'ball_radius_mm': ball_radius,
                'depth_mm': depth_mm,
                'likelihood': likelihood
            })

        # Select most likely size
        best = max(results, key=lambda x: x['likelihood'])

        # Compute full 3D position
        # ...
```

---

## Performance Optimization

### Profiling and Bottleneck Identification

#### 1. Identify Bottlenecks

```python
import cProfile
import pstats

# Profile the pipeline
profiler = cProfile.Profile()
profiler.enable()

result = pipeline.process_image(image, 'test')

profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats('cumulative')
stats.print_stats(20)  # Top 20 functions
```

#### 2. Memory Profiling

```python
import tracemalloc

tracemalloc.start()

result = pipeline.process_image(image, 'test')

snapshot = tracemalloc.take_snapshot()
top_stats = snapshot.statistics('lineno')
for stat in top_stats[:10]:
    print(stat)
```

### Optimization Techniques

#### 1. Vectorization

**Before:**
```python
for i in range(height):
    for j in range(width):
        output[i, j] = input[i, j] * 2
```

**After:**
```python
output = input * 2  # NumPy vectorized operation
```

#### 2. Reduce Memory Copies

**Before:**
```python
gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
gray_copy = gray.copy()
blurred = cv2.GaussianBlur(gray_copy, (5, 5), 0)
```

**After:**
```python
gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
blurred = cv2.GaussianBlur(gray, (5, 5), 0)  # Operates in-place
```

#### 3. Early Exit

```python
def detect_balls(self, image):
    gray = self.preprocess_image(image)

    # Quick check: if image is too dark, skip
    if gray.mean() < 20:
        logging.warning("Image too dark, skipping detection")
        return []

    # Continue with expensive operations...
```

#### 4. Lazy Evaluation

```python
class BallDetector:
    def __init__(self, config):
        self.config = config
        self._clahe = None  # Lazy initialization

    @property
    def clahe(self):
        if self._clahe is None:
            self._clahe = cv2.createCLAHE(
                clipLimit=self.config['clahe_clip_limit'],
                tileGridSize=(self.config['clahe_tile_size'],) * 2
            )
        return self._clahe
```

#### 5. Parallel Processing

```python
from concurrent.futures import ThreadPoolExecutor

def classify_batch_parallel(self, image, detections):
    """Classify multiple balls in parallel."""
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = [
            executor.submit(self.classify_color, image, det['center'], det['radius'])
            for det in detections
        ]
        results = [f.result() for f in futures]

    # Add results to detections
    for det, result in zip(detections, results):
        det.update(result)

    return detections
```

### Performance Benchmarks

Track performance over time:

```python
import time
import json

def benchmark_pipeline():
    """Run performance benchmarks."""
    test_images = load_test_images()

    results = []
    for image in test_images:
        start = time.time()
        result = pipeline.process_image(image, 'benchmark')
        elapsed = time.time() - start

        results.append({
            'image': image.name,
            'num_balls': result['num_balls'],
            'time_ms': elapsed * 1000
        })

    # Save results
    with open('benchmark_results.json', 'w') as f:
        json.dump(results, f, indent=2)

    # Print summary
    avg_time = sum(r['time_ms'] for r in results) / len(results)
    print(f"Average processing time: {avg_time:.1f} ms")
```

---

## Documentation

### Documentation Standards

#### 1. Code Documentation

- All functions must have docstrings
- Complex algorithms need inline comments
- Mathematical formulas should be explained

#### 2. User Documentation

- README.md: Installation and basic usage
- QUICKSTART.md: Quick start guide
- QUICK_REFERENCE.md: One-page reference

#### 3. Technical Documentation

- TECHNICAL_DOCUMENTATION.md: Algorithms and APIs
- DEVELOPER_GUIDE.md: This file
- VALIDATION_REPORT.md: Test results

#### 4. API Documentation

Use Sphinx to generate HTML docs:

```bash
pip install sph sphinx-rtd-theme

# In docs/ directory
sphinx-quickstart

# Edit conf.py to add source path
sys.path.insert(0, '/home/yuyuan/lx/ball_localization')

# Generate docs
sphinx-apidoc -o source ../src
make html
```

### Writing Good Documentation

#### DO:

- Be concise and clear
- Provide examples
- Explain WHY, not just WHAT
- Keep documentation up-to-date
- Use diagrams for complex concepts

#### DON'T:

- Assume too much prior knowledge
- Use jargon without definition
- Write outdated information
- Omit edge cases

---

## Contributing

### Contribution Workflow

1. **Fork Repository** (if working on team)
2. **Create Feature Branch**
   ```bash
   git checkout -b feature/my-new-feature
   ```

3. **Make Changes**
   - Follow coding standards
   - Add tests
   - Update documentation

4. **Test Changes**
   ```bash
   python tests/test_comprehensive.py
   ```

5. **Commit Changes**
   ```bash
   git add .
   git commit -m "Add feature: brief description"
   ```

6. **Push and Create Pull Request**
   ```bash
   git push origin feature/my-new-feature
   ```

### Commit Message Convention

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types:**
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `test`: Test changes
- `refactor`: Code refactoring
- `perf`: Performance improvement

**Example:**
```
feat(localization): Add support for multiple ball sizes

- Add possible_radii_mm configuration option
- Implement size estimation based on depth likelihood
- Add unit tests for size estimation

Closes #123
```

### Code Review Checklist

- [ ] Code follows style guidelines
- [ ] Functions have type hints
- [ ] Docstrings are complete
- [ ] Tests added/updated
- [ ] Documentation updated
- [ ] No obvious bugs
- [ ] Performance considered
- [ ] Error handling present
- [ ] Logging added where appropriate

### Issue Reporting

When reporting issues, include:

1. **System Information**
   ```python
   import sys, cv2, numpy
   print(f"Python: {sys.version}")
   print(f"OpenCV: {cv2.__version__}")
   print(f"NumPy: {numpy.__version__}")
   ```

2. **Minimal Reproducible Example**
   ```python
   import cv2
   from src.main import BallLocalizationPipeline

   pipeline = BallLocalizationPipeline('config/config.yaml')
   image = cv2.imread('problematic_image.jpg')
   result = pipeline.process_image(image, 'test')
   # Bug occurs here
   ```

3. **Expected vs Actual Behavior**
   - What you expected to happen
   - What actually happened
   - Error messages or stack traces

---

## Resources

### External Resources

- **OpenCV Documentation**: https://docs.opencv.org/
- **NumPy Documentation**: https://numpy.org/doc/
- **Python PEP 8**: https://www.python.org/dev/peps/pep-0008/
- **Google Python Style Guide**: https://google.github.io/styleguide/pyguide.html

### Internal Resources

- Technical Documentation: `docs/TECHNICAL_DOCUMENTATION.md`
- Validation Report: `docs/VALIDATION_REPORT.md`
- Quick Reference: `docs/QUICK_REFERENCE.md`
- Project Summary: `PROJECT_SUMMARY.md`

### Getting Help

1. Check existing documentation
2. Search existing issues
3. Ask in team chat (if applicable)
4. Create new issue with detailed information

---

**Document Version:** 1.0.0
**Last Updated:** 2026-01-04
**Author:** Technical Documentation Writer
**Status:** Complete
