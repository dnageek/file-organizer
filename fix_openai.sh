#!/bin/bash
# Fix script for OpenAI client initialization issues

echo "Fixing OpenAI package installation..."

# Uninstall old version
pip uninstall -y openai

# Clear any pip cache
pip cache purge

# Reinstall with the latest version
pip install "openai>=1.12.0"

echo ""
echo "OpenAI package has been reinstalled."
echo "Please try running the app again: python app.py"
