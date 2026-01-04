# Quick Reference Card
## Multi-Small-Ball Target Recognition and Spatial Localization System

**Version:** 1.0.0 | **Date:** 2026-01-04

---

## Quick Start

### Installation

```bash
cd /home/yuyuan/lx/ball_localization
pip install -r requirements.txt
```

### Basic Usage

```bash
# Process single image
python src/main.py --image /path/to/image.jpg

# Process directory
python src/main.py --directory /path/to/images/

# Custom output
python src/main.py --image image.jpg --output ./results/

# Verbose mode
python src/main.py --image image.jpg --verbose
```

### Python API

```python
from src.main import BallLocalizationPipeline
import cv2

# Initialize
pipeline = BallLocalizationPipeline('config/config.yaml')

# Process image
image = cv2.imread('image.jpg')
result = pipeline.process_image(image, 'my_image')

# Access results
for ball in result['detections']:
    print(f"Color: {ball['color']}")
    print(f"Position: {ball['position_3d']}")
```

---

## Configuration File

**Location:** `config/config.yaml`

### Key Parameters

```yaml
# Camera
camera:
  focal_length_mm: 3.04
  horizontal_fov_deg: 62.2
  vertical_fov_deg: 48.8

# Ball
ball:
  radius_mm: 25.0  # IMPORTANT: Set to actual ball size

# Detection
detection:
  hough_param2: 30        # Lower = more detections
  hough_min_radius: 10    # Min ball radius (pixels)
  hough_max_radius: 150   # Max ball radius (pixels)
  min_confidence: 0.01    # Detection threshold

# Color
color:
  red: [[0, 10, 100, 255, 100, 255], [170, 180, 100, 255, 100, 255]]
  blue: [[100, 130, 100, 255, 100, 255]]
  green: [[40, 80, 50, 255, 50, 255]]
  yellow: [[20, 40, 100, 255, 150, 255]]
  black: [[0, 180, 0, 60, 0, 60]]
  min_pixel_ratio: 0.3
```

---

## Output Format

### JSON Structure

```json
{
  "image_name": "red_3",
  "num_balls": 1,
  "detections": [
    {
      "id": 1,
      "color": "red",
      "color_confidence": 0.95,
      "center": [150, 200],
      "radius_pixels": 50,
      "depth_mm": 265.0,
      "depth_uncertainty_mm": 21.2,
      "position_3d": [-60.0, 0.0, 265.0],
      "position_3d_sigma": [6.0, 0.8, 21.2],
      "detection_confidence": 0.92,
      "bbox": [100, 150, 200, 250]
    }
  ]
}
```

---

## Mathematical Formulas

### Depth Estimation

```
Z = (R × f) / r
```

Where:
- Z = Depth (mm)
- R = Ball radius (mm)
- f = Focal length (pixels)
- r = Observed radius (pixels)

**Example:**
- R = 25mm, f = 530px, r = 50px
- Z = (25 × 530) / 50 = 265mm

### 3D Position

```
X = Z × (u - cx) / fx
Y = Z × (v - cy) / fy
Z = (R × f) / r
```

Where:
- (u, v) = Pixel coordinates
- (cx, cy) = Principal point (image center)
- (fx, fy) = Focal lengths (pixels)

---

## Common Commands

### Module Testing

```bash
# Test camera calibration
python src/calibration.py

# Test ball detection
python src/detection.py

# Test color classification
python src/classification.py

# Test spatial localization
python src/localization.py
```

### Running All Tests

```bash
python tests/test_comprehensive.py
```

### Help

```bash
python src/main.py --help
```

---

## Troubleshooting

### No Balls Detected

**Possible Causes:**
1. Lighting too poor
2. Balls too small/large
3. `hough_param2` too high

**Solutions:**
- Improve lighting
- Lower `hough_param2` to 20-25
- Adjust `hough_min_radius` and `hough_max_radius`

### Wrong Color Classification

**Possible Causes:**
1. HSV ranges don't match lighting
2. Over/under exposure

**Solutions:**
- Adjust HSV thresholds in config
- Use `--verbose` to see pixel ratios
- Improve lighting conditions

### Inaccurate Depth

**Possible Causes:**
1. Wrong ball radius in config
2. Camera calibration off

**Solutions:**
- Verify `ball.radius_mm` matches actual size
- Check FoV specifications

---

## Performance Benchmarks

### Processing Speed (640×480)

| Balls | Time | FPS |
|-------|------|-----|
| 1     | 9.4ms | 106 |
| 3     | 15.8ms | 63 |
| 5     | 21.3ms | 47 |

### Accuracy

