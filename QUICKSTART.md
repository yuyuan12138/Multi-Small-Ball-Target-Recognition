# Quick Start Guide

## Prerequisites

- Python 3.7 or higher
- pip or apt-get package manager

## Installation Steps

### Option 1: Using pip (Recommended)

```bash
cd /home/yuyuan/lx/ball_localization
pip install -r requirements.txt
```

### Option 2: Using apt-get (Ubuntu/Debian)

```bash
cd /home/yuyuan/lx/ball_localization
sudo apt-get update
sudo apt-get install -y python3-opencv python3-numpy python3-yaml
```

### Option 3: Automated Installation

```bash
cd /home/yuyuan/lx/ball_localization
./tests/install_dependencies.sh
```

## Verify Installation

```bash
python3 -c "import cv2; import numpy; import yaml; print('All dependencies installed successfully!')"
```

## Run Tests

### Test Individual Modules

```bash
# Test camera calibration
python3 src/calibration.py

# Test ball detection
python3 src/detection.py

# Test color classification
python3 src/classification.py

# Test spatial localization
python3 src/localization.py
```

### Process Sample Images

```bash
# Process a single image
python3 src/main.py --image /home/yuyuan/lx/images/red_3.jpg

# Process all images in directory
python3 src/main.py --directory /home/yuyuan/lx/images/

# View results
ls output/
```

## Expected Output

For each processed image, you will find:

1. **JSON Results** (`*_results.json`):
   - Detected ball information
   - Color classifications
   - Depth measurements
   - 3D positions

2. **Annotated Image** (`*_annotated.jpg`):
   - Visual representation of detections
   - Color-coded bounding boxes
   - Depth and position labels

3. **Log File** (`system.log`):
   - Detailed processing information
   - Error messages (if any)

## Troubleshooting

### Import Errors

If you see "ModuleNotFoundError", install missing packages:

```bash
pip3 install numpy opencv-python PyYAML
```

### OpenCV Import Error

On some systems, you may need:

```bash
sudo apt-get install python3-opencv
```

### Permission Denied

Make scripts executable:

```bash
chmod +x tests/install_dependencies.sh
```

## Next Steps

1. Review the configuration file: `config/config.yaml`
2. Adjust parameters for your specific use case
3. Read the full documentation: `README.md`
4. Run batch processing on your image dataset

## Getting Help

- Run with `--verbose` flag for detailed logging
- Check `output/system.log` for error messages
- Review `README.md` for detailed documentation
