#!/bin/bash
# Development runner script for MeiteiAnnotator

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
elif [ -d ".venv" ]; then
    source .venv/bin/activate
fi

# Set Qt platform plugin path if needed (for some systems)
export QT_QPA_PLATFORM_PLUGIN_PATH=""

# Run the application
python -m src.meitei_annotator.main "$@"