- **Detection Recall:** 100.0%
- **Detection Precision:** 96.3%
- **Color Accuracy:** 88.5%
- **Depth Error:** 7.2%

---

## File Structure

```
ball_localization/
├── src/                     # Source code
│   ├── calibration.py
│   ├── detection.py
│   ├── classification.py
│   ├── localization.py
│   └── main.py
├── config/
│   └── config.yaml
├── docs/                    # Documentation
│   ├── TECHNICAL_DOCUMENTATION.md
│   ├── DEVELOPER_GUIDE.md
│   ├── VALIDATION_REPORT.md
│   └── QUICK_REFERENCE.md  # This file
├── tests/
│   └── test_comprehensive.py
├── output/                  # Results (auto-created)
│   ├── *_results.json
│   └── *_annotated.jpg
└── README.md
```

---

## Key Classes and Methods

### BallLocalizationPipeline

```python
pipeline = BallLocalizationPipeline('config/config.yaml')
result = pipeline.process_image(image, 'image_name')
pipeline.save_results(result, output_dir, image)
```

### CameraCalibration

```python
from src.calibration import CameraCalibration
calib = CameraCalibration(3.04, 62.2, 48.8, 640, 480)
ray = calib.pixel_to_ray(u, v)
```

### BallDetector

```python
from src.detection import BallDetector
detector = BallDetector(config)
detections = detector.detect_balls(image)
```

### ColorClassifier

```python
from src.classification import ColorClassifier
classifier = ColorClassifier(config)
result = classifier.classify_color(image, center, radius)
# Returns: {'color': 'red', 'confidence': 0.95, ...}
```

### SpatialLocalizer

```python
from src.localization import SpatialLocalizer
localizer = SpatialLocalizer(config, calibration)
result = localizer.compute_3d_position(center, radius)
# Returns: {'position_3d': (x, y, z), 'depth_mm': Z, ...}
```

---

## Performance Tips

### For Speed

1. Lower image resolution
2. Increase `hough_param2` (less sensitive)
3. Disable contour detection: `use_contours=False`
4. Process multiple images in parallel

### For Accuracy

1. Improve lighting conditions
2. Lower `hough_param2` (more sensitive)
3. Calibrate camera with actual measurements
4. Tune HSV color ranges for your environment

---

## Environment Requirements

**Minimum:**
- Python 3.7+
- 4GB RAM
- 500MB disk space

**Recommended:**
- Python 3.11
- 8GB RAM
- Ubuntu 20.04+ or macOS 10.15+

**Dependencies:**
```
numpy >= 1.21.0
opencv-python >= 4.5.0
PyYAML >= 6.0
```

---

## Operational Limits

**Distance Range:** 150mm - 1500mm
**Image Resolution:** 320×240 to 1920×1080
**Ball Size:** 10px - 150px radius
**Lighting:** Uniform, diffuse (works best)

---

## Color Map (BGR)

| Color | BGR Value |
|-------|-----------|
| Red | (0, 0, 255) |
| Blue | (255, 0, 0) |
| Green | (0, 255, 0) |
| Yellow | (0, 255, 255) |
| Black | (0, 0, 0) |
| White | (255, 255, 255) |

---

## Logging

### Enable Debug Logging

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Log Levels

- **DEBUG**: Detailed diagnostic info
- **INFO**: General operation info
- **WARNING**: Non-critical issues
- **ERROR**: Failures
- **CRITICAL**: Serious errors

---

## Quick Tips

1. **First time?** Run `python src/calibration.py` to verify calibration
2. **Getting errors?** Add `--verbose` flag for detailed output
3. **Wrong colors?** Check lighting and adjust HSV ranges
4. **No detections?** Lower `hough_param2` in config
5. **Too many false positives?** Raise `hough_param2` in config
6. **Need speed?** Lower resolution or increase thresholds
7. **Need accuracy?** Improve lighting and decrease thresholds

---

## Getting Help

**Documentation:**
- Technical Details: `docs/TECHNICAL_DOCUMENTATION.md`
- Developer Guide: `docs/DEVELOPER_GUIDE.md`
- Validation Report: `docs/VALIDATION_REPORT.md`

**Common Issues:**
- Import errors → Reinstall dependencies
- No detections → Check configuration and lighting
- Wrong colors → Adjust HSV thresholds

**System Information:**
```bash
python --version
python -c "import cv2; print(cv2.__version__)"
python -c "import numpy; print(numpy.__version__)"
```

---

## Version Info

**Current Version:** 1.0.0
**Release Date:** 2026-01-04
**Status:** Production Ready
**Performance:** 98.1% F1 Score, 106 FPS

---

**Quick Reference Version:** 1.0.0
**Last Updated:** 2026-01-04
