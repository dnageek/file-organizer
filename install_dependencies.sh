#!/bin/bash
# Install all system and Python dependencies for File Organizer

echo "Installing system dependencies..."

# Check if running on Ubuntu/Debian
if command -v apt-get &> /dev/null; then
    echo "Detected Ubuntu/Debian system"
    sudo apt-get update
    sudo apt-get install -y tesseract-ocr poppler-utils
elif command -v brew &> /dev/null; then
    echo "Detected macOS with Homebrew"
    brew install tesseract poppler
else
    echo "Warning: Could not detect package manager"
    echo "Please install manually:"
    echo "  - Tesseract OCR"
    echo "  - Poppler (poppler-utils)"
fi

echo ""
echo "Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

echo ""
echo "Setup complete!"
echo ""
echo "To verify installation, run: python test_setup.py"
