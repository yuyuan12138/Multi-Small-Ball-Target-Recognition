# Quick Reference Guide

## Common Commands

```bash
# Process single image
python3 src/main.py --image /home/yuyuan/lx/images/red_3.jpg

# Process all images
python3 src/main.py --directory /home/yuyuan/lx/images/

# Verbose output
python3 src/main.py --image image.jpg --verbose

# Custom output directory
python3 src/main.py --image image.jpg --output /path/to/output/

# Run demo (no OpenCV required)
python3 demo.py
```

## Configuration File Location

```
/home/yuyuan/lx/ball_localization/config/config.yaml
```

## Key Configuration Parameters

### Adjust Ball Size
```yaml
ball:
  radius_mm: 25.0  # Change to your ball radius
```

### Adjust Detection Sensitivity
```yaml
detection:
  hough_param2: 30  # Lower = more detections, Higher = fewer
  min_radius: 10    # Minimum ball size in pixels
  max_radius: 150   # Maximum ball size in pixels
```

### Adjust Color Thresholds
```yaml
color:
  red: [[0, 10, 100, 255, 100, 255], [170, 180, 100, 255, 100, 255]]
  blue: [[100, 130, 100, 255, 100, 255]]
  # etc.
```

## Output Files

Results are saved in the output directory (default: `./output`):

- `*_results.json` - Structured data
- `*_annotated.jpg` - Visualization
- `system.log` - Processing log

## Troubleshooting

### No balls detected?
→ Lower `hough_param2` (try 20-25)

### Wrong colors?
→ Adjust HSV ranges in config
→ Check lighting conditions

### Crashes?
→ Run with `--verbose` flag
→ Check `output/system.log`

## Module Test Commands

```bash
python3 src/calibration.py      # Test camera calibration
python3 src/detection.py        # Test ball detection
python3 src/classification.py   # Test color classification
python3 src/localization.py     # Test 3D localization
```

## File Locations

- **Images**: `/home/yuyuan/lx/images/`
- **Source Code**: `/home/yuyuan/lx/ball_localization/src/`
- **Config**: `/home/yuyuan/lx/ball_localization/config/config.yaml`
- **Output**: `/home/yuyuan/lx/ball_localization/output/`

## Getting Help

- Full documentation: `README.md`
- Quick start: `QUICKSTART.md`
- Project summary: `PROJECT_SUMMARY.md`
- Run demo: `python3 demo.py`

## Mathematical Formulas

**Depth**: `Z = (R × f) / r`
**3D Position**: `X = Z × (u - cx) / fx`, `Y = Z × (v - cy) / fy`
**Uncertainty**: `σ_Z = Z × 0.05` (5% relative uncertainty)

Where:
- `R` = ball radius (mm)
- `f` = focal length (pixels)
- `r` = observed radius (pixels)
- `(u, v)` = pixel coordinates
- `(cx, cy)` = principal point
- `(fx, fy)` = focal lengths
