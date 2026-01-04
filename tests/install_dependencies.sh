#!/bin/bash

# Installation Script for Multi-Small-Ball Localization System
# This script installs all required dependencies

echo "Installing dependencies for Multi-Small-Ball Localization System..."

# Check if pip is available
if command -v pip3 &> /dev/null; then
    echo "Using pip3 to install packages..."
    pip3 install numpy opencv-python PyYAML
elif command -v pip &> /dev/null; then
    echo "Using pip to install packages..."
    pip install numpy opencv-python PyYAML
else
    echo "pip not found. Attempting to install via apt-get..."
    sudo apt-get update
    sudo apt-get install -y python3-pip python3-opencv python3-numpy python3-yaml
fi

echo "Installation complete!"
echo "You can now run the system with: python3 src/main.py --image <path_to_image>"
