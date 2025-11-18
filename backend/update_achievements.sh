#!/bin/bash

echo "Updating achievement definitions..."

# Get the directory where the script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Activate virtual environment if it exists
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
fi

# Run the update script
python update_achievements.py

if [ $? -eq 0 ]; then
    echo ""
    echo "Achievement definitions updated successfully!"
else
    echo ""
    echo "Failed to update achievement definitions."
    exit 1
fi
